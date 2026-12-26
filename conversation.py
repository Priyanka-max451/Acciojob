"""User-scoped, revisioned turns. No identity supplied by the browser is trusted."""

import asyncio
import json
import logging
import time
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from pydantic import Field, SecretStr
from starlette.concurrency import run_in_threadpool

from accounts import identity
from agent import respond
from contracts import Input
from database import transaction
from gateway import Gateway, connect
from provider import gateway_identity
from safety import Rejection, require

router = APIRouter(prefix="/api/threads")
jobs = set()
log = logging.getLogger("uvicorn.error")


class Turn(Input):
    revision: int = Field(ge=0)
    message: str = Field(min_length=1, max_length=1200)
    password: SecretStr | None = Field(default=None, max_length=128)
    cart_version: int | None = Field(default=None, ge=0)


@router.get("")
def listing(request: Request):
    with transaction() as q:
        u = identity(q, request.state.key)
        return [
            dict(x)
            for x in q(
                """SELECT id,revision,updated,
        coalesce((SELECT left(body,55) FROM messages WHERE conversation=c.id AND role='user' ORDER BY id LIMIT 1),'New chat') title
        FROM conversations c WHERE uid=:u ORDER BY updated DESC LIMIT 80""",
                u=u,
            ).mappings()
        ]


@router.post("")
def new(request: Request):
    with transaction() as q:
        return {
            "id": q(
                "INSERT INTO conversations(uid) VALUES (:u) RETURNING id",
                u=identity(q, request.state.key),
            ).scalar_one()
        }


def load(q, key, cid):
    row = q(
        """SELECT state,revision,coalesce(busy_until>clock_timestamp(),false) busy FROM conversations
        WHERE uid=:u AND id=:c FOR UPDATE""",
        u=identity(q, key),
        c=cid,
    ).first()
    require(row, "THREAD_NOT_FOUND")
    return row


@router.get("/{cid}")
def history(request: Request, cid: UUID):
    with transaction() as q:
        row = load(q, request.state.key, cid)
        messages = (
            q(
                """SELECT id,role,body,payload FROM messages WHERE conversation=:c ORDER BY id DESC LIMIT 100""",
                c=cid,
            )
            .mappings()
            .all()
        )
        return {
            "revision": row.revision,
            "busy": row.busy,
            "messages": [dict(m) for m in reversed(messages)],
        }


def begin(key, cid, turn):
    with transaction() as q:
        row = load(q, key, cid)
        require(not row.busy and row.revision == turn.revision, "STALE_TURN")
        state = row.state
        if row.busy is False and state.get("interrupted"):
            state = {"interrupted": True}
        q(
            """UPDATE conversations SET revision=revision+1,busy_until=now()+interval '110 seconds',
            state='{"interrupted": true}',updated=now() WHERE id=:c""",
            c=cid,
        )
        q(
            "INSERT INTO messages(conversation,role,body) VALUES (:c,'user',:b)",
            c=cid,
            b=turn.message,
        )
        return state


def check_subscription(key, cid, oid):
    with transaction() as q:
        load(q, key, cid)
        event = {
            "events": [{"type": "status_changed", "order": {"order_id": str(oid)}}]
        }
        require(
            q(
                """SELECT EXISTS (SELECT 1 FROM messages WHERE conversation=:c
            AND role='assistant' AND payload @> CAST(:event AS jsonb))""",
                c=cid,
                event=json.dumps(event),
            ).scalar_one(),
            "ORDER_NOT_FOUND",
        )


@router.get("/{cid}/status/{oid}")
async def order_feed(request: Request, cid: UUID, oid: UUID):
    """Stream current state on connect and transitions afterwards, including after a restart."""
    await run_in_threadpool(check_subscription, request.state.key, cid, oid)
    auth = request.headers["authorization"]

    def record(kind, **data):
        if kind == "tool_result":
            log.info(json.dumps({"operation": "live_tracking", **data}))

    async def stream():
        previous = request.headers.get("last-event-id", "")
        try:
            for _ in range(60):
                if await request.is_disconnected():
                    return
                async with connect(auth) as (session, tools):
                    order = await Gateway(session, tools, record).call(
                        "track_order", order_id=str(oid)
                    )
                current = f"{oid}.{order['status']}"
                if current != previous:
                    yield f"id: {current}\nevent: status_changed\ndata: {json.dumps(order)}\n\n"
                    previous = current
                else:
                    yield ": heartbeat\n\n"
                if order["status"] in ("CANCELLED", "DELIVERED"):
                    return
                await asyncio.sleep(10)
        except Exception:  # noqa: BLE001 - close safely and let EventSource reconnect
            log.warning('{"operation":"tracking_disconnected"}')
            yield "retry: 10000\n\n"

    return StreamingResponse(
        stream(), media_type="text/event-stream", headers={"X-Accel-Buffering": "no"}
    )


def save(cid, revision, state, events):
    text = "".join(e["text"] for e in events if e["type"] == "text_delta")
    with transaction() as q:
        require(
            q(
                """UPDATE conversations SET state=CAST(:s AS jsonb),busy_until=NULL,updated=now()
            WHERE id=:c AND revision=:r""",
                c=cid,
                s=json.dumps(state),
                r=revision,
            ).rowcount,
            "STALE_TURN",
        )
        q(
            """INSERT INTO messages(conversation,role,body,payload) VALUES
          (:c,'assistant',:b,CAST(:p AS jsonb))""",
            c=cid,
            b=text,
            p=json.dumps({"events": events}),
        )


Event = Literal[
    "message_start",
    "text_delta",
    "tool_start",
    "tool_result",
    "cart_updated",
    "preview",
    "confirmation_required",
    "high_value_required",
    "order_placed",
    "status_changed",
    "recommendations",
    "alternative",
    "provider",
    "error",
    "complete",
]


@router.post("/{cid}")
async def chat(request: Request, cid: UUID, turn: Turn):
    state = await run_in_threadpool(begin, request.state.key, cid, turn)
    queue = asyncio.Queue()
    events = []
    revision = turn.revision + 1
    auth = request.headers["authorization"]

    def emit(kind: Event, **data):
        event = dict(type=kind, **data)
        events.append(event)
        queue.put_nowait((len(events), event))

    async def produce():
        start = time.monotonic()
        emit("message_start", revision=revision)
        try:
            async with asyncio.timeout(85):
                await respond(auth, turn, state, emit)
        except Exception as exc:  # noqa: BLE001 - SDK task groups wrap domain rejections
            cause = exc
            while isinstance(cause, BaseExceptionGroup):
                cause = cause.exceptions[0]
            code = str(cause) if isinstance(cause, Rejection) else "CONNECTION"
            if code != "INVALID_LOGIN":
                state.pop("pending", None)
            state["phase"] = "ERROR_RECOVERY"
            emit("error", code=code)
            emit(
                "text_delta",
                text={
                    "BUDGET": "That would go over your limit. Would you like to reduce the quantity or find a cheaper option?",
                    "DIET": "That conflicts with your dietary settings. Would you like another option?",
                    "ALLERGEN": "A listed allergen conflicts with your restrictions. Shall I look for alternatives?",
                    "MULTIPLE_RESTAURANTS": "Your cart can hold one restaurant at a time. Remove the current items first.",
                    "EXPIRED": "The preview expired. Review your cart again.",
                    "CART_CHANGED": "Your cart changed. Review the latest version before confirming.",
                    "EMPTY_CART": "Your cart is empty. What would you like to eat?",
                    "INVALID_LOGIN": "Password rejected. Review again to restart approval.",
                    "TOO_LATE": "That order can no longer be cancelled.",
                    "CLOSED": "That restaurant is closed now. Try a different restaurant.",
                    "ETA": "That would exceed your delivery deadline. Try a faster option.",
                    "NO_APPROVAL": "There is no current preview to confirm. Review your cart first.",
                    "CONNECTION": "I lost the connection. Check your cart and order history before trying again.",
                }.get(
                    code,
                    "I couldn't complete that request. Review your cart and restrictions.",
                ),
            )
        try:
            await run_in_threadpool(save, cid, revision, state, events)
            emit("complete", revision=revision, phase=state.get("phase", "DISCOVERING"))
        except Exception:  # noqa: BLE001 - never send a database exception to a browser
            emit("error", code="PERSISTENCE")
        finally:
            log.info(
                json.dumps(
                    {
                        "operation": "genie",
                        "ms": round((time.monotonic() - start) * 1000),
                        "tools": [e for e in events if e["type"] == "tool_result"],
                        "errors": [e["code"] for e in events if e["type"] == "error"],
                        "provider": next(
                            (e for e in events if e["type"] == "provider"), None
                        ),
                    }
                )
            )
            queue.put_nowait(None)

    async def stream():
        try:
            while item := await queue.get():
                i, e = item
                yield f"id: {revision}.{i}\nevent: {e['type']}\ndata: {json.dumps(e)}\n\n"
        except asyncio.CancelledError:
            log.info('{"operation":"stream_disconnect"}')
            raise

    token = gateway_identity.set(request.headers.get("x-vercel-oidc-token", ""))
    try:
        task = asyncio.create_task(produce())
    finally:
        gateway_identity.reset(token)
    jobs.add(task)
    task.add_done_callback(jobs.discard)
    return StreamingResponse(
        stream(), media_type="text/event-stream", headers={"X-Accel-Buffering": "no"}
    )
