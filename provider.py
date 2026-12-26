"""Read-only language proposals. No model sees identities, cart contents or tool output."""

import asyncio
import os
import time
from contextvars import ContextVar
from typing import Protocol

import httpx

from contracts import Search

gateway_identity = ContextVar("gateway_identity", default="")
VERCEL_CHAT = "https://ai-gateway.vercel.sh/v1/chat/completions"


class Planner(Protocol):
    async def propose(self, message: str, tools: dict) -> tuple[dict, dict]: ...


class ChatPlanner:
    """Ollama native and OpenAI-compatible Chat Completions providers."""

    async def propose(self, message, tools):
        import json

        model = os.getenv("GENIE_MODEL", "")
        url = os.getenv("GENIE_PROVIDER_URL", "")
        ollama = url.endswith("/api/chat")
        metrics = {
            "model": model,
            "provider": "ollama" if ollama else "chat-completions",
            "status": "unconfigured",
        }
        if not model or not url:
            return {}, metrics
        keys = {
            "dish_name",
            "restaurant_name",
            "cuisine",
        }
        discovered = tools["search_restaurants"]
        fields = {
            k: {
                "type": v.get("type", "string"),
                **({"items": {"type": "string"}} if k == "allergens" else {}),
            }
            for k, v in discovered.inputSchema["properties"].items()
            if k in keys
        }
        body = {
            "model": model,
            "stream": False,
            "messages": [
                {
                    "role": "system",
                    "content": "Call search_restaurants. Extract a dish name, cuisine or restaurant. Omit other preferences. Use an empty object for a general search.",
                },
                {"role": "user", "content": message},
            ],
            "tools": [
                {
                    "type": "function",
                    "function": {
                        "name": discovered.name,
                        "description": discovered.description,
                        "parameters": {"type": "object", "properties": fields},
                    },
                }
            ],
        }
        headers = {}
        if ollama:
            body.update(
                think=False,
                options={
                    "temperature": 0,
                    "num_ctx": 2048,
                    "num_predict": 150,
                    "num_thread": 2,
                },
                keep_alive="15s",
            )
        else:
            credential = os.getenv("GENIE_API_KEY", "")
            if url == VERCEL_CHAT and os.getenv("VERCEL") == "1":
                credential = gateway_identity.get() or os.getenv(
                    "VERCEL_OIDC_TOKEN", ""
                )
            headers["Authorization"] = "Bearer " + credential
            body.update(temperature=0, tool_choice="required", max_tokens=160)
        start = time.monotonic()
        try:
            if url == "local://llama.cpp":
                from inference import MODEL, infer

                metrics["provider"] = "llama.cpp"
                if model != MODEL:
                    raise ValueError()
                args, usage = await asyncio.to_thread(
                    infer, message, body["tools"][0]["function"]
                )
                metrics.update(
                    input_tokens=usage["prompt_tokens"],
                    output_tokens=usage["completion_tokens"],
                    tokens=usage["total_tokens"],
                )
                validated = Search.model_validate(
                    {k: v for k, v in args.items() if k in keys and v}
                )
                metrics["status"] = "tool_call"
                return validated.model_dump(
                    exclude_unset=True, exclude_none=True
                ), metrics
            async with httpx.AsyncClient(timeout=35, trust_env=False) as client:
                response = await client.post(url, json=body, headers=headers)
                response.raise_for_status()
                result = response.json()
            usage = result.get("usage") or {}
            inp = (
                result.get("prompt_eval_count")
                if ollama
                else usage.get("prompt_tokens")
            )
            out = result.get("eval_count") if ollama else usage.get("completion_tokens")
            if type(inp) is int and type(out) is int:
                metrics.update(input_tokens=inp, output_tokens=out, tokens=inp + out)
            elif usage.get("total_tokens") is not None:
                metrics["tokens"] = usage["total_tokens"]
            msg = result["message"] if ollama else result["choices"][0]["message"]
            call = msg["tool_calls"][0]["function"]
            if call["name"] != "search_restaurants":
                raise ValueError()
            args = call["arguments"]
            if isinstance(args, str):
                args = json.loads(args)
            if not isinstance(args, dict):
                raise ValueError()
            # Discard model-invented fields. Only the policy parser can set limits.
            args = {k: v for k, v in args.items() if k in keys and v}
            args = Search.model_validate(args).model_dump(
                exclude_unset=True, exclude_none=True
            )
            metrics["status"] = "tool_call"
            return args, metrics
        except (
            ImportError,
            OSError,
            RuntimeError,
            httpx.HTTPError,
            ValueError,
            TypeError,
            IndexError,
            KeyError,
            AttributeError,
        ):
            metrics["status"] = "fallback"
            return {}, metrics
        finally:
            metrics["ms"] = round((time.monotonic() - start) * 1000)
