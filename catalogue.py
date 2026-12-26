from collections import Counter
from datetime import datetime
from zoneinfo import ZoneInfo

from safety import Rejection, check_budget, operating, require, safe, strengthen, travel


def local_time():
    return datetime.now(ZoneInfo("Asia/Kolkata")).time()


def dishes(q, u, p, ids=None, query=None):
    where = "" if ids is None else " AND d.id=ANY(:ids) ORDER BY d.id FOR SHARE OF r,d"
    filters = {}
    if query:
        for key, column in (
            ("restaurant_id", "r.id"),
            ("cuisine", "r.cuisines[1]"),
            ("restaurant_name", "r.name"),
            ("dish_name", "d.name"),
        ):
            value = getattr(query, key)
            if value:
                where += (
                    f" AND {column}=:{key}"
                    if key == "restaurant_id"
                    else f" AND strpos(lower({column}),lower(:{key}))>0"
                )
                filters[key] = value
    rows = (
        q(
            """SELECT d.id dish_id,d.name,d.price,d.diet veg_type,d.jain jain_friendly,
        CAST(d.spice AS int) spice_level,d.prep prep_minutes,d.available,d.allergens_known,
        CAST(d.source->>'rating' AS float) dish_rating,
        ARRAY(SELECT allergen FROM dish_allergens WHERE did=d.id ORDER BY allergen) allergens,
        r.id restaurant_id,r.name restaurant_name,r.cuisines[1] cuisine,r.rating,r.city,
        r.opens,r.closes,r.available enabled,r.lat,r.lon,
        coalesce(a.lat,center.lat) destlat,coalesce(a.lon,center.lon) destlon,
        a.uid IS NULL estimated_location
        FROM dishes d JOIN restaurants r ON d.rid=r.id
        LEFT JOIN addresses a ON a.uid=:u
        CROSS JOIN (SELECT avg(lat) lat,avg(lon) lon FROM restaurants WHERE city=:city) center
        WHERE r.city=:city"""
            + where,
            u=u,
            city=p["city"],
            ids=ids,
            **filters,
        )
        .mappings()
        .all()
    )
    now = local_time()
    for row in rows:
        d = dict(row)
        enabled = d.pop("enabled")
        start, end = d.pop("opens"), d.pop("closes")
        d["is_open"] = enabled and operating(start, end, now)
        d["open_hours"] = f"{start:%H:%M}-{end:%H:%M}"
        d["eta"] = d["prep_minutes"] + travel(
            *(d.pop(k) for k in ("lat", "lon", "destlat", "destlon"))
        )
        yield d


def search(q, u, p, b, active):
    if b.replace_spice:
        active = {
            k: v for k, v in active.items() if k not in ("min_spice", "max_spice")
        }
    limits = strengthen(
        active,
        b.model_dump(
            include={
                "diet",
                "allergens",
                "min_spice",
                "max_spice",
                "max_total",
                "max_eta",
            }
        ),
    )
    hits = []
    excluded = Counter()
    for d in dishes(q, u, p, query=b):
        try:
            require(not b.city or b.city.casefold() == d["city"].casefold(), "CITY")
            require(
                not b.restaurant_id or b.restaurant_id == d["restaurant_id"],
                "RESTAURANT",
            )
            require(
                all(
                    term.casefold() in d[key].casefold()
                    for key, term in [
                        ("name", b.dish_name),
                        ("restaurant_name", b.restaurant_name),
                        ("cuisine", b.cuisine),
                    ]
                ),
                "NAME_OR_CUISINE",
            )
            require(not b.open_only or d["is_open"], "CLOSED")
            require(not b.available_only or d["available"], "UNAVAILABLE")
            safe(d, p, limits)
            check_budget(d["price"], limits)
            require(
                b.min_price <= d["price"]
                and (b.max_price is None or d["price"] <= b.max_price),
                "PRICE",
            )
            require(
                d["rating"] >= b.min_rating and d["dish_rating"] >= b.min_dish_rating,
                "RATING",
            )
        except Rejection as e:
            excluded[str(e)] += 1
            continue
        d["score"] = round(
            float(d["rating"])
            + d["dish_rating"]
            - d["eta"] / 40
            - float(d["price"]) / 500
            + (
                2
                if b.preferred_cuisine
                and b.preferred_cuisine.casefold() == d["cuisine"].casefold()
                else 0
            )
            - (
                abs(d["spice_level"] - b.preferred_spice) / 2
                if b.preferred_spice is not None
                else 0
            )
            - (1 if d["price"] > p["budget"] else 0),
            4,
        )
        hits.append(d)
    hits.sort(key=lambda d: (-d["score"], d["dish_id"]))
    return {
        "items": hits[b.offset : b.offset + b.limit],
        "matches": len(hits),
        "excluded": dict(excluded) if not hits else {},
        "warning": "Listed allergens only. Cross-contact cannot be ruled out.",
    }
