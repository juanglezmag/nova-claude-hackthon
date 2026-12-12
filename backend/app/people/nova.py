"""Nova Recruiter MCP client (Part 1). Read-only people search for "people worth inviting".

Flow (docs/nova-mcp.md): build structured searchCriteria from the query in code ->
`search_create` (a private DRAFT search) -> `search_execute` (runs it, spends one execution of the
account's quota, returns the first page). A search already executed for the same criteria is read
with `search_results` instead. Nova can be slow, so this runs in a background thread: `search`
waits at most NOVA_WAIT_S and the results are cached for the next call (see Transport below).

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
  NOVA_WAIT_S      how long `search` waits for results before returning [], default 8 seconds.
  NOVA_TIMEOUT_S   background budget for one search, default 150 seconds.
  NOVA_CACHE_S     how long a query's results are reused in the process, default 6 hours.
  NOVA_SEARCHES_FILE  criteria -> searchId map (ids only), default ~/.config/nova-hackathon/searches.json.
"""
from __future__ import annotations

import asyncio
import concurrent.futures
import hashlib
import json
import logging
import os
import re
import threading
import time
from typing import Any

from app.contracts import DEFAULT_EVENT, Person
from app.people import nova_auth
from app.people.scrub import scrub_contact

log = logging.getLogger(__name__)

ALLOWED_TOOLS = frozenset({"search_create", "search_execute", "search_results"})
DEFAULT_TIMEOUT_S = 150.0   # background budget for one search (Nova execute can pass 56 s)
DEFAULT_WAIT_S = 8.0        # what the caller (the brief) waits at most
DEFAULT_CACHE_S = 6 * 3600


class ForbiddenToolError(RuntimeError):
    """A tool outside ALLOWED_TOOLS was requested. Raised before any network call."""


def check_tool(name: str) -> None:
    if name not in ALLOWED_TOOLS:
        raise ForbiddenToolError(f"Nova MCP tool {name!r} is not allowed; only {sorted(ALLOWED_TOOLS)}")


async def call_tool(session: Any, name: str, arguments: dict) -> Any:
    """The only way this module calls a Nova tool."""
    check_tool(name)
    try:
        result = await session.call_tool(name, arguments)
    except Exception as e:
        e.nova_tool = name  # read by _error_kind: which step failed
        raise
    if getattr(result, "is_error", False):
        raise NovaToolError(name, _result_text(result))
    return result_payload(result)


class NovaToolError(RuntimeError):
    """A Nova tool answered with isError=True. Carries the tool name and the server's text."""

    def __init__(self, tool: str, message: str):
        super().__init__(message)
        self.nova_tool = tool
        self.message = message


def _result_text(result: Any) -> str:
    for block in getattr(result, "content", []) or []:
        text = getattr(block, "text", None)
        if text:
            return str(text)
    return ""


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
    # No Nova score in public text: these people never had a conversation (build plan section 0).
    return scrub_contact(", ".join(parts))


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
        # The name arrives masked ("E*** O."): scrubbed, never unmasked.
        display_name=scrub_contact(row.get("fullName")) or "Nova profile",
        headline=scrub_contact(row.get("headline") or row.get("title") or ""),
        city=scrub_contact(row.get("location")),
        cv_text=scrub_contact("\n".join(x for x in cv if x)),
        extra={
            "why": _why(row),
            "nova_id": profile_id,
            "nova_url": row.get("novaUrl", ""),
            "title": row.get("title", ""),
            "company": exp.get("company", ""),
            "years_experience": row.get("totalYearsOfExperience"),
            # Internal only: Nova's match score is never shown (not in why, headline or cv_text).
            "nova_match": row.get("matchPercentage"),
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
#
# Measured on staging (docs/nova-mcp.md): initialize 0.2-28 s, search_create ~5 s, search_execute
# 3 s to over 56 s (Nova's own backend gives up at 30 s), search_results on an executed search ~8 s.
# So the request path never waits on Nova for long: the work runs in a background thread, the
# caller waits at most NOVA_WAIT_S, and whatever arrives later is cached for the next call. A search
# already executed for the same criteria is only read (search_results), never executed again.

def criteria_key(criteria: dict) -> str:
    return hashlib.sha256(json.dumps(criteria, sort_keys=True).encode()).hexdigest()[:16]


def searches_file():
    """criteria_key -> {search_id, executed_at}. Ids and timestamps only, no profile data."""
    from pathlib import Path
    return Path(os.getenv("NOVA_SEARCHES_FILE") or nova_auth.CONFIG_DIR / "searches.json")


_state_lock = threading.Lock()


def _load_state() -> dict:
    path = searches_file()
    try:
        return json.loads(path.read_text()) if path.exists() else {}
    except ValueError:
        return {}


def _save_entry(ck: str, entry: dict) -> None:
    with _state_lock:
        state = _load_state()
        state[ck] = entry
        nova_auth.save(state, searches_file())


POLL_INTERVAL_S = 5.0     # between search_results reads after a failed search_execute
POLL_TRIES = 6
READ_TRIES = 2            # reads of a search already executed (search_results can hit the same 30 s timeout)
RETRY_EXECUTE_AFTER_S = 15 * 60  # a failed execute keeps running on Nova: don't pay for another before this


async def _read(session: Any, search_id: Any, want: int) -> list[dict]:
    return rows_from(await call_tool(session, "search_results", {"searchId": search_id, "limit": want}))


async def _poll(session: Any, search_id: Any, want: int, tries: int = POLL_TRIES) -> list[dict]:
    """search_results until rows arrive or POLL_TRIES run out. Nova keeps executing a search after
    search_execute gives up (measured: execute errors at ~90 s, the same id has results right after).
    While it runs, search_results can hit the same 30 s timeout: that read counts as "not yet"."""
    last_error: Exception | None = None
    for i in range(tries):
        try:
            rows = await _read(session, search_id, want)
            last_error = None
        except Exception as e:
            log.info("nova: %s; polling again", _error_kind(e))
            rows, last_error = [], e
        if rows:
            return rows
        if i < tries - 1:
            await asyncio.sleep(POLL_INTERVAL_S)
    if last_error is not None:
        raise last_error
    return []


async def _steps(session: Any, criteria: dict, limit: int) -> list[dict]:
    """Read the search for these criteria if it has results, else create (once) and execute it.

    search_execute often fails while the search itself completes on Nova (#155: Nova's own 30 s
    backend timeout, or the MCP transport dropping a 60-90 s call). So a failed execute is followed by
    reading the same search, and a search whose execute failed is read before it is ever re-executed.
    """
    ck = criteria_key(criteria)
    entry = _load_state().get(ck) or {}
    want = min(limit * 2, 50)
    if entry.get("search_id"):
        tried = entry.get("execute_started_at")
        running = not entry.get("executed_at") and tried and time.time() - tried < RETRY_EXECUTE_AFTER_S
        # A read that keeps failing raises here: a flaky search_results never buys a new execution.
        rows = await _poll(session, entry["search_id"], want, POLL_TRIES if running else READ_TRIES)
        if rows:
            if not entry.get("executed_at"):
                _save_entry(ck, {**entry, "executed_at": time.time()})
            return rows
        if running:
            return []  # the earlier execute may still be running on Nova: read it next time
    if not entry.get("search_id"):
        created = await call_tool(session, "search_create", {
            "title": "hackathon: people worth inviting",  # never the attendee's own words
            "description": "Read-only search from the Claude x Nova hackathon backend (people worth inviting).",
            "searchCriteria": criteria,
        })
        search_id = created.get("id") if isinstance(created, dict) else None
        if search_id is None:
            raise RuntimeError("search_create returned no id")
        entry = {"search_id": search_id, "executed_at": None}
        _save_entry(ck, entry)  # a retry reuses this search instead of creating another
    entry = {**entry, "execute_started_at": time.time()}
    _save_entry(ck, entry)
    try:
        rows = rows_from(await call_tool(session, "search_execute", {"searchId": entry["search_id"], "limit": want}))
    except Exception as e:
        log.warning("nova: %s; reading the same search instead", _error_kind(e))
        rows = await _poll(session, entry["search_id"], want)
        if not rows:
            raise
    _save_entry(ck, {**entry, "executed_at": time.time()})
    return rows


async def _search_async(criteria: dict, limit: int, url: str, token: str) -> list[Person]:
    import httpx2
    from mcp import ClientSession
    from mcp.client.streamable_http import streamable_http_client

    async with httpx2.AsyncClient(headers={"Authorization": f"Bearer {token}"}, timeout=90) as http:
        async with streamable_http_client(url, http_client=http) as streams:
            async with ClientSession(streams[0], streams[1]) as session:
                await session.initialize()
                rows = await _steps(session, criteria, limit)
    return [to_person(r) for r in rows[:limit]]


_cache: dict[tuple[str, int], tuple[float, list[Person]]] = {}
_cache_lock = threading.Lock()
_inflight: dict[tuple[str, int], concurrent.futures.Future] = {}


def _cache_key(query: str, limit: int) -> tuple[str, int]:
    return (" ".join(query.lower().split()), limit)


def _fetch(query: str, limit: int, url: str, token: str) -> list[Person]:
    """Runs in a background thread with its own event loop. Caches what it finds."""
    budget = float(os.getenv("NOVA_TIMEOUT_S", DEFAULT_TIMEOUT_S))
    t0 = time.time()
    people = asyncio.run(asyncio.wait_for(_search_async(criteria_for(query), limit, url, token), budget))
    log.info("nova: %d profiles in %.1fs", len(people), time.time() - t0)
    if people:
        with _cache_lock:
            _cache[_cache_key(query, limit)] = (time.time(), people)
    return people


def _start(key: tuple[str, int], query: str, limit: int, url: str, token: str) -> concurrent.futures.Future:
    with _cache_lock:
        fut = _inflight.get(key)
        if fut is not None and not fut.done():
            return fut  # same query already running: share it, never spend a second execution
        fut = concurrent.futures.Future()
        _inflight[key] = fut

    def work():
        try:
            fut.set_result(_fetch(query, limit, url, token))
        except BaseException as e:  # noqa: BLE001 - reported to whoever waits, logged here
            log.warning("nova: background search failed (%s)", _error_kind(e))
            fut.set_exception(e)
        finally:
            with _cache_lock:
                if _inflight.get(key) is fut:
                    del _inflight[key]

    threading.Thread(target=work, name="nova-search", daemon=True).start()
    return fut


def search(query: str, limit: int = 5) -> list[Person]:
    """Nova people for a query. Never raises and never waits more than NOVA_WAIT_S.

    Cached results come back at once. Otherwise the search runs in the background; if it is not
    done within NOVA_WAIT_S this returns [] and the next call for the same query gets the results.
    """
    key = _cache_key(query, limit)
    ttl = float(os.getenv("NOVA_CACHE_S", DEFAULT_CACHE_S))
    with _cache_lock:
        hit = _cache.get(key)
    if hit and time.time() - hit[0] < ttl:
        return list(hit[1])
    url = os.getenv("NOVA_MCP_URL", "").strip()
    try:
        # OAuth token file from app.people.nova_login (refreshed here) wins over a raw env token.
        token = nova_auth.access_token() or os.getenv("NOVA_MCP_TOKEN", "").strip()
        if not url or not token:
            log.warning("nova: no NOVA_MCP_URL or no token (run python -m app.people.nova_login), returning []")
            return []
        fut = _start(key, query, limit, url, token)
        return list(fut.result(timeout=float(os.getenv("NOVA_WAIT_S", DEFAULT_WAIT_S))))
    except concurrent.futures.TimeoutError:
        log.info("nova: still searching in the background, returning [] for now")
        return []
    except BaseException as e:  # noqa: BLE001 - the demo must not fall over
        if isinstance(e, (KeyboardInterrupt, SystemExit)):
            raise
        log.warning("nova: search failed (%s), returning []", _error_kind(e))
        return []


def prefetch(query: str, limit: int = 5) -> None:
    """Start a background search now (e.g. when a profile is created) so the brief finds it cached."""
    try:
        url = os.getenv("NOVA_MCP_URL", "").strip()
        token = nova_auth.access_token() or os.getenv("NOVA_MCP_TOKEN", "").strip()
        if url and token:
            _start(_cache_key(query, limit), query, limit, url, token)
    except Exception as e:  # noqa: BLE001
        log.warning("nova: prefetch failed (%s)", _error_kind(e))


_MSG_MAX = 200
_BEARER = re.compile(r"(?i)bearer\s+\S+|\beyJ[\w-]+\.[\w-]+\.[\w-]*")


def _server_text(msg: Any) -> str:
    """The server's error text, one line, contact data and tokens removed, at most _MSG_MAX chars."""
    text = _BEARER.sub("[token]", " ".join(str(msg or "").split()))
    return scrub_contact(text)[:_MSG_MAX]


def _leaf_detail(e: BaseException) -> str:
    """Class name, plus tool / code / server message for MCP and Nova tool errors."""
    parts = [type(e).__name__]
    tool = getattr(e, "nova_tool", None)
    if tool:
        parts.append(f"tool={tool}")
    error = getattr(e, "error", None)  # mcp.shared.exceptions.MCPError -> ErrorData(code, message)
    if error is not None and hasattr(error, "code"):
        parts.append(f"code={error.code}")
        parts.append(f"message={_server_text(error.message)!r}")
    elif isinstance(e, NovaToolError):
        parts.append(f"message={_server_text(e.message)!r}")
    return " ".join(parts)


def _error_kind(e: BaseException) -> str:
    """Unwraps (nested) ExceptionGroups. Class names, plus tool, code and the server's message for
    MCPError / NovaToolError (scrubbed, cut to 200 chars). Never arguments, rows or tokens."""
    inner = getattr(e, "exceptions", None)
    if inner:
        return type(e).__name__ + "[" + ", ".join(_error_kind(x) for x in inner) + "]"
    return _leaf_detail(e)


if __name__ == "__main__":
    # Warm a query from the command line: python -m app.people.nova "senior product people in Madrid fintech"
    # Waits for the background search and prints a masked summary (initials only).
    import sys
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    q = " ".join(sys.argv[1:]) or "senior product people in Madrid fintech"
    os.environ.setdefault("NOVA_WAIT_S", "180")
    t = time.time()
    found = search(q, 5)
    print(f"{len(found)} profiles in {time.time() - t:.1f}s")
    for p in found:
        print(p.id, "|", p.source, "|", " ".join(w[0] + "***" for w in p.display_name.split()), "|",
              p.extra.get("title", "")[:40], "|", p.city, "|", f"{p.extra.get('nova_match')}% match")
