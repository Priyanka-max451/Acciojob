import json
import logging
import os
import time
import uuid
from collections import OrderedDict, deque
from contextlib import asynccontextmanager
from pathlib import Path

from anyio import to_thread
from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse
from mcp import types
from mcp.server.lowlevel import Server
from mcp.server.streamable_http_manager import StreamableHTTPSessionManager
from pydantic import Field, SecretStr, ValidationError
from sqlalchemy.exc import SQLAlchemyError
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.routing import Route

import accounts
import commerce
import contracts as c
from conversation import router
from database import engine, transaction
from safety import Rejection, require

server = Server("Twiggy Genie")
logger = logging.getLogger("uvicorn.error")
buckets = OrderedDict()


def error(code, status):
    return JSONResponse({"ok": False, "code": code, "data": {}}, status_code=status)


def dispatch(key, name, body):
    require(name in c.TOOLS, "UNKNOWN_TOOL")
    data = commerce.execute(key, name, body)
    return c.Result(ok=True, code="OK", data=jsonable_encoder(data))


@server.list_tools()
async def list_tools():
    return [
        types.Tool(
            name=name,
            description=description,
            inputSchema=model.model_json_schema(),
            outputSchema=c.Result.model_json_schema(),
            annotations=types.ToolAnnotations(
                readOnlyHint=name in c.READ,
                destructiveHint=name not in c.READ,
                openWorldHint=False,
            ),
        )
        for name, (model, description) in c.TOOLS.items()
    ]


@server.call_tool(validate_input=False)
async def invoke(name, arguments):
    try:
        require(name in c.TOOLS, "UNKNOWN_TOOL")
        model = c.TOOLS[name][0].model_validate(arguments)
        key = server.request_context.request.state.key
        result = await to_thread.run_sync(dispatch, key, name, model)
        return result.model_dump()
    except ValidationError:
        code = "INVALID_INPUT"
    except Rejection as e:
        code = str(e)
    except Exception as e:  # noqa: BLE001 - redact faults at the MCP boundary
        logger.error(json.dumps({"failure": type(e).__name__}))
        code = "INTERNAL"
    data = {"ok": False, "code": code, "data": {}}
    return types.CallToolResult(
        isError=True,
        structuredContent=data,
        content=[types.TextContent(type="text", text=json.dumps(data))],
    )


@asynccontextmanager
async def lifespan(app):
    if os.getenv("GENIE_BOOTSTRAP") == "1":
        from bootstrap_runtime import bootstrap

        await to_thread.run_sync(bootstrap)
    manager = StreamableHTTPSessionManager(
        app=server, json_response=True, stateless=True, max_request_body_size=65536
    )
    app.state.manager = manager
    async with manager.run():
        yield
    if engine is not None:
        engine.dispose()


app = FastAPI(lifespan=lifespan, debug=False)
app.include_router(router)
hosts = os.getenv("ALLOWED_HOSTS", "127.0.0.1,localhost,testserver").split(",")
if hostname := os.getenv("RENDER_EXTERNAL_HOSTNAME"):
    hosts.append(hostname)
if os.getenv("VERCEL") == "1":
    hosts.extend(
        os.environ[k]
        for k in ("VERCEL_URL", "VERCEL_PROJECT_PRODUCTION_URL", "VERCEL_BRANCH_URL")
        if os.environ.get(k)
    )
app.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts)


def allowed(client, path):
    category, limit = (
        ("auth", 12)
        if path in ("/api/login", "/api/signup", "/api/approve")
        else ("eval", 120)
        if path == "/api/eval/token"
        else ("api", 1200)
    )
    key = (client, category)
    now = time.monotonic()
    queue = buckets.setdefault(key, deque())
    buckets.move_to_end(key)
    if len(buckets) > 10000:
        buckets.popitem(last=False)
    while queue and queue[0] < now - 60:
        queue.popleft()
    if len(queue) >= limit:
        return False
    queue.append(now)
    return True


@app.middleware("http")
async def perimeter(request, call_next):
    rid = uuid.uuid4().hex
    path = request.url.path
    try:
        if engine is None and path != "/health":
            return error("NOT_READY", 503)
        if not allowed(request.client.host if request.client else "-", path):
            return error("RATE_LIMIT", 429)
        if request.headers.get("origin") and request.headers["origin"] != str(
            request.base_url
        ).rstrip("/"):
            return error("ORIGIN", 403)
        if request.method in ("POST", "PUT", "PATCH"):
            size = request.headers.get("content-length", "")
            if not size.isdigit() or len(size) > 6 or int(size) > 65536:
                return error("BODY_SIZE", 413)
        if path.startswith("/mcp") or (
            path.startswith("/api/")
            and path not in ("/api/eval/token", "/api/login", "/api/signup")
        ):
            request.state.key = await to_thread.run_sync(
                accounts.authenticate, request.headers.get("authorization", "")
            )
        response = await call_next(request)
    except Rejection:
        return error("UNAUTHORIZED", 401)
    except Exception as e:  # noqa: BLE001 - redact faults at the HTTP boundary
        logger.error(json.dumps({"id": rid, "failure": type(e).__name__}))
        response = error("INTERNAL", 500)
    response.headers["X-Request-ID"] = rid
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    logger.info(
        json.dumps(
            {"id": rid, "status": response.status_code, "method": request.method}
        )
    )
    return response


@app.exception_handler(Rejection)
async def rejected(request, e):
    return error(str(e), 401 if str(e) in ("UNAUTHORIZED", "INVALID_LOGIN") else 409)


@app.exception_handler(RequestValidationError)
async def invalid(request, e):
    return error("INVALID_INPUT", 422)


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/ready")
def ready():
    try:
        with transaction() as q:
            if q("SELECT count(*) FROM dishes").scalar() != 3000:
                return error("NOT_READY", 503)
    except SQLAlchemyError:
        return error("NOT_READY", 503)
    return {"ok": True}


@app.post("/api/eval/token", response_model=c.Token)
def evaluation(body: c.Profile):
    return accounts.register(body)


@app.post("/api/signup", response_model=c.Token)
def signup(body: c.Signup):
    return accounts.register(body.profile, body)


@app.post("/api/login", response_model=c.Token)
def login(body: c.Login):
    return accounts.login(body)


@app.post("/api/logout")
def logout(request: Request):
    return accounts.manage(request.state.key, "logout", None)


@app.get("/api/profile")
def restore(request: Request):
    return accounts.manage(request.state.key, "restore", None)


@app.put("/api/profile")
def update(request: Request, body: c.Profile):
    return accounts.manage(request.state.key, "profile", body)


@app.put("/api/address")
def address(request: Request, body: c.Address):
    return accounts.manage(request.state.key, "address", body)


@app.delete("/api/address")
def remove(request: Request):
    return accounts.manage(request.state.key, "delete_address", None)


@app.put("/api/constraints")
def constraints(request: Request, body: c.Constraints):
    return commerce.execute(request.state.key, "constraints", body)


class Approval(c.Confirmation):
    password: SecretStr = Field(min_length=12, max_length=128)


@app.post("/api/approve")
def approve(request: Request, body: Approval):
    return commerce.execute(
        request.state.key, "approve_high_value", body, body.password.get_secret_value()
    )


@app.get("/approve", response_class=HTMLResponse)
def page():
    return HTMLResponse(
        Path(__file__).with_name("approval.html").read_text(encoding="utf8"),
        headers={
            "Content-Security-Policy": "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; form-action 'none'"
        },
    )


def add_route(name, model, description):
    def endpoint(request: Request, body: model):
        return dispatch(request.state.key, name, body)

    app.add_api_route(
        "/api/" + name,
        endpoint,
        methods=["POST"],
        response_model=c.Result,
        name=name,
        description=description,
    )


for name, (model, description) in c.TOOLS.items():
    add_route(name, model, description)


class MCP:
    async def __call__(self, scope, receive, send):
        await app.state.manager.handle_request(scope, receive, send)


app.router.routes.append(
    Route("/mcp", endpoint=MCP(), methods=["GET", "POST", "DELETE"])
)
