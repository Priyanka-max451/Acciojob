import asyncio
import logging
import os
import time
from contextlib import asynccontextmanager

import httpx
import jsonschema
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from contracts import TOOLS, Result
from safety import require


def endpoint():
    if os.getenv("VERCEL") == "1" and os.getenv("VERCEL_PROJECT_PRODUCTION_URL"):
        return "https://" + os.environ["VERCEL_PROJECT_PRODUCTION_URL"] + "/mcp"
    return os.getenv("GENIE_MCP_URL", "http://127.0.0.1:8000/mcp")


@asynccontextmanager
async def open_session(auth):
    async with httpx.AsyncClient(
        headers={"Authorization": auth}, timeout=30, trust_env=False
    ) as client:
        async with streamable_http_client(endpoint(), http_client=client) as (r, w, _):
            async with ClientSession(r, w) as session:
                await asyncio.wait_for(session.initialize(), 15)
                registry = await asyncio.wait_for(session.list_tools(), 15)
                yield session, {x.name: x for x in registry.tools if x.name in TOOLS}


@asynccontextmanager
async def connect(auth):
    # Only initialization and discovery may be retried. Never replay the caller's block.
    for attempt in range(2):
        ready = False
        try:
            async with open_session(auth) as pair:
                ready = True
                yield pair
                return
        except Exception as exc:  # noqa: BLE001 - SDK transports can raise exception groups
            if ready or attempt:
                raise
            logging.getLogger("uvicorn.error").warning(
                '{"operation":"mcp_handshake_retry","cause":"%s"}', type(exc).__name__
            )
            await asyncio.sleep(0.3)


class Gateway:
    def __init__(self, session, tools, emit):
        self.session = session
        self.tools = tools
        self.emit = emit
        self.seen = set()

    async def call(self, name, **args):
        import json

        key = (name, json.dumps(args, sort_keys=True))
        require(
            name in self.tools and key not in self.seen and len(self.seen) < 10,
            "TOOL_LIMIT",
        )
        self.seen.add(key)
        tool = self.tools[name]
        jsonschema.validate(args, tool.inputSchema)
        permitted = {
            "quantity",
            "dish_id",
            "restaurant_id",
            "version",
            "limit",
            "max_eta",
            "max_total",
            "min_spice",
            "max_spice",
        }
        info = {
            "name": name,
            "inputs": {k: v for k, v in args.items() if k in permitted},
        }
        self.emit("tool_start", **info)
        start = time.monotonic()
        code = "TRANSPORT"
        summary = {}
        try:
            reply = await asyncio.wait_for(self.session.call_tool(name, args), 30)
            code = "INVALID_RESPONSE"
            jsonschema.validate(reply.structuredContent, tool.outputSchema)
            result = Result.model_validate(reply.structuredContent, strict=True)
            require(result.ok and not reply.isError, result.code)
            data = result.data
            required = {
                "search_restaurants": ["items", "matches"],
                "get_menu": ["items", "matches"],
                "order_history": ["orders"],
                "place_order": ["order_id", "status"],
                "track_order": ["order_id", "status"],
                "cancel_order": ["order_id", "status"],
                "approve_high_value": ["approved"],
                "preview_order": [
                    "confirmation_id",
                    "expires",
                    "items",
                    "total",
                    "version",
                    "high_value",
                ],
            }
            require(
                all(
                    x in data
                    for x in required.get(
                        name, ["items", "total", "version", "quantities"]
                    )
                ),
                "INVALID_RESPONSE",
            )
            code = "OK"
            summary = {
                k: v
                for k, v in data.items()
                if k in ("status", "matches", "total", "eta", "version")
            }
            return data
        except Exception as error:  # noqa: BLE001
            from safety import Rejection

            if isinstance(error, Rejection):
                code = str(error)
            raise
        finally:
            self.emit(
                "tool_result",
                **info,
                code=code,
                summary=summary,
                ms=round((time.monotonic() - start) * 1000),
            )
