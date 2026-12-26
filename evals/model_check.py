"""Exercise the actual hosted CPU adapter in isolation without customer input."""

import asyncio
import os
from types import SimpleNamespace

from contracts import Search
from inference import MODEL
from provider import ChatPlanner


async def main():
    os.environ.update(GENIE_MODEL=MODEL, GENIE_PROVIDER_URL="local://llama.cpp")
    tool = SimpleNamespace(
        name="search_restaurants",
        description="Search safe menu items",
        inputSchema=Search.model_json_schema(),
    )
    for message in ("Find masala dosa", "Chinese food without soy"):
        proposal, metrics = await ChatPlanner().propose(message, {tool.name: tool})
        print(proposal, metrics)
        assert metrics["status"] == "tool_call"
        assert metrics["input_tokens"] and metrics["output_tokens"]
        assert all(k in {"dish_name", "cuisine", "restaurant_name"} for k in proposal)


if __name__ == "__main__":
    asyncio.run(main())
