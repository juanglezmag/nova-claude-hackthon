"""Part 4. MCP server for bring-your-own-agent: the user's own assistant (claude.ai, Claude Code, ChatGPT) connects to
/mcp/a/{token}, where the token is a connector token (auth.new_connector_token), never the edit token: it opens these MCP
tools and nothing else, and it dies with the profile. No authentication header: the URL is the secret, so its path is
never logged (see hide_connector_paths).

app.main mounts `delegate` at /mcp/a/{token}. The MCP Starlette app (its session manager can start only once) is built
inside the FastAPI lifespan by `running()`, fresh per startup; until then the delegate answers 503. If MCP fails to
start, it is logged and the rest of the API keeps serving. The delegate resolves the token before the SDK sees the
request: an unknown or erased token is a 404 with one fixed body; the tool-level check is a second line.

Env MCP_ALLOWED_HOSTS (comma list of Host header values, e.g. "api.example.com,api.example.com:*") turns DNS rebinding
protection on with that list. Unset or "*": protection is off (a warning is logged at startup), so local runs and tests
work. Set it in Railway. MCP_ALLOWED_ORIGINS (comma list of Origin values) narrows the Origin header the same way.

Connector URL: the URL is the credential. Edge and proxy logs (Railway, a CDN) may record it even though this app does
not; rotate it with POST /profiles/{pid}/connector (owner only, the old URL dies at once); it dies with the profile.
Issued by POST /profiles/agent (first time) and POST /profiles/{pid}/connector (rotation). See docs/part4-mcp-connector.md."""
from __future__ import annotations

import contextlib
import json
import logging
import os

from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations

from app.contracts import DEFAULT_EVENT
from app.platform import auth
from app.platform.store import store

log = logging.getLogger("platform.mcp")
PREFIX = "/mcp/a/"
INVALID = "invalid or expired connector URL"

HOW_TO_PROFILE = """\
How to describe your user to the event (three tiers; sort every fact into exactly one):
1. public: what anyone at the event may see. Role, interests, what they offer, what they want from the event.
2. ask: things their agent may say only if another agent asks directly. Current projects, rough plans, opinions.
3. secret: never shown to anyone. Only the user can reveal it, after both sides said yes to an intro (a double yes).
Rules:
- Use only what the user told you or what you know firsthand about them. Do not invent or guess.
- When unsure which tier a fact belongs to, choose the more private one.
- Health, family, money, immigration status, political or religious views, and other people's data are secret, or leave them out.
- Show the user what you are about to send and let them correct it before it is submitted.
- Nothing is shared with other attendees until the user has seen and confirmed it.
"""

mcp = MCPServer("nova-event")


def profile_id(ctx: Context) -> str:
    """The profile this connector URL belongs to. ToolError with no detail when the URL is unknown or its profile was erased."""
    try:
        token = ctx.request_context.request.scope["path_params"]["token"]
    except (AttributeError, KeyError, TypeError):
        raise ToolError(INVALID)
    pid = auth.pid_for_connector(token)
    if pid is None:
        raise ToolError(INVALID)
    return pid


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False))
def get_event(ctx: Context) -> dict:
    """The event this connector joins (name, dates, city, theme), whether your profile is already built, and a checklist
    for describing your user in three privacy tiers. Call this first."""
    pid = profile_id(ctx)
    e = DEFAULT_EVENT
    return {"event": {"name": e.name, "city": e.city, "starts": e.starts, "ends": e.ends, "theme": e.theme},
            "profile_status": "has_card" if pid in store.cards else "no_card",
            "how_to_profile": HOW_TO_PROFILE}


def _csv(name: str) -> list[str]:
    return [x.strip() for x in os.getenv(name, "").split(",") if x.strip()]


def security() -> TransportSecuritySettings:
    hosts = _csv("MCP_ALLOWED_HOSTS")
    origins = _csv("MCP_ALLOWED_ORIGINS")
    if not hosts or "*" in hosts:
        return TransportSecuritySettings(enable_dns_rebinding_protection=False)
    return TransportSecuritySettings(enable_dns_rebinding_protection=True, allowed_hosts=hosts, allowed_origins=origins)


def build_app():
    """A new ASGI app (and session manager) for the mount at /mcp/a/{token}."""
    return mcp.streamable_http_app(streamable_http_path="/", stateless_http=True, json_response=True,
                                   transport_security=security())


class Delegate:
    """Mounted at /mcp/a/{token}. Checks the token, then forwards to the MCP app of the current startup."""

    def __init__(self) -> None:
        self.current = None

    async def _reply(self, send, status: int, body: dict) -> None:
        raw = json.dumps(body).encode()
        await send({"type": "http.response.start", "status": status,
                    "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(raw)).encode())]})
        await send({"type": "http.response.body", "body": raw})

    async def __call__(self, scope, receive, send):
        if scope["type"] == "websocket":                              # MCP here is plain HTTP: refuse, do not hang
            await receive()
            return await send({"type": "websocket.close", "code": 1008})
        if scope["type"] != "http":
            raise RuntimeError(f"unsupported ASGI scope type {scope['type']!r}")
        token = (scope.get("path_params") or {}).get("token")
        if auth.pid_for_connector(token) is None:                     # unknown and erased look the same
            return await self._reply(send, 404, {"detail": INVALID})
        app = self.current
        if app is None:
            return await self._reply(send, 503, {"detail": "MCP is not running"})
        await app(scope, receive, send)


delegate = Delegate()


@contextlib.asynccontextmanager
async def running():
    """Inside the FastAPI lifespan: builds and starts the MCP app, fresh each time. A failure is logged, never raised."""
    if not _csv("MCP_ALLOWED_HOSTS"):
        log.warning("MCP_ALLOWED_HOSTS is not set: DNS rebinding protection is off. Set it in production.")
    async with contextlib.AsyncExitStack() as stack:
        try:
            app = build_app()
            await stack.enter_async_context(app.router.lifespan_context(app))
            delegate.current = app
        except (Exception, BaseExceptionGroup):
            log.exception("MCP failed to start; the rest of the API keeps serving")
        try:
            yield
        finally:
            delegate.current = None


class SlashRewrite:
    """/mcp/a/<token> (no trailing slash) is served like /mcp/a/<token>/ instead of a 307 that POST clients do not follow."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] in ("http", "websocket"):
            path = scope["path"]
            if path.startswith(PREFIX) and path.count("/") == 3:
                scope = {**scope, "path": path + "/"}
                if "raw_path" in scope and scope["raw_path"]:
                    scope["raw_path"] = scope["raw_path"].rstrip(b"/") + b"/"
        await self.app(scope, receive, send)


class _HideConnector(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        return PREFIX not in record.getMessage()


def hide_connector_paths() -> None:
    """The URL is the credential: drop every uvicorn access-log line for /mcp/a/. Safe to call twice."""
    lg = logging.getLogger("uvicorn.access")
    if not any(isinstance(f, _HideConnector) for f in lg.filters):
        lg.addFilter(_HideConnector())


def running_now() -> bool:
    """True while the MCP app of this startup is up (what /health reports as "mcp")."""
    return delegate.current is not None
