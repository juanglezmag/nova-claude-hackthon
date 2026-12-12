"""Part 4. MCP server for bring-your-own-agent: the user's own assistant (claude.ai, Claude Code, ChatGPT) connects to
/mcp/a/{token}, where the token is the profile's edit token. Mounted by app.main. No authentication header: the URL is the secret,
so its path is never logged (see hide_connector_paths)."""
from __future__ import annotations

import logging

from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations

from app.contracts import DEFAULT_EVENT
from app.platform import auth
from app.platform.store import store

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
    pid = auth.pid_for_token(token)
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


def build_app():
    """The ASGI app to mount at /mcp/a/{token}."""
    return mcp.streamable_http_app(streamable_http_path="/", stateless_http=True, json_response=True,
                                   transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False))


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
    for name in ("uvicorn.access", "uvicorn"):
        lg = logging.getLogger(name)
        if not any(isinstance(f, _HideConnector) for f in lg.filters):
            lg.addFilter(_HideConnector())
