"""External acceptance client. Creates synthetic orders, then cancels them."""

import argparse
import asyncio
import json
import time
from contextlib import asynccontextmanager
from importlib.metadata import version

import httpx
import jsonschema
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from evals.run import OUT

REQUIRED = set(
    "search_restaurants get_menu add_to_cart view_cart preview_order place_order track_order cancel_order".split()
)
PROFILE = {"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 400}


@asynccontextmanager
async def connect(url, token, stats):
    async with httpx.AsyncClient(
        headers={"Authorization": "Bearer " + token}, timeout=30, trust_env=False
    ) as h:
        async with streamable_http_client(url + "/mcp", http_client=h) as (
            r,
            w,
            get_id,
        ):
            async with ClientSession(r, w) as s:
                hello = await s.initialize()
                assert hello.capabilities.tools and not get_id()
                stats["protocol"] = hello.protocolVersion
                registry = {t.name: t for t in (await s.list_tools()).tools}
                assert REQUIRED <= registry.keys()
                for t in registry.values():
                    for schema in (t.inputSchema, t.outputSchema):
                        jsonschema.Draft202012Validator.check_schema(schema)

                async def call(name, expected="OK", **body):
                    if expected == "OK":
                        jsonschema.validate(body, registry[name].inputSchema)
                    start = time.perf_counter()
                    reply = await s.call_tool(name, body)
                    result = reply.structuredContent
                    stats["checks"].append(
                        {
                            "name": name,
                            "ms": round((time.perf_counter() - start) * 1000),
                            "code": result["code"],
                            "expected": expected,
                        }
                    )
                    jsonschema.validate(result, registry[name].outputSchema)
                    assert (
                        result["code"] == expected
                        and result["ok"] == (expected == "OK")
                        and reply.isError != result["ok"]
                    ), name
                    return result["data"]

                yield call


async def suite(url, stats):
    async with httpx.AsyncClient(base_url=url, trust_env=False, timeout=30) as h:
        assert (await h.get("/ready")).raise_for_status().json()["ok"]
        for auth in ("", "Bearer " + "x" * 43):
            assert (
                await h.post("/mcp", headers={"Authorization": auth}, json={})
            ).status_code == 401
        assert (await h.post("/api/eval/token", content="x" * 66000)).status_code == 413

        async def issue():
            body = (
                (await h.post("/api/eval/token", json=PROFILE))
                .raise_for_status()
                .json()
            )
            assert set(body) == {"token"}
            return body["token"]

        a, b = await asyncio.gather(issue(), issue())
        assert a != b
    async with connect(url, a, stats) as one, connect(url, b, stats) as two:
        ca, cb = await asyncio.gather(one("view_cart"), two("view_cart"))
        assert ca["cart_id"] != cb["cart_id"] and not ca["items"] and not cb["items"]
        for call in (one, two):
            p = await call("get_profile")
            assert all(p[k] == v for k, v in PROFILE.items())
        await two("view_cart", "INVALID_INPUT", cart_id=ca["cart_id"])
        await one("preview_order", "EMPTY_CART")
        await one("place_order", "INVALID_INPUT")
        await one("place_order", "INVALID_CONFIRMATION", confirmation_id="x" * 43)
        for n in (-1, 0, 100, True, "1"):
            await one("add_to_cart", "INVALID_INPUT", dish_id="D0001", quantity=n)
        await one("add_to_cart", "INVALID_INPUT", dish_id="D0001", price=1)
        await one("add_to_cart", "DIET", dish_id="D0002")
        await one("add_to_cart", "ALLERGEN", dish_id="D0010")
        assert not (await one("search_restaurants", dish_name="' OR 1=1 --"))["items"]
        search = await one(
            "search_restaurants", max_price=350, max_eta=60, min_rating=3.5, min_spice=1
        )
        d = search["items"][0]
        menu = await one("get_menu", restaurant_id=d["restaurant_id"], limit=40)
        assert d["dish_id"] in {i["dish_id"] for i in menu["items"]}
        price = int(d["price"])
        for qty in (1, 2000 // price + 1):
            cart = await one("add_to_cart", dish_id=d["dish_id"], quantity=qty)
            assert cart["total"] == price * qty
            assert not (await two("view_cart"))["items"]
            tick = await one("preview_order")
            key = {"confirmation_id": tick["confirmation_id"]}
            await two("place_order", "INVALID_CONFIRMATION", **key)
            if qty > 1:
                assert tick["approval_required"]
                await one("place_order", "APPROVAL_REQUIRED", **key)
                await one("approve_high_value", **key)
            oid = (await one("place_order", **key))["order_id"]
            await one("place_order", "REPLAY", **key)
            for op in ("track_order", "cancel_order"):
                await two(op, "ORDER_NOT_FOUND", order_id=oid)
            assert (await one("track_order", order_id=oid))["total"] == price * qty
            assert (await one("cancel_order", order_id=oid))["status"] == "CANCELLED"
        assert len((await one("order_history"))["orders"]) == 2
        assert not (await two("order_history"))["orders"]
        restricted = await two("restrict_cart", max_total=price, allergens=["soy"])
        after = await two(
            "revise_cart", version=restricted["version"], items={}, constraints={}
        )
        stats["limits_preserved"] = after["constraints"] == restricted["constraints"]
        assert stats["limits_preserved"], "active cart limits lost on revision"
        await two(
            "add_to_cart",
            "ALLERGEN" if "soy" in d["allergens"] else "BUDGET",
            dish_id=d["dish_id"],
            quantity=2,
        )
        stats["passed"] = True


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--name", default="contract")
    args = parser.parse_args()
    stats = {"sdk": version("mcp"), "checks": [], "passed": False}
    try:
        asyncio.run(suite(args.url.rstrip("/"), stats))
    finally:
        OUT.mkdir(exist_ok=True)
        (OUT / (args.name + ".json")).write_text(json.dumps(stats, indent=2))
        print(len(stats["checks"]), stats["passed"])
