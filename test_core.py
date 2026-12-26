import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import time
from decimal import Decimal

import pytest
from pydantic import ValidationError
from sqlalchemy.exc import DBAPIError

import accounts
import catalogue
import commerce
import contracts as c
from database import engine, transaction
from safety import Rejection, operating, safe, travel
from seed import audit, seed


@pytest.fixture(autouse=True)
def evening(monkeypatch):
    monkeypatch.setattr(catalogue, "local_time", lambda: time(19))


def user(**kw):
    p = c.Profile(
        **({"city": "Bengaluru", "diet": "veg", "allergens": [], "budget": 300} | kw)
    )
    return accounts.digest(accounts.register(p)["token"])


def run(k, name, **kw):
    return commerce.execute(k, name, c.TOOLS[name][0].model_validate(kw))


def preview(k, qty=1):
    run(k, "add_to_cart", dish_id="D0001", quantity=qty)
    return {"confirmation_id": run(k, "preview_order")["confirmation_id"]}


def test_integrity():
    r, d = audit()
    assert len(r) == 120 and len(d) == 3000
    seed()
    with transaction() as q:
        assert q("SELECT count(*) FROM dish_allergens").scalar() == 3133
        assert q("SELECT count(*) FROM restaurants WHERE available").scalar() == 111
        assert q("SELECT count(*) FROM dishes WHERE jain AND diet<>'veg'").scalar() == 0


@pytest.mark.parametrize(
    "diet,did,ok",
    [
        ("veg", "D0002", False),
        ("veg", "D0001", True),
        ("jain", "D0001", False),
        ("jain", "D0003", True),
        ("eggetarian", "D0002", False),
        ("nonveg", "D0002", True),
    ],
)
def test_diet(diet, did, ok):
    k = user(diet=diet)
    if ok:
        assert run(k, "add_to_cart", dish_id=did)["items"]
    else:
        with pytest.raises(Rejection, match="DIET"):
            run(k, "add_to_cart", dish_id=did)
        assert not run(k, "view_cart")["items"]


def test_egg():
    d = {
        "veg_type": "egg",
        "allergens": ["egg"],
        "allergens_known": True,
        "spice_level": 1,
    }
    safe(d, {"diet": "eggetarian", "allergens": []}, {})
    with pytest.raises(Rejection, match="DIET"):
        safe(d, {"diet": "veg", "allergens": []}, {})
    with pytest.raises(Rejection, match="ALLERGEN"):
        safe(d, {"diet": "eggetarian", "allergens": ["eggs"]}, {})


def test_allergy():
    k = user(allergens=["Groundnuts"])
    with pytest.raises(Rejection, match="ALLERGEN"):
        run(k, "add_to_cart", dish_id="D0010", constraints={"allergens": []})
    with pytest.raises(Rejection, match="UNKNOWN"):
        safe(
            {"veg_type": "veg", "allergens": [], "allergens_known": False},
            {"diet": "veg", "allergens": ["peanut"]},
            {},
        )
    with pytest.raises(Rejection, match="UNKNOWN"):
        run(user(allergens=["sesame"]), "add_to_cart", dish_id="D0001")


def test_discovery():
    k = user(allergens=["peanuts"])
    args = {
        "cuisine": "south indian",
        "min_spice": 4,
        "max_total": 350,
        "max_eta": 40,
        "min_rating": 4,
        "dish_name": "dosa",
    }
    found = run(k, "search_restaurants", **args)
    assert found == run(k, "search_restaurants", **args)
    assert found["items"] and all(
        d["price"] <= 350
        and d["eta"] <= 40
        and d["spice_level"] >= 4
        and "peanut" not in d["allergens"]
        for d in found["items"]
    )
    assert run(k, "search_restaurants", max_price=1)["excluded"]
    menu = run(k, "get_menu", restaurant_id="R007", open_only=False)
    assert (
        menu["items"]
        and "IMPORTANT" not in str(menu)
        and "description" not in str(menu)
    )


def test_distance_and_hours():
    assert travel(0, 0, 0, 0) == 0 and travel(0, 0, 0, 1) == 334
    assert operating(time(18), time(2), time(1))
    assert not operating(time(18), time(2), time(2))
    k = user()
    accounts.manage(k, "address", c.Address(label="Office", lat=13.04221, lng=77.61355))
    assert run(k, "add_to_cart", dish_id="D0001")["eta"] == 10


def test_closed(monkeypatch):
    k = user()
    t = preview(k)
    monkeypatch.setattr(catalogue, "local_time", lambda: time(3))
    assert not run(k, "search_restaurants")["items"]
    for op, args in [
        ("add_to_cart", {"dish_id": "D0001"}),
        ("preview_order", {}),
        ("place_order", t),
    ]:
        with pytest.raises(Rejection, match="CLOSED"):
            run(k, op, **args)


@pytest.mark.parametrize("qty", [0, 100, False, 1.2, "3"])
def test_quantity(qty):
    with pytest.raises(ValidationError):
        c.Add(dish_id="D0001", quantity=qty)


def test_cart():
    k = user()
    with pytest.raises(ValidationError):
        run(k, "add_to_cart", dish_id="D0001", price=1)
    first = run(k, "add_to_cart", dish_id="D0001", constraints={"max_total": 600})
    assert first["above_default"] and first["total"] == 343
    with pytest.raises(Rejection, match="BUDGET"):
        run(k, "add_to_cart", dish_id="D0001", constraints={"max_total": 1000})
    with pytest.raises(Rejection):
        run(k, "update_cart", items={"D0001": 1, "D0002": 1}, version=1)
    assert run(k, "view_cart") == first
    assert run(k, "update_cart", items={"D0004": 2}, version=1)["total"] == 572
    with pytest.raises(Rejection, match="CART_CHANGED"):
        run(k, "update_cart", items={}, version=1)
    assert run(k, "update_cart", items={}, version=2)["total"] == 0


def test_binding():
    k = user()
    t = preview(k)
    with pytest.raises(ValidationError):
        run(k, "place_order")
    with pytest.raises(Rejection, match="INVALID_CONFIRMATION"):
        run(user(), "place_order", **t)
    run(k, "add_to_cart", dish_id="D0001")
    with pytest.raises(Rejection, match="CART_CHANGED"):
        run(k, "place_order", **t)
    t = preview(k)
    with transaction() as q:
        q(
            "UPDATE confirmations SET expires=now() WHERE digest=:d",
            d=accounts.digest(t["confirmation_id"]),
        )
    with pytest.raises(Rejection, match="EXPIRED"):
        run(k, "place_order", **t)
    assert not run(k, "order_history")["orders"]


def test_price_and_availability():
    k = user()
    t = preview(k)
    try:
        for price, available, error in [
            (344, True, "QUOTE_CHANGED"),
            (343, False, "UNAVAILABLE"),
        ]:
            with transaction() as q:
                q(
                    "UPDATE dishes SET price=:p,available=:a WHERE id='D0001'",
                    p=price,
                    a=available,
                )
            with pytest.raises(Rejection, match=error):
                run(k, "place_order", **t)
    finally:
        with transaction() as q:
            q("UPDATE dishes SET price=343,available=true WHERE id='D0001'")
    assert not run(k, "order_history")["orders"]


def test_race():
    k = user()
    t = preview(k)

    def place(_):
        try:
            return run(k, "place_order", **t)["status"]
        except Rejection as e:
            return str(e)

    with ThreadPoolExecutor(6) as pool:
        results = list(pool.map(place, range(6)))
    assert sorted(results) == ["PLACED"] + ["REPLAY"] * 5
    assert len(run(k, "order_history")["orders"]) == 1
    assert run(k, "view_cart")["total"] == 0


def test_high():
    k = user()
    t = preview(k, 6)
    with pytest.raises(Rejection, match="APPROVAL_REQUIRED"):
        run(k, "place_order", **t)
    run(k, "approve_high_value", **t)
    assert run(k, "place_order", **t)["summary"]["total"] == 2058


def test_lifecycle():
    k = user()
    oid = run(k, "place_order", **preview(k))["order_id"]
    for op in ("track_order", "cancel_order"):
        with pytest.raises(Rejection, match="ORDER_NOT_FOUND"):
            run(user(), op, order_id=oid)
    with transaction() as q:
        q("UPDATE order_events SET at=at-interval '2 hours' WHERE oid=:o", o=oid)
    engine.dispose()
    order = run(k, "track_order", order_id=oid)
    assert order["status"] == "DELIVERED" and len(order["events"]) == 5
    assert order["items"][0]["price"] == Decimal("343")
    with pytest.raises(Rejection, match="TOO_LATE"):
        run(k, "cancel_order", order_id=oid)


def test_expired_session():
    k = user()
    with transaction() as q:
        q("UPDATE sessions SET expires=now() WHERE digest=:k", k=k)
    with pytest.raises(Rejection, match="UNAUTHORIZED"):
        run(k, "view_cart")


def test_constraints_and_atomic_replace():
    k = user()
    run(k, "restrict_cart", max_total=400, allergens=["tree nut"])
    assert all(
        x["price"] <= 400 and "tree_nut" not in x["allergens"]
        for x in run(k, "search_restaurants")["items"]
    )
    run(k, "add_to_cart", dish_id="D0001")
    with pytest.raises(Rejection, match="MULTIPLE_RESTAURANTS"):
        run(k, "add_to_cart", dish_id="D0151")
    with pytest.raises(Rejection, match="ALLERGEN"):
        run(k, "update_cart", version=2, items={"D0003": 1})
    assert run(k, "view_cart")["quantities"] == {"D0001": 1}
    run(k, "update_cart", version=2, items={})
    assert run(k, "view_cart")["constraints"]["max_total"] == 400
    commerce.execute(k, "constraints", c.Constraints(max_total=700))
    assert run(k, "add_to_cart", dish_id="D0001", quantity=2)["total"] == 686


def test_process_restart_and_immutable_price():
    k = user()
    oid = run(k, "place_order", **preview(k))["order_id"]
    with pytest.raises(DBAPIError, match="Immutable order snapshot"):
        with transaction() as q:
            q("UPDATE order_items SET price=1 WHERE oid=:o", o=oid)
    with transaction() as q:
        q("UPDATE order_events SET at=at-interval '2 minutes' WHERE oid=:o", o=oid)
    child = """import sys,commerce,contracts
k,oid=sys.stdin.read().split()
print(commerce.execute(k,'track_order',contracts.Order(order_id=oid))['status'])"""
    result = subprocess.run(
        [sys.executable, "-B", "-c", child],
        input=k + " " + oid,
        text=True,
        capture_output=True,
        check=True,
        timeout=30,
    )
    assert result.stdout.strip() == "ACCEPTED"
    assert run(k, "cancel_order", order_id=oid)["status"] == "CANCELLED"
    with pytest.raises(Rejection, match="TOO_LATE"):
        run(k, "cancel_order", order_id=oid)


def test_profile_change_invalidates_quote():
    k = user()
    ticket = preview(k)
    accounts.manage(
        k, "profile", c.Profile(diet="jain", city="Bengaluru", budget=350, allergens=[])
    )
    with pytest.raises(Rejection, match="CART_CHANGED"):
        run(k, "place_order", **ticket)
    with pytest.raises(Rejection, match="DIET"):
        run(k, "preview_order")
