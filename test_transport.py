import asyncio
import socket
import threading
import time
from datetime import time as hour

import httpx
import pytest
import uvicorn
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

import catalogue
from api import app

PROFILE = {"city": "Bengaluru", "diet": "veg", "allergens": ["peanut"], "budget": 400}


@pytest.fixture(scope="module", name="url")
def server_url():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        server = uvicorn.Server(
            uvicorn.Config(app, access_log=False, log_level="warning")
        )
        thread = threading.Thread(
            target=server.run, kwargs={"sockets": [sock]}, daemon=True
        )
        thread.start()
        try:
            for _ in range(200):
                if server.started:
                    break
                time.sleep(0.05)
            assert server.started
            yield f"http://127.0.0.1:{port}"
        finally:
            server.should_exit = True
            thread.join(10)


async def client(url, qty):
    async with httpx.AsyncClient(base_url=url, trust_env=False, timeout=15) as http:
        response = await http.post("/api/eval/token", json=PROFILE)
        assert set(response.json()) == {"token"}
        http.headers["Authorization"] = "Bearer " + response.json()["token"]
        async with streamable_http_client(url + "/mcp", http_client=http) as (r, w, _):
            async with ClientSession(r, w) as s:
                await s.initialize()
                names = {t.name for t in (await s.list_tools()).tools}

                async def call(name, **args):
                    assert name in names
                    out = await s.call_tool(name, args)
                    assert not out.isError, out.content
                    return out.structuredContent["data"]

                assert (await call("search_restaurants", max_price=350))["matches"]
                assert (await call("get_menu", restaurant_id="R001"))["items"]
                bad = await s.call_tool(
                    "add_to_cart", {"dish_id": "D0001", "quantity": 0}
                )
                assert bad.isError and bad.structuredContent["code"] == "INVALID_INPUT"
                assert (
                    await s.call_tool("add_to_cart", {"dish_id": "D0002"})
                ).structuredContent["code"] == "DIET"
                await call("add_to_cart", dish_id="D0001", quantity=qty)
                cart = await call("view_cart")
                assert cart["total"] == 343 * qty
                ticket = await call("preview_order")
                order = await call(
                    "place_order", confirmation_id=ticket["confirmation_id"]
                )
                oid = order["order_id"]
                assert (await call("track_order", order_id=oid))["items"][0][
                    "quantity"
                ] == qty
                assert (await call("cancel_order", order_id=oid))[
                    "status"
                ] == "CANCELLED"
                assert (await call("track_order", order_id=oid))[
                    "status"
                ] == "CANCELLED"
                return cart["cart_id"]


def test_protocol(url, monkeypatch):
    monkeypatch.setattr(catalogue, "local_time", lambda: hour(19))

    async def run():
        a, b = await asyncio.gather(client(url, 1), client(url, 2))
        assert a != b

    asyncio.run(run())


def test_bearer(url):
    with httpx.Client(base_url=url, trust_env=False) as h:
        for key in ("", "Bearer " + "a" * 43):
            assert (
                h.post("/mcp", json={}, headers={"Authorization": key}).status_code
                == 401
            )
        assert (
            h.post("/api/eval/token", json=dict(PROFILE, uid="forged")).status_code
            == 422
        )
        assert h.post("/api/eval/token", content="a" * 70000).status_code == 413
        assert h.get("/ready").is_success
