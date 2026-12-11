"""Nova Recruiter MCP client (Part 1). Read-only people search for "people worth inviting".

Only two tools may ever be called: `search_create` and `search_results`. Anything else raises
`ForbiddenToolError` before a request leaves the process. Campaigns and messages on staging can
reach real people, so they are out by construction, not by convention.

Nova profiles never get an agent or a conversation: they are shown to the organiser as people
outside the room worth inviting.

Env:
  NOVA_MCP_URL     streamable HTTP endpoint (docs/nova-mcp.md)
  NOVA_TOKEN_FILE  OAuth token file written by `python -m app.people.nova_login` (default ~/.config/nova-hackathon/token.json),
                   refreshed automatically. Preferred over NOVA_MCP_TOKEN.
  NOVA_MCP_TOKEN   fallback raw OAuth access token, sent as `Authorization: Bearer ...`. Never logged.
  NOVA_TIMEOUT_S   total budget for one search, default 20 seconds.
"""
from __future__ import annotations

import asyncio
import concurrent.futures
import json
import logging
import os
from typing import Any

from app.contracts import Person
from app.people import nova_auth

log = logging.getLogger(__name__)

ALLOWED_TOOLS = frozenset({"search_create", "search_results"})
DEFAULT_TIMEOUT_S = 20.0


class ForbiddenToolError(RuntimeError):
    """A tool outside ALLOWED_TOOLS was requested. Raised before any network call."""


def check_tool(name: str) -> None:
    if name not in ALLOWED_TOOLS:
        raise ForbiddenToolError(f"Nova MCP tool {name!r} is not allowed; only {sorted(ALLOWED_TOOLS)}")


async def call_tool(session: Any, name: str, arguments: dict) -> Any:
    """The only way this module calls a Nova tool."""
    check_tool(name)
    result = await session.call_tool(name, arguments)
    if getattr(result, "is_error", False):
        raise RuntimeError(f"Nova tool {name} returned an error")
    return result_payload(result)


def result_payload(result: Any) -> Any:
    """Structured content if present, else the first text block parsed as JSON (or raw text)."""
    structured = getattr(result, "structured_content", None)
    if structured is not None:
        return structured
    for block in getattr(result, "content", []) or []:
        text = getattr(block, "text", None)
        if text is None:
            continue
        try:
            return json.loads(text)
        except ValueError:
            return text
    return None


# ---------- argument building from the advertised input schema ----------

_QUERY_KEYS = ("query", "description", "prompt", "search", "text", "q")
_ID_KEYS = ("search_id", "searchId", "id", "search_uuid", "uuid")
_LIMIT_KEYS = ("limit", "page_size", "per_page", "max_results", "count")


def _props(schema: dict | None) -> dict:
    return (schema or {}).get("properties", {}) or {}


def _pick(props: dict, preferred: tuple[str, ...], fallback_type: str | None = None) -> str | None:
    for k in preferred:
        if k in props:
            return k
    if fallback_type:
        for k, v in props.items():
            if isinstance(v, dict) and v.get("type") == fallback_type:
                return k
    return None


def create_args(schema: dict | None, query: str, limit: int) -> dict:
    props = _props(schema)
    args: dict = {(_pick(props, _QUERY_KEYS, "string") or "query"): query}
    lim = _pick(props, _LIMIT_KEYS)
    if lim:
        args[lim] = limit
    return args


def results_args(schema: dict | None, search_id: Any, limit: int) -> dict:
    props = _props(schema)
    args: dict = {(_pick(props, _ID_KEYS) or "search_id"): search_id}
    lim = _pick(props, _LIMIT_KEYS)
    if lim:
        args[lim] = limit
    return args


def extract_search_id(payload: Any) -> Any:
    if isinstance(payload, dict):
        for k in _ID_KEYS:
            if payload.get(k) not in (None, ""):
                return payload[k]
        for v in payload.values():
            if isinstance(v, dict):
                found = extract_search_id(v)
                if found is not None:
                    return found
    if isinstance(payload, (str, int)) and payload != "":
        return payload
    return None


def extract_profiles(payload: Any) -> list[dict]:
    if isinstance(payload, list):
        return [p for p in payload if isinstance(p, dict)]
    if isinstance(payload, dict):
        for k in ("results", "profiles", "candidates", "people", "items", "data", "matches"):
            if k in payload:
                found = extract_profiles(payload[k])
                if found:
                    return found
    return []


# ---------- mapping ----------

def _first(p: dict, *keys: str) -> str:
    for k in keys:
        v = p.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip()
        if isinstance(v, dict):  # e.g. location: {city: ...}
            inner = _first(v, "city", "name", "display_name")
            if inner:
                return inner
    return ""


def _as_text(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, str):
        return v
    if isinstance(v, list):
        return "\n".join(t for t in (_as_text(x) for x in v) if t)
    if isinstance(v, dict):
        return ", ".join(f"{k}: {_as_text(x)}" for k, x in v.items() if _as_text(x))
    return str(v)


def to_person(p: dict, index: int) -> Person:
    nova_id = p.get("id") or p.get("profile_id") or p.get("uuid") or p.get("candidate_id")
    pid = f"N{nova_id}" if nova_id not in (None, "") else f"N{index:03d}"
    name = _first(p, "display_name", "name", "full_name", "first_name") or f"Nova profile {index + 1}"
    headline = _first(p, "headline", "title", "current_title", "role", "position")
    city = _first(p, "city", "location")
    cv_parts = [
        _as_text(p.get(k))
        for k in ("summary", "bio", "about", "description", "experience", "work_history", "career", "education")
    ]
    skills = p.get("skills")
    if skills:
        cv_parts.append("Skills: " + _as_text(skills))
    used = {"id", "profile_id", "uuid", "candidate_id", "display_name", "name", "full_name", "first_name",
            "headline", "title", "current_title", "role", "position", "city", "location",
            "summary", "bio", "about", "description", "experience", "work_history", "career", "education"}
    extra = {k: v for k, v in p.items() if k not in used}
    if nova_id not in (None, ""):
        extra["nova_id"] = nova_id
    return Person(
        id=pid,
        source="nova",
        display_name=name,
        headline=headline,
        city=city,
        cv_text="\n".join(t for t in cv_parts if t).strip(),
        extra=extra,
    )


# ---------- transport ----------

async def _search_async(query: str, limit: int, url: str, token: str) -> list[Person]:
    import httpx2
    from mcp import ClientSession
    from mcp.client.streamable_http import streamable_http_client

    async with httpx2.AsyncClient(headers={"Authorization": f"Bearer {token}"}, timeout=30) as http:
        async with streamable_http_client(url, http_client=http) as streams:
            async with ClientSession(streams[0], streams[1]) as session:
                await session.initialize()
                listed = await session.list_tools()
                schemas = {t.name: t.input_schema for t in listed.tools if t.name in ALLOWED_TOOLS}
                created = await call_tool(session, "search_create", create_args(schemas.get("search_create"), query, limit))
                profiles = extract_profiles(created)
                if not profiles:
                    search_id = extract_search_id(created)
                    if search_id is None:
                        raise RuntimeError("search_create returned no search id")
                    results = await call_tool(session, "search_results",
                                              results_args(schemas.get("search_results"), search_id, limit))
                    profiles = extract_profiles(results)
    return [to_person(p, i) for i, p in enumerate(profiles[:limit])]


def _run(coro_factory, timeout: float):
    async def bounded():
        return await asyncio.wait_for(coro_factory(), timeout)
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(bounded())
    # Called from inside an event loop: run in a worker thread with its own loop.
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, bounded()).result()


def search(query: str, limit: int = 5) -> list[Person]:
    """Live Nova search. Never raises: on any failure logs the error class and returns []."""
    url = os.getenv("NOVA_MCP_URL", "").strip()
    timeout = float(os.getenv("NOVA_TIMEOUT_S", DEFAULT_TIMEOUT_S))
    try:
        # OAuth token file from app.people.nova_login (refreshed here) wins over a raw env token.
        token = nova_auth.access_token() or os.getenv("NOVA_MCP_TOKEN", "").strip()
        if not url or not token:
            log.warning("nova: no NOVA_MCP_URL or no token (run python -m app.people.nova_login), returning []")
            return []
        people = _run(lambda: _search_async(query, limit, url, token), timeout)
        log.info("nova: %d profiles", len(people))
        return people
    except BaseException as e:  # noqa: BLE001 - the demo must not fall over
        if isinstance(e, (KeyboardInterrupt, SystemExit)):
            raise
        log.warning("nova: search failed (%s), returning []", _error_kind(e))
        return []


def _error_kind(e: BaseException) -> str:
    """Error class names only: messages may carry tokens or profile data."""
    inner = getattr(e, "exceptions", None)
    if inner:
        return type(e).__name__ + "[" + ", ".join(_error_kind(x) for x in inner) + "]"
    return type(e).__name__
