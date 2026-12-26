import math
from decimal import Decimal


class Rejection(Exception):
    pass


def require(condition, code):
    if not condition:
        raise Rejection(code)


def normalize(values):
    aliases = {
        "groundnut": "peanut",
        "groundnuts": "peanut",
        "peanuts": "peanut",
        "tree_nuts": "tree_nut",
        "milk": "dairy",
        "eggs": "egg",
        "soya": "soy",
        "soybean": "soy",
        "shell_fish": "shellfish",
    }
    result = set()
    for value in values:
        key = "_".join(value.casefold().replace("-", " ").split())
        result.add(aliases.get(key, key))
    return result


KNOWN = {"peanut", "tree_nut", "dairy", "gluten", "soy", "egg", "shellfish"}


def safe(d, profile, limits):
    allergens = set(d["allergens"])
    for diet in (profile["diet"], limits.get("diet")):
        if diet in ("jain", "veg"):
            require(d["veg_type"] == "veg" and "egg" not in allergens, "DIET")
        if diet == "jain":
            require(d["jain_friendly"], "DIET")
        if diet == "eggetarian":
            require(d["veg_type"] in ("veg", "egg"), "DIET")
    restrictions = normalize(profile["allergens"] + limits.get("allergens", []))
    if restrictions:
        require(d["allergens_known"] and restrictions <= KNOWN, "ALLERGEN_UNKNOWN")
        require(
            not restrictions.intersection(allergens)
            and not ("egg" in restrictions and d["veg_type"] == "egg"),
            "ALLERGEN",
        )
    require(
        limits.get("min_spice", 0) <= d["spice_level"] <= limits.get("max_spice", 5),
        "SPICE",
    )
    if limits.get("max_eta") is not None:
        require(d["eta"] <= limits["max_eta"], "ETA")


def check_budget(total, limits):
    if limits.get("max_total") is not None:
        require(total <= Decimal(str(limits["max_total"])), "BUDGET")


def strengthen(current, extra):
    result = current.copy()
    for key, value in extra.items():
        if value is None:
            continue
        old = current.get(key)
        if key == "allergens":
            value = sorted(normalize(current.get(key, []) + value))
        elif old is not None:
            if key == "diet":
                value = min(
                    (old, value), key=["jain", "veg", "eggetarian", "nonveg"].index
                )
            elif key == "min_spice":
                value = max(old, value)
            else:
                value = min(old, value)
        result[key] = value
    return result


def travel(lat, lon, target_lat, target_lon):
    a, b, c, d = map(math.radians, (lat, lon, target_lat, target_lon))
    h = (
        math.sin((c - a) / 2) ** 2
        + math.cos(a) * math.cos(c) * math.sin((d - b) / 2) ** 2
    )
    return math.ceil(12742 * math.asin(math.sqrt(min(1, h))) * 1.25 * 60 / 25)


def operating(start, end, now):
    return start <= now < end if start < end else now >= start or now < end
