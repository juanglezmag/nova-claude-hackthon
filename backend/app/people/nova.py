"""Nova Recruiter MCP client (Part 1). Read-only people search for "people worth inviting".

Flow (docs/nova-mcp.md): build structured searchCriteria from the query in code ->
`search_create` (a private DRAFT search) -> `search_execute` (runs it, spends one execution of the
account's quota, returns the first page). Results are cached per query in the process so a repeated
query does not spend another execution.

Only ALLOWED_TOOLS may ever be called. Anything else raises `ForbiddenToolError` before a request
leaves the process. Campaigns, messages, shortlists and contact tools can reach real people, so
they are out by construction, not by convention.

Nova profiles never get an agent or a conversation: they are shown as people outside the room worth
inviting. Nova already anonymises them (`anon-...` ids, first name + initial). Never log profile data.

Env:
  NOVA_MCP_URL     streamable HTTP endpoint
  NOVA_TOKEN_FILE  OAuth token file written by `python -m app.people.nova_login`
                   (default ~/.config/nova-hackathon/token.json), refreshed automatically.
  NOVA_MCP_TOKEN   fallback raw OAuth access token. Never logged.
  NOVA_TIMEOUT_S   total budget for one search, default 30 seconds.
  NOVA_CACHE_S     how long a query's results are reused, default 6 hours.
"""
from __future__ import annotations

import asyncio
import concurrent.futures
import json
import logging
import os
import re
import threading
import time
from typing import Any

from app.contracts import DEFAULT_EVENT, Person
from app.people import nova_auth

log = logging.getLogger(__name__)

ALLOWED_TOOLS = frozenset({"search_create", "search_execute", "search_results"})
DEFAULT_TIMEOUT_S = 30.0
DEFAULT_CACHE_S = 6 * 3600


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


# ---------- query -> searchCriteria ----------

CITIES = ("Madrid", "Barcelona", "Valencia", "Sevilla", "Seville", "Bilbao", "Malaga", "Málaga", "Zaragoza",
          "Lisbon", "Lisboa", "London", "Paris", "Berlin", "Amsterdam")
_STOP = set("""
a an and are as at be been but by can for from has have i if in into is it its me my of on or our so
that the their them they this to us we what when who will with would want wants looking find meet
people person someone somebody anyone who whose help helps need needs get event events
el la los las un una y o de del en con para por que quien busco buscar quiero gente persona personas
""".split())


def criteria_for(query: str, default_city: str = DEFAULT_EVENT.city) -> dict:
    """Structured Nova criteria from free text: cities become locations, the rest nice-to-have keywords.

    Measured on staging (docs/nova-mcp.md): single words as MUST keywords return a handful of poor
    matches (4 results, 2-14% match); the same words as NICE_TO_HAVE, with adjacent pairs as phrases
    first, return the full pool ranked by bestMatch (500 results, top 65-93% match). No city in the
    query: the event's city.
    """
    text = query or ""
    cities = [c for c in CITIES if re.search(rf"\b{re.escape(c)}\b", text, re.IGNORECASE)]
    for c in cities:
        text = re.sub(rf"\b{re.escape(c)}\b", " ", text, flags=re.IGNORECASE)
    words: list[str] = []
    for w in re.findall(r"[A-Za-zÀ-ÿ0-9+#]+", text.lower()):
        if len(w) >= 3 and w not in _STOP and w not in words:
            words.append(w)
    words = words[:8]
    terms = [f"{a} {b}" for a, b in zip(words, words[1:])] + words
    general: dict = {"locations": [{"value": c} for c in (cities or [default_city])]}
    if terms:
        general["keywords"] = {"niceToHave": {"groups": [{"operator": "OR", "values": [{"value": t} for t in terms]}]}}
    return {"general": general, "roles": {}, "companies": {}, "languages": {}, "educations": {}}


# ---------- mapping (fields from search_execute / search_results rows) ----------

def _why(row: dict) -> str:
    exp = row.get("latestExperience") or {}
    parts = []
    if exp.get("title") and exp.get("company"):
        parts.append(f"{exp['title']} at {exp['company']}")
    elif row.get("title"):
        parts.append(str(row["title"]))
    if row.get("totalYearsOfExperience"):
        parts.append(f"{row['totalYearsOfExperience']} years of experience")
    if row.get("matchPercentage") is not None:
        parts.append(f"{row['matchPercentage']}% match on Nova")
    return ", ".join(parts)


def to_person(row: dict) -> Person:
    profile_id = str(row.get("profileId") or "")
    short = profile_id.removeprefix("anon-")[:12] or "unknown"
    exp = row.get("latestExperience") or {}
    edu = row.get("latestEducation") or {}
    cv = [row.get("headline") or ""]
    if exp.get("title"):
        cv.append(f"Current: {exp['title']}" + (f" at {exp['company']}" if exp.get("company") else ""))
    if row.get("totalYearsOfExperience"):
        cv.append(f"{row['totalYearsOfExperience']} years of experience")
    if edu.get("school"):
        cv.append("Education: " + ", ".join(str(x) for x in (edu.get("degree"), edu.get("fieldOfStudy"), edu["school"]) if x))
    return Person(
        id=f"N{short}",
        source="nova",
        display_name=row.get("fullName") or "Nova profile",
        headline=row.get("headline") or row.get("title") or "",
        city=row.get("location") or "",
        cv_text="\n".join(x for x in cv if x),
        extra={
            "why": _why(row),
            "nova_id": profile_id,
            "nova_url": row.get("novaUrl", ""),
            "title": row.get("title", ""),
            "company": exp.get("company", ""),
            "years_experience": row.get("totalYearsOfExperience"),
            "match_percentage": row.get("matchPercentage"),
            "is_nova_member": bool(row.get("isNova")),
            "open_to_work": bool(row.get("isOpenToWork")),
        },
    )


def _clean(v: Any) -> Any:
    """Nova strings come with stray spaces (e.g. "Product Manager "): strip them, recursively."""
    if isinstance(v, str):
        return " ".join(v.split())
    if isinstance(v, dict):
        return {k: _clean(x) for k, x in v.items()}
    return v


def rows_from(payload: Any) -> list[dict]:
    """Profile rows, cleaned, blacklisted candidates dropped (they must never be invited)."""
    rows = payload.get("data", []) if isinstance(payload, dict) else []
    return [_clean(r) for r in rows if isinstance(r, dict) and not r.get("blacklist")]


# ---------- transport ----------

async def _search_async(query: str, limit: int, url: str, token: str) -> list[Person]:
    import httpx2
    from mcp import ClientSession
    from mcp.client.streamable_http import streamable_http_client

    async with httpx2.AsyncClient(headers={"Authorization": f"Bearer {token}"}, timeout=30) as http:
        async with streamable_http_client(url, http_client=http) as streams:
            async with ClientSession(streams[0], streams[1]) as session:
                await session.initialize()
                created = await call_tool(session, "search_create", {
                    "title": "hackathon: people worth inviting",  # never the attendee's own words
                    "description": "Read-only search from the Claude x Nova hackathon backend (people worth inviting).",
                    "searchCriteria": criteria_for(query),
                })
                search_id = created.get("id") if isinstance(created, dict) else None
                if search_id is None:
                    raise RuntimeError("search_create returned no id")
                executed = await call_tool(session, "search_execute", {"searchId": search_id, "limit": min(limit * 2, 50)})
    return [to_person(r) for r in rows_from(executed)[:limit]]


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


_cache: dict[tuple[str, int], tuple[float, list[Person]]] = {}
_cache_lock = threading.Lock()


def _cache_key(query: str, limit: int) -> tuple[str, int]:
    return (" ".join(query.lower().split()), limit)


def search(query: str, limit: int = 5) -> list[Person]:
    """Live Nova search. Never raises: on any failure logs the error class and returns []."""
    key = _cache_key(query, limit)
    ttl = float(os.getenv("NOVA_CACHE_S", DEFAULT_CACHE_S))
    with _cache_lock:
        hit = _cache.get(key)
    if hit and time.time() - hit[0] < ttl:
        return list(hit[1])
    url = os.getenv("NOVA_MCP_URL", "").strip()
    timeout = float(os.getenv("NOVA_TIMEOUT_S", DEFAULT_TIMEOUT_S))
    try:
        # OAuth token file from app.people.nova_login (refreshed here) wins over a raw env token.
        token = nova_auth.access_token() or os.getenv("NOVA_MCP_TOKEN", "").strip()
        if not url or not token:
            log.warning("nova: no NOVA_MCP_URL or no token (run python -m app.people.nova_login), returning []")
            return []
        people = _run(lambda: _search_async(query, limit, url, token), timeout)
    except BaseException as e:  # noqa: BLE001 - the demo must not fall over
        if isinstance(e, (KeyboardInterrupt, SystemExit)):
            raise
        log.warning("nova: search failed (%s), returning []", _error_kind(e))
        return []
    log.info("nova: %d profiles", len(people))
    if people:
        with _cache_lock:
            _cache[key] = (time.time(), people)
    return people


def _error_kind(e: BaseException) -> str:
    """Error class names only: messages may carry tokens or profile data."""
    inner = getattr(e, "exceptions", None)
    if inner:
        return type(e).__name__ + "[" + ", ".join(_error_kind(x) for x in inner) + "]"
    return type(e).__name__
