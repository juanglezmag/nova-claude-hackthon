"""Part 4. HTTP API. Run: uvicorn app.main:app --reload"""
from __future__ import annotations

import asyncio
import contextlib
from datetime import datetime, timezone
import logging
import os
import re
import threading
import time
import secrets
import uuid
from urllib.parse import urlencode
from typing import Annotated

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Query, Request, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse, StreamingResponse
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel, Field, StringConstraints

from app import agents, interview, people
from app.contracts import DEFAULT_EVENT
from app.interview.card import InterviewCard
from app.people import agent_page, agent_updates
from app.platform import admin, auth, cache, erase, events, intros, linkedin, mcp_server, meeting_clock, parts, pipeline, recruiters, roles, tombstone, waitlist
from app.platform import live as livefeed
from app.platform import runs as runlog
from app.platform.runs import ProfileGone, RunBusy, runs
from app.platform.store import store

logger = logging.getLogger(__name__)
# Part 3's vault and interviews snapshot (PART3_STATE) lives next to the SQLite file unless set: one volume keeps both.
def part3_state_path(env) -> str | None:
    """Where Part 3's snapshot goes when PART3_STATE is unset: part3.json next to a file DB_PATH; None in memory."""
    db = (env.get("DB_PATH") or "").strip()
    if (env.get("PART3_STATE") or "").strip() or db in ("", ":memory:"):
        return None
    return os.path.join(os.path.dirname(os.path.abspath(db)), "part3.json")


if (_p3 := part3_state_path(os.environ)):
    os.environ["PART3_STATE"] = _p3

mcp_server.hide_connector_paths()      # the connector URL holds a secret: no access-log line for it
agent_page.hide_agent_page_paths()     # same for the agent page /a/<token> (J3)


@contextlib.asynccontextmanager
async def lifespan(_app):
    agent_page.warn_if_no_front_url()               # the receipt's progress link needs FRONT_URL (J3)
    await asyncio.to_thread(livefeed.live.seed)     # the room totals, read from the store at start (a failure is logged and retried)
    clock = meeting_clock.start()             # reminders, contacts and waitlist offers every minute; MEETING_CLOCK=0 turns it off
    try:
        async with mcp_server.running():      # builds the MCP app fresh per startup; a failure there never stops the API
            yield
    finally:
        if clock is not None:
            clock[1].set()


app = FastAPI(title="Agent networking API", lifespan=lifespan)
app.mount("/mcp/a/{token}", mcp_server.delegate)                          # bring-your-own-agent (E1)
app.add_middleware(mcp_server.SlashRewrite)                  # /mcp/a/<token> without the slash, no 307
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("ALLOWED_ORIGINS", "*").split(","), allow_methods=["*"], allow_headers=["*"],
                   expose_headers=["X-Run-Id"])
parts.apply_mocks()      # MOCK_PARTS, before anything calls a part
runlog.recover()         # close runs that were in flight when the process died
runlog.prune_events()    # drop saved conversation text older than RUN_EVENTS_TTL_H
cache.prune_pairs()      # and saved pairs older than PAIR_CACHE_TTL_H
events.ensure()          # the default event and the EVENTS ones (backend/docs/events-admin-plan.md)


def _seed_in_background() -> None:
    try:
        pipeline.seed()
    except Exception:
        logger.exception("background seed failed")


BACKGROUND_SEED = os.getenv("SEED_MODE", "sync").strip().lower() == "background"
if BACKGROUND_SEED:                 # the port opens at once; /ready says when the seed is done
    pipeline.seed_state["status"] = "running"
    threading.Thread(target=_seed_in_background, daemon=True, name="seed").start()
else:
    pipeline.seed()


@app.get("/health")
def health():
    return {"ok": True, "event": DEFAULT_EVENT.id, "people": len(store.people), "mock_parts": parts.active(),
            "mcp": mcp_server.running_now()}


@app.get("/ready")
def ready():
    st = pipeline.seed_state
    body = {"status": st["status"], "db": "memory" if store.db.path == ":memory:" else "file",
            "people": len(store.people), "cards": len(store.cards), "cards_built": st["cards_built"],
            "cards_reused": st["cards_reused"], "errors": len(st["errors"])}
    return JSONResponse(body, status_code=200 if st["status"] == "done" else 503)


@app.get("/event")
def event():
    return DEFAULT_EVENT


def _attendee_rows(people_: list, slug: str = DEFAULT_EVENT.id) -> list[dict]:
    rec = events.get(slug)
    order = {pid: i for i, pid in enumerate(events.stand_ids(rec))}    # the organiser's stand order (hiring agent first)
    stands = set(order)
    # #267: names and headlines an attendee's own assistant wrote are public here and on the room screen: shown without
    # markup, links or anything that reads as an order (stored as sent; the agent page and MCP keep it as data).
    return [{"id": p.id, "name": mcp_server.public_line(p.display_name, mcp_server.MAX_NAME) or "Attendee",
             "headline": mcp_server.public_line(p.headline, mcp_server.MAX_TEXT), "city": p.city, "source": p.source,
             "is_stand": p.id in stands, "kind": roles.kind(p.headline, p.extra),
             **({"company": c} if p.id in stands and (c := _company(p, rec)) else {}),
             **({"in_nova": True} if p.id in stands and _in_nova(p, rec) else {}),
             **({"photo": i.photo} if p.id in stands and (i := rec.stand_info.get(p.id)) and i.photo else {}),
             **({"headline": i.title} if p.id in stands and (i := rec.stand_info.get(p.id)) and i.title else {}),
             **({"stand_order": order[p.id]} if p.id in stands else {}),
             **({"looks_for": w} if p.id in stands and (w := _looks_for(p.id)) else {})}
            for p in people_]


def _looks_for(pid: str) -> list[str]:
    """F1 (#283): what a stand's agent is looking for, its card's first three `wants` (public fields, also on
    GET /profiles/{pid}/card), cleaned like any public line. Listed for stand rows only; never private_goal,
    dealbreakers or ask."""
    card = store.cards.get(pid)
    out = [mcp_server.public_line(w, mcp_server.MAX_TEXT) for w in (card.wants if card else [])[:3]]
    return [w for w in out if w]


def _company(p, rec=None) -> str:
    """The company a stand works for: the same rule the server groups by (company_route.company_name)."""
    from app.platform import company_route
    return company_route.company_name(rec, p.id, p)


def _in_nova(p, rec=None) -> bool:
    """In Nova's network: the organiser marked this stand person, or the dataset says so (Person.extra.in_nova)."""
    info = rec.stand_info.get(p.id) if rec else None
    return bool((info and info.in_nova) or (p.extra or {}).get("in_nova") is True)


@app.get("/event/attendees")
def attendees():
    """The default event's attendees. Real Nova people are never at an event."""
    return _attendee_rows(events.members(DEFAULT_EVENT.id))


@app.get("/events/{slug}")
def event_by_slug(slug: str):
    return events.public(events.get(slug))


@app.get("/events/{slug}/attendees")
def event_attendees(slug: str):
    return _attendee_rows(events.members(slug), slug)


@app.get("/event/live")
def event_live():
    """Room screen feed: a snapshot, then anonymous aggregate events. Open, no token, no ids, names or texts (#98)."""
    try:
        gen = livefeed.live.stream()
        first = next(gen)                       # subscribes now, so a full house answers 503 instead of a dead stream
    except livefeed.Busy:
        raise HTTPException(503, "too many screens connected")

    def body():
        try:
            yield first
            yield from gen
        finally:
            gen.close()
    return StreamingResponse(body(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


MAX_UPLOAD = 10 * 1024 * 1024
LIMITS = {"name": 100, "interests": 1000, "offers": 1000, "cv_text": 20000}


def _public_card(card) -> dict:
    return card.model_dump(include={"person_id", "summary", "wants", "offers", "style"})


def _read_upload(f: UploadFile) -> bytes:
    data = f.file.read(MAX_UPLOAD + 1)
    if len(data) > MAX_UPLOAD:
        raise HTTPException(413, "file too large (10 MB max)")
    return data




@app.post("/profiles")
def create_profile(response: Response, name: str = Form(...), interests: str = Form(""), offers: str = Form(""),
                   cv_text: str = Form(""), cv: UploadFile | None = File(None), email: str = Form("")):
    """Join the default event."""
    return _create_profile(response, DEFAULT_EVENT.id, name, interests, offers, cv_text, cv, email)


@app.post("/events/{slug}/profiles")
def create_event_profile(slug: str, response: Response, name: str = Form(...), interests: str = Form(""),
                         offers: str = Form(""), cv_text: str = Form(""), cv: UploadFile | None = File(None),
                         email: str = Form(""), li: str = Form("", max_length=64), li_secret: str = Form("", max_length=128)):
    """Join one event. Same fields and answer as POST /profiles; 403 join_closed when the organiser closed sign-ups.
    `li`: a Join with LinkedIn ticket; its photo goes on the person. Never its email (#261): typed by the person."""
    return _create_profile(response, slug, name, interests, offers, cv_text, cv, email, li, li_secret)


def _create_profile(response: Response, slug: str, name: str, interests: str, offers: str, cv_text: str,
                    cv: UploadFile | None, email: str = "", li: str = "", li_secret: str = "") -> dict:
    rec = events.get(slug)
    from_li = linkedin.peek(li, li_secret) if li else None     # only the browser that signed in (#261); taken on save
    if li and from_li is None:
        raise HTTPException(422, detail={"code": "linkedin_expired", "message": "Your LinkedIn sign-in expired. Try again."})
    if not rec.join_open:
        raise HTTPException(403, detail={"code": "join_closed", "message": "This event is not taking sign-ups."})
    if not name.strip():
        raise HTTPException(422, "name is required")
    try:
        email = people.clean_email(email)            # D9: private, only for the brief; never returned or logged
    except ValueError:
        raise HTTPException(422, "email is not valid")
    for k, v in (("name", name), ("interests", interests), ("offers", offers), ("cv_text", cv_text)):
        if len(v) > LIMITS[k]:
            raise HTTPException(422, f"{k} too long (max {LIMITS[k]} characters)")
    if cv:
        data = _read_upload(cv)
        try:
            text = people.parse_cv(data)[:LIMITS["cv_text"]]
        except Exception:
            logger.exception("parse_cv failed")
            raise HTTPException(422, "could not read the CV")
    else:
        text = cv_text
    pid = "L" + uuid.uuid4().hex[:8]
    split = lambda s: [x.strip() for x in s.split(",") if x.strip()]
    p = people.person_from_upload(pid, name.strip(), text, split(interests), split(offers))
    p = p.model_copy(update={"email": email}) if email else p
    if from_li:
        p = p.model_copy(update={"extra": {**(p.extra or {}), "via_linkedin": True,
                                           **({"photo": from_li["photo"]} if from_li["photo"] else {})}})
    try:
        card_ = agents.build_card(p)
    except Exception:
        logger.exception("build_card failed for %s", pid)
        raise HTTPException(502, "could not build the profile, try again")
    if li and linkedin.take(li, li_secret) is None:          # used up meanwhile (another tab): nothing saved
        raise HTTPException(422, detail={"code": "linkedin_expired", "message": "Your LinkedIn sign-in expired. Try again."})
    token = auth.new_token(pid)        # owner first: a live profile is never briefly "unowned" (its agent would auto-accept)
    if slug != DEFAULT_EVENT.id:
        store.event_of[pid] = slug     # before the person: never briefly listed in the default event
    store.people[pid] = p
    store.cards[pid] = card_
    pipeline.warm_nova(card_)
    if slug == DEFAULT_EVENT.id:       # the room screen shows the default event only
        livefeed.live.joined()
    response.headers["Cache-Control"] = "no-store"
    return {"profile_id": pid, "edit_token": token, "card": card_}


@app.get("/auth/linkedin/status")
def linkedin_status():
    """Whether Join with LinkedIn is on (the web shows the button only then)."""
    return {"enabled": linkedin.enabled()}


def _linkedin_redirect(request: Request) -> str:
    return f"{_public_base(request)}/auth/linkedin/callback"


@app.get("/auth/linkedin/start")
def linkedin_start(request: Request, event: str = Query(DEFAULT_EVENT.id, max_length=40), h: str = Query("", max_length=64)):
    """Join with LinkedIn: off (404) until the app keys are set. Sends the attendee to LinkedIn's consent page."""
    if not linkedin.enabled():
        raise HTTPException(404, "Join with LinkedIn is not set up")
    if not linkedin.HASH_RE.match(h):
        raise HTTPException(422, "h must be the sha256 of the browser's secret")
    rec = events.get(event)
    if not rec.join_open:
        raise HTTPException(403, detail={"code": "join_closed", "message": "This event is not taking sign-ups."})
    nonce = secrets.token_urlsafe(24)       # ties the callback to the browser that started the sign-in
    try:
        r = RedirectResponse(linkedin.start_url(rec.event.id, _linkedin_redirect(request), nonce, h), status_code=302)
    except linkedin.LinkedInError:
        raise HTTPException(503, "Too many sign-ins in progress, try again in a minute")
    r.set_cookie(linkedin.COOKIE, nonce, max_age=linkedin.TTL_S, path="/auth/linkedin", httponly=True,
                 secure=request.url.scheme == "https" or request.headers.get("x-forwarded-proto", "").startswith("https"),
                 samesite="lax")
    return r


@app.get("/auth/linkedin/callback")
def linkedin_callback(request: Request, code: str = Query("", max_length=2000), state: str = Query("", max_length=200),
                      error: str = Query("", max_length=200)):
    """LinkedIn sends the attendee back here. Never shows the code or the token; back to the web either way."""
    got = linkedin.take_state(state, request.cookies.get(linkedin.COOKIE, "")) if state else None
    slug, owner = got if got else (None, "")
    back = f"{linkedin.web_url()}/join?" + urlencode({"event": slug or DEFAULT_EVENT.id})
    if slug is None or error or not code or not linkedin.enabled():
        return RedirectResponse(back + "&li_error=1#about", status_code=302)
    try:
        ticket = linkedin.new_ticket(linkedin.exchange(code, _linkedin_redirect(request)), owner)
    except linkedin.LinkedInError as e:
        logger.warning("linkedin sign-in failed: %s", e)
        return RedirectResponse(back + "&li_error=1#about", status_code=302)
    return RedirectResponse(back + "&" + urlencode({"li": ticket}) + "#about", status_code=302)   # opens the form box


@app.get("/auth/linkedin/ticket/{ticket}")
def linkedin_ticket(ticket: str, response: Response, x_li_secret: str = Header("", max_length=128)):
    """The form prefill for a LinkedIn sign-in: name and photo. Only for the browser holding the secret `s` whose
    hash started the sign-in (#261), sent in the X-Li-Secret header so it never lands in access logs; 404 otherwise,
    or when expired (10 minutes)."""
    info = linkedin.peek(ticket[:64], x_li_secret)
    if info is None:
        raise HTTPException(404, "expired")
    response.headers["Cache-Control"] = "no-store"
    return info


def _connector_url(request: Request, token: str) -> str:
    """Public URL of the MCP connector."""
    return f"{_public_base(request)}{mcp_server.PREFIX}{token}"


def _agent_page_url(request: Request, token: str) -> str:
    """J3. Public URL of the agent page for assistants without MCP (Instinct): same connector token."""
    return f"{_public_base(request)}{agent_page.PREFIX}{token}"


def _public_base(request: Request) -> str:
    """PUBLIC_API_URL when set, else this request's base (https behind Railway's proxy)."""
    base = os.getenv("PUBLIC_API_URL", "").strip().rstrip("/")
    if base and not base.startswith(("http://", "https://")):
        logger.warning("PUBLIC_API_URL must start with http:// or https://; ignoring it")
        base = ""
    if not base:
        base = str(request.base_url).rstrip("/")
        proto = request.headers.get("x-forwarded-proto", "").split(",")[0].strip().lower()
        if proto in ("http", "https") and base.startswith(("http://", "https://")):
            base = proto + "://" + base.split("://", 1)[1]
    return base


class AgentProfileBody(BaseModel):
    consent: bool = False
    name: str = Field(default="", max_length=200)      # J3: optional, kept until the assistant sends the profile
    email: str = Field(default="", max_length=320)     # J3: optional, for the brief email; never returned or logged


MAX_CARDLESS_AGENT_PROFILES = 200       # shells whose assistant never sent a profile: no card, nothing on screen, still a row


@app.post("/profiles/agent")
def create_agent_profile(body: AgentProfileBody, request: Request, response: Response):
    """Bring-your-own-agent: a profile shell (no card yet, the user's assistant sends it) plus its connector URL."""
    if body.consent is not True:
        raise HTTPException(422, "consent is required")
    try:
        people.clean_email(body.email)
    except ValueError:
        raise HTTPException(422, "email is not valid")
    pid, edit, connector = _new_shell()
    agent_page.remember_signup(pid, body.name, body.email)
    response.headers["Cache-Control"] = "no-store"
    return {"profile_id": pid, "edit_token": edit, "connector_url": _connector_url(request, connector),
            "agent_page_url": _agent_page_url(request, connector)}


def _new_shell() -> tuple[str, str, str]:
    """A profile shell with no person and no card: (pid, edit token, connector token). Expires after an hour unused."""
    with mcp_server.agent_lock:                                   # count and create together, so a burst cannot pass the cap
        def waiting() -> int:
            return sum(1 for p in store.edit_tokens if p not in store.cards)
        if waiting() >= MAX_CARDLESS_AGENT_PROFILES:
            mcp_server.expire_skeletons()                         # shells nobody used for an hour free their place first
            if waiting() >= MAX_CARDLESS_AGENT_PROFILES:
                raise HTTPException(429, "too many profiles are waiting for their agent, try again later")
        pid = "L" + uuid.uuid4().hex[:8]
        while pid in store.edit_tokens or pid in store.people:    # a clash would overwrite someone's owner token
            pid = "L" + uuid.uuid4().hex[:8]
        edit = auth.new_token(pid)
        connector = auth.new_connector_token(pid)                 # a new pid has no old token to drop
        mcp_server.skeleton_born[pid] = time.time()
    return pid, edit, connector


@app.post("/profiles/instinct")
def create_instinct_profile(request: Request, response: Response):
    """J4 (#162). One tap: an empty, anonymous shell (no name, no email, no consent yet) and its agent page URL.
    The user's consent comes later, in their own message to Instinct, and Instinct posts it to /a/<token>.
    Nothing shows or runs until then; an unused shell expires after an hour."""
    pid, edit, connector = _new_shell()
    agent_page.await_consent(pid)
    response.headers["Cache-Control"] = "no-store"
    return {"profile_id": pid, "edit_token": edit, "agent_url": _agent_page_url(request, connector)}


@app.post("/profiles/{pid}/connector")
def rotate_connector(pid: str, request: Request, response: Response, x_edit_token: str | None = Header(None)):
    """Owner only. Replaces the connector URL: the old one stops working at once. The new one is shown only here."""
    auth.require_owner(pid, x_edit_token)
    token = auth.rotate_connector_token(pid)
    if token is None:
        raise HTTPException(404, "profile not found")
    response.headers["Cache-Control"] = "no-store"
    return {"connector_url": _connector_url(request, token)}


Item = Annotated[str, StringConstraints(max_length=2000)]


class PasteProfileBody(BaseModel):
    """Same fields as the MCP tool submit_profile. The caps here bound the request size (a longer text is a 422, each
    list item at most 2000 characters); the real limits (clipping, one line, item counts) are applied by
    mcp_server.save_profile, the same function the tool uses."""
    display_name: str = Field(max_length=2000)
    headline: str = Field(max_length=5000)
    summary: str = Field(max_length=20000)
    wants: list[Item] = Field(max_length=200)
    offers: list[Item] = Field(max_length=200)
    ask: list[Item] | None = Field(default=None, max_length=200)
    style: str = Field(default="", max_length=5000)


@app.post("/profiles/{pid}/agent-profile")
def paste_agent_profile(pid: str, body: PasteProfileBody, x_edit_token: str | None = Header(None)):
    """Paste fallback for assistants without MCP: the user pastes the JSON their assistant wrote. Owner only; the same
    validation, text handling and storage as the MCP tool submit_profile."""
    auth.require_owner(pid, x_edit_token)
    return _save_agent_profile(pid, body.model_dump())


class PastedAnswerBody(BaseModel):
    text: str = Field(max_length=100_000)
    consent: bool = False      # J4: required for a one-tap Instinct shell (no consent yet); then stored as consent_at


@app.get("/agent/paste-prompt")
def paste_prompt(lang: str = Query("es", max_length=8)):
    """J1 (#162). The prompt to copy into an assistant without MCP (Instinct, any chat app). Spanish unless lang=en."""
    return Response(people.paste_prompt(lang), media_type="text/plain; charset=utf-8")


@app.post("/profiles/{pid}/paste")
def paste_answer(pid: str, body: PastedAnswerBody, x_edit_token: str | None = Header(None)):
    """J1 (#162). The assistant's whole answer as pasted (prose, ```json, typographic quotes): Part 1 pulls the profile
    out of it, then the same path as /agent-profile and the MCP tool. The text is data, never instructions.
    422 {"message", "missing": [fields]} when the profile is incomplete."""
    auth.require_owner(pid, x_edit_token)
    if agent_page.needs_consent(pid) and body.consent is not True:
        raise HTTPException(422, detail={"message": "consent is required", "missing": ["consent"]})
    try:
        fields = people.parse_pasted_profile(body.text)
    except ValueError as e:
        raise HTTPException(422, detail={"message": str(e), "missing": list(getattr(e, "missing", []))})
    out = _save_agent_profile(pid, fields)
    if body.consent:
        _apply_signup(pid)
    return out


def _save_agent_profile(pid: str, f: dict, client: str = "paste") -> dict:
    """mcp_server.save_profile with agent_client `client` ("paste" by default), its typed errors as HTTP codes."""
    try:
        return mcp_server.save_profile(pid, client, f["display_name"], f["headline"], f["summary"], f["wants"],
                                       f["offers"], f.get("ask"), f.get("style") or "")
    except mcp_server.InvalidConnector:
        raise HTTPException(404, "profile not found")
    except (mcp_server.Cooldown, mcp_server.CapReached) as e:
        raise HTTPException(429, str(e))
    except mcp_server.BuildFailed:
        raise HTTPException(503, "could not build the profile, try again")
    except ToolError:
        raise HTTPException(500, "could not save the profile")


_NO_STORE = {"Cache-Control": "no-store", "X-Robots-Tag": "noindex", "Referrer-Policy": "no-referrer"}


def _html(body: str, status: int = 200) -> Response:
    return Response(body, status_code=status, media_type="text/html; charset=utf-8", headers=_NO_STORE)


_GONE = ("Enlace no válido", "Este enlace no es válido o el perfil se ha borrado. Pide a tu usuario un enlace nuevo.")


@app.get("/a/{token}")
def agent_page_form(token: str, request: Request):
    """J3 (#162). The page an assistant without MCP (Instinct) opens and fills for its user. No JavaScript.
    The token is the connector token: it can send the profile and nothing else. Never in the access log."""
    pid = auth.pid_for_connector(token)
    if pid is None:
        return _html(agent_page.message_page(*_GONE), 404)
    return _html(agent_page.form_page(pid in store.cards, agent_page.pending_signup(pid).get("name", ""),
                                      _updates_url(request, token)))


def _updates_url(request: Request, token: str) -> str:
    return _agent_page_url(request, token) + agent_page.UPDATES


@app.get("/a/{token}/updates")
def agent_page_updates(token: str, request: Request, after: int = Query(0, ge=0, le=1_000_000)):
    """J6 (#162). This profile's progress as status data (four fixed states, app.people.agent_updates): plain text,
    JSON with Accept: application/json. States after `after` only. Same connector token as /a/<token>; it reads only
    its own profile. Never in the access log."""
    pid = auth.pid_for_connector(token)
    if pid is None:
        return _html(agent_page.message_page(*_GONE), 404)
    feed = agent_updates.feed(pid).after(after)
    headers = {"Cache-Control": "no-store", "X-Robots-Tag": "noindex", "Referrer-Policy": "no-referrer"}
    if "application/json" in request.headers.get("accept", ""):
        return JSONResponse(feed.as_json(), headers=headers)
    return Response(feed.text(), media_type="text/plain; charset=utf-8", headers=headers)


class NotifyBody(BaseModel):
    notify: bool


@app.post("/a/{token}/notify")
def agent_page_notify(token: str, body: NotifyBody, response: Response):
    """J6 (#162). The participant's switch on their progress view: whether their assistant should tell them about it
    (the feed's `notify`). Same token as /a/<token>; 409 until the profile has arrived. Never in the access log."""
    pid = auth.pid_for_connector(token)
    if pid is None:
        raise HTTPException(404, "not found")
    if not agent_updates.set_notify(pid, body.notify):
        raise HTTPException(409, "the profile has not arrived yet")
    response.headers["Cache-Control"] = "no-store"
    return {"notify": body.notify}


@app.post("/a/{token}")
async def agent_page_submit(token: str, request: Request):
    """J3. The filled form (form-urlencoded) or JSON. Same cleaning as /paste and the same save as the MCP tool
    submit_profile, with agent_client "instinct"; then the run starts. HTML answers: 200 with the receipt first
    (name, time, progress link, receipt id), 422 with the missing fields. A JSON body or Accept: application/json gets
    the same answers as JSON: {"saved": true, ...receipt} or {"saved": false, "missing" | "problem"}."""
    as_json = agent_page.wants_json(request.headers.get("content-type", ""), request.headers.get("accept", ""))

    def refuse(status: int, html: str, missing: list[str] | None = None, problem: str = "") -> Response:
        if as_json:
            return JSONResponse(agent_page.not_saved(missing, problem), status_code=status, headers=_NO_STORE)
        return _html(html, status)

    pid = auth.pid_for_connector(token)
    if pid is None:
        return refuse(404, agent_page.message_page(*_GONE), problem=_GONE[1])
    upd = _updates_url(request, token)
    body = await request.body()
    try:
        form = agent_page.read_body(request.headers.get("content-type", ""), body)
    except agent_page.BodyTooLarge:
        msg = "El perfil es demasiado largo. Acórtalo y envíalo otra vez."
        return refuse(413, agent_page.message_page("Demasiado largo", msg), problem=msg)
    except agent_page.UnsupportedBody:
        msg = "Envía el formulario o un JSON."
        return refuse(415, agent_page.message_page("Formato no admitido", msg), problem=msg)
    try:
        statement = agent_page.consent_from_form(form)
    except agent_page.NoConsent:
        msg = "Falta el consentimiento del usuario (consent=true)."
        return refuse(422, agent_page.problem_page(msg, form, upd), problem=msg)
    try:
        email = agent_page.email_from_form(form)
    except ValueError:
        msg = "El email no es válido."
        return refuse(422, agent_page.problem_page(msg, form, upd), problem=msg)
    try:
        fields = agent_page.profile_from_form(form)
    except ValueError as e:
        missing = list(getattr(e, "missing", []))
        return refuse(422, agent_page.error_page(missing, form, upd), missing,
                      "" if missing else "No se ha podido leer el perfil.")
    try:
        await asyncio.to_thread(_save_agent_profile, pid, fields, agent_page.DEFAULT_CLIENT)
    except HTTPException as e:
        msg = {404: _GONE[1], 429: "Espera unos segundos y envíalo otra vez.",
               503: "No hemos podido guardar el perfil. Inténtalo otra vez."}.get(e.status_code, "No hemos podido guardar el perfil.")
        return refuse(e.status_code, agent_page.message_page("Perfil no enviado", msg), problem=msg)
    await asyncio.to_thread(_apply_signup, pid, email, statement)
    await asyncio.to_thread(_start_run_quietly, pid)
    r = agent_page.receipt(pid, fields["display_name"], agent_page.progress_url(token), upd)
    if as_json:
        return JSONResponse(r, headers=_NO_STORE)
    return _html(agent_page.done_page(r))


def _apply_signup(pid: str, email: str = "", statement: str = "") -> None:
    """After the agent page saved the profile: the consent (now, and the user's words if sent) and the email (the one
    the agent sent, else the one typed at sign-up; for the brief email, never shown). The sign-up data is then forgotten."""
    email = email or agent_page.pending_signup(pid).get("email") or ""

    def write() -> None:
        p = store.people.get(pid)
        if p is None:
            return
        update: dict = {"consent_at": datetime.now(timezone.utc)}
        if email:
            update["email"] = email
        if statement:
            update["extra"] = {**(p.extra or {}), "consent_statement": statement}
        store.people[pid] = p.model_copy(update=update)
    tombstone.write_unless_erased([pid], write)
    agent_page.forget_signup(pid)
    agent_page.consent_given(pid)


def _start_run_quietly(pid: str) -> None:
    """Start the run now, so it goes on even if the user is in WhatsApp. When it cannot start yet, the web starts it."""
    try:
        _check_runnable(pid)
        runs.start(pid, with_nova=True)
    except (HTTPException, RunBusy, ProfileGone):
        pass
    except Exception:
        logger.exception("run start after the agent page failed")


@app.get("/profiles/{pid}/status")
def profile_status(pid: str, response: Response, x_edit_token: str | None = Header(None)):
    """J3. Owner only. Whether the profile has arrived (connected), who sent it (via: an agent client name such as
    "instinct", "agent" or "form") and the latest run id, if any."""
    auth.require_owner(pid, x_edit_token)
    response.headers["Cache-Control"] = "no-store"
    p = store.people.get(pid)
    connected = p is not None and pid in store.cards
    extra = (p.extra or {}) if p is not None else {}
    via = (extra.get("agent_client") or extra.get("via") or "form") if connected else None
    latest = runs.latest(pid) if connected else None
    return {"connected": connected, "via": via, "run_id": latest.id if latest else None}


@app.delete("/profiles/{pid}", status_code=204)
def delete_profile(pid: str, x_edit_token: str | None = Header(None)):
    """Delete my profile: only its owner. Everything stored about it goes (see app.platform.erase)."""
    auth.require_owner_to_erase(pid, x_edit_token)     # not is_owner: a retry after a half-finished delete still works
    try:
        erase.erase_profile(pid)
    except Exception:
        logger.exception("delete %s failed; the token is kept so the owner can retry", pid)
        raise HTTPException(500, "could not delete everything, try again")
    return Response(status_code=204)


@app.post("/profiles/{pid}/intro")
def add_intro(pid: str, media: UploadFile = File(...), x_edit_token: str | None = Header(None)):
    """Video or audio intro. Updates the person and rebuilds the agent card. Owner only."""
    auth.require_owner(pid, x_edit_token)              # 403 for unknown, seeded and other people alike
    p0 = store.people.get(pid)
    if p0 is None or p0.source != "live":
        raise HTTPException(404)
    data = _read_upload(media)
    try:
        r = interview.intro_from_media(data, media.content_type or "")
    except Exception:
        logger.exception("intro_from_media failed for %s", pid)
        raise HTTPException(422, "could not read the recording")
    update = {k: v for k, v in (("intro_transcript", r.transcript), ("intro_style", r.style)) if v and v.strip()}
    p = p0.model_copy(update=update)
    try:
        card_ = agents.build_card(p)
    except Exception:
        logger.exception("build_card failed for %s", pid)
        raise HTTPException(502, "could not update the profile, try again")
    def write() -> None:
        store.people[pid] = p
        store.cards[pid] = card_
    if not tombstone.write_unless_erased([pid], write):       # deleted while the recording was being read
        raise HTTPException(404)
    pipeline.warm_nova(card_)
    return {"intro": r, "card": card_}


@app.get("/profiles/{pid}/card")
def card(pid: str, x_edit_token: str | None = Header(None)):
    """Full card only for the owner (edit token). Everyone else gets the public fields."""
    p = store.people.get(pid)
    if pid not in store.cards or (p is not None and p.source == "nova"):   # no card for real Nova people
        raise HTTPException(404)
    c = store.cards[pid]
    if auth.is_owner(pid, x_edit_token):
        return c
    return _public_card(c)


SSE_HEADERS = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}     # compared literally by a test


# Interview (Part 3, ask #102). Our confirm runs first (same path, registered before the router): it calls Part 3's
# confirm, then writes the returned public items into the Person and the ask items into extra["ask"] and rebuilds
# the agent card. Never through /intro, which would keep the full transcript, secrets included.
INTERVIEW_INTERESTS = {"goal", "background", "other"}       # public categories that read as interests; "offer" -> offers


def _candidate_from_interview(pid: str, shown: dict):
    """The Person with the interview's public and ask items merged in, and its rebuilt card. Writes nothing."""
    p0 = store.people.get(pid)
    if p0 is None:
        return None
    public = shown.get("public") or []
    ask = [i["text"] for i in shown.get("ask") or [] if i.get("text")]
    add_i = [i["text"] for i in public if i.get("category") in INTERVIEW_INTERESTS and i.get("text")]
    add_o = [i["text"] for i in public if i.get("category") == "offer" and i.get("text")]
    merge = lambda old, new: list(dict.fromkeys([*old, *new]))  # noqa: E731
    p = p0.model_copy(update={"interests": merge(p0.interests, add_i), "offers": merge(p0.offers, add_o),
                              "extra": {**p0.extra, "ask": ask}})
    try:
        card_ = agents.build_card(p)
    except Exception:
        logger.exception("build_card after interview failed for %s", pid)
        raise HTTPException(502, detail={"code": "card_failed",
                                         "message": "The agent card could not be rebuilt. Nothing was saved: try again."})
    return p, card_


def _commit_interview(pid: str, p, card_) -> None:
    def write():
        store.people[pid] = p
        store.cards[pid] = card_
    tombstone.write_unless_erased([pid], write)      # a profile deleted while the card was being built stays deleted


@app.post("/interviews/{iid}/confirm")
def interview_confirm(iid: str, card_in: InterviewCard, x_edit_token: str | None = Header(None)):
    from app.interview import routes as r3
    # Same checks as Part 3's confirm, without its writes: the candidate card is built first, so a model failure
    # leaves the interview available for a retry (Part 3's confirm writes the vault and drops the interview).
    iv = r3._get(iid, x_edit_token)
    if card_in.person_id != iv.person_id:
        raise HTTPException(422, "card belongs to another person")
    r3._check_bounds(card_in)
    with r3._lock:
        turns_ = r3.user_turns(iv)
    valid = r3.validate_card(card_in, turns_)
    brief = lambda i: {"id": i.id, "category": i.category, "text": i.text}  # noqa: E731
    view = r3.agent_view(valid)
    cand = _candidate_from_interview(iv.person_id, {"public": [brief(i) for i in view if i.tier == "public"],
                                                    "ask": [brief(i) for i in view if i.tier == "ask"]})
    shown = r3.confirm(iid, card_in, x_edit_token)           # vault write and interview drop live in Part 3
    if cand is not None:
        _commit_interview(iv.person_id, *cand)
    return shown


from app.interview.routes import router as interview_router  # noqa: E402  (Part 3: the package no longer re-exports it)

app.include_router(interview_router)
app.include_router(admin.router)       # /admin/* (needs ADMIN_TOKEN) and /events/{slug}/stats
app.include_router(recruiters.router)  # /recruiter/* and the organiser's codes (docs/recruiter-login.md)


def _check_runnable(pid: str) -> None:
    if pipeline.seed_state["status"] not in ("done", "error") and BACKGROUND_SEED:
        raise HTTPException(503, "warming up")
    if pid not in store.cards:
        raise HTTPException(404)


def _event_pos(last_event_id: str | None) -> int:
    """Last-Event-ID as a position. Anything that is not a plain, short ASCII number counts as 0."""
    v = (last_event_id or "").strip()
    return int(v) if re.fullmatch(r"[0-9]{1,9}", v) else 0


def _stream(state: runlog.RunState, last_event_id: str | None, after: int | None):
    """Events after `after` (or Last-Event-ID), then the live ones. Closing the connection never cancels the run."""
    pos = max(0, after) if after is not None else _event_pos(last_event_id)
    if not state.running and (not state.events or 0 < pos >= len(state.events)):
        return Response(status_code=204)               # nothing left: tells EventSource to stop reconnecting
    return StreamingResponse(state.stream(after=pos), media_type="text/event-stream",
                             headers={**SSE_HEADERS, "X-Run-Id": state.id})


def run_owner(pid: str, x_edit_token: str | None = Header(None), authorization: str | None = Header(None)) -> None:
    """#267: starting or following a profile's run is for its owner: a run costs money and its verdicts are private.
    The organiser's admin bearer also passes (scripts/warm.sh warms the pair cache on seeded attendees, who have no token)."""
    if authorization and admin.is_admin(authorization):
        return
    auth.require_owner(pid, x_edit_token)


def conversation_reader(cid: str, x_edit_token: str | None = Header(None)) -> None:
    """#267: a conversation is for the two people in it (the turns hold what each agent shared)."""
    c = store.conversations.get(cid)
    if c is None or auth.pid_for_token(x_edit_token) not in (c.a_id, c.b_id):   # 403 either way: no existence oracle
        raise HTTPException(403, detail={"code": "not_owner", "message": "Only the two people in this conversation can read it."})


@app.get("/profiles/{pid}/run", dependencies=[Depends(run_owner)])
def run_stream(pid: str, after: int | None = Query(None), last_event_id: str | None = Header(None)):
    """Server-sent events: shortlist, turn, verdict, result, error, done. Joins the run in flight or starts one.
    A reconnect (Last-Event-ID or after) never starts a run: it follows the profile's latest run, or answers 204 if the
    profile has none. An id beyond the end of that run cannot belong to it (another tab started a newer one), so it is
    ignored and the stream starts from the beginning of the latest run. Owner only (#267): it can start a paid run."""
    _check_runnable(pid)
    if last_event_id or after is not None:
        state = runs.latest(pid)
        if state is None:
            return Response(status_code=204)
        raw = after if after is not None else _event_pos(last_event_id)
        if raw > len(state.events):
            after, last_event_id = 0, None
        return _stream(state, last_event_id, after)
    try:
        return _stream(runs.attach_or_start(pid), None, None)
    except RunBusy:
        raise HTTPException(429, "busy, try again")
    except ProfileGone:
        raise HTTPException(404)


@app.post("/profiles/{pid}/runs", dependencies=[Depends(run_owner)])
def start_run(pid: str, with_nova: bool = Query(True)):
    """Creates the run of this profile, or returns the one in flight (one at a time per profile). Owner only (#267):
    a run costs money and its verdicts are private. The stream URL it returns is the capability to follow it."""
    _check_runnable(pid)
    try:
        state = runs.start(pid, with_nova=with_nova)
    except RunBusy:
        raise HTTPException(429, "busy, try again")
    except ProfileGone:
        raise HTTPException(404)
    return {"run_id": state.id, "status": "running" if state.running else state.status,
            "stream": f"/runs/{state.id}/stream"}


@app.get("/runs/{rid}/stream")
def run_events(rid: str, after: int | None = Query(None), last_event_id: str | None = Header(None)):
    state = runs.get(rid)
    if state is None:
        raise HTTPException(404, "run not found")
    return _stream(state, last_event_id, after)


@app.get("/runs/{rid}")
def run_summary(rid: str):
    s = runlog.summary(rid)
    if s is None:
        raise HTTPException(404, "run not found")
    return s


@app.get("/metrics")
def metrics():
    return runlog.metrics()


@app.get("/profiles/{pid}/matches")
def matches(pid: str, x_edit_token: str | None = Header(None)):
    """Verdicts, reasons and conversation ids: owner only. The live run stays open (EventSource sends no headers)."""
    auth.require_owner(pid, x_edit_token)
    return [pipeline._public_result(r) for r in store.results.get(pid, [])]


@app.get("/conversations/{cid}", dependencies=[Depends(conversation_reader)])
def conversation(cid: str):
    if cid not in store.conversations:
        raise HTTPException(404)
    # debrief (#78): each agent's post-call notes, which may hold a concern about the other person. Never served (ask #88).
    return store.conversations[cid].model_dump(mode="json", exclude={"debrief"})


class ByBody(BaseModel):
    by: str


def _row(i: intros.Intro, pid: str) -> dict:
    """Intro as seen by pid. Never exposes more than that side may know."""
    other = i.to_id if i.from_id == pid else i.from_id
    p = store.people.get(other)
    sent = i.from_id == pid
    status, decided = i.status, i.decided_at
    if i.kind == "beer" and sent and status == "declined":   # BEER6: "Not now" is not told: your card still reads as sent
        status, decided = "requested", None
    row = {"id": i.id, "other_id": other, "other_name": (mcp_server.public_line(p.display_name, mcp_server.MAX_NAME) or "Attendee") if p else other,
           "direction": "sent" if sent else "received", "status": status,
           "created_at": i.created_at, "decided_at": decided}
    if i.kind == "beer":
        row["kind"] = i.kind
    if i.status == "accepted":
        row.update(match_id=i.match_id, headline=mcp_server.public_line(p.headline, mcp_server.MAX_TEXT) if p else None, score=i.score)
        if pid == i.a_id:
            row["first_question"] = i.first_question
        if i.answered_by and sent:                    # a recruiter said yes for the stand: who to look for
            row["answered_by"] = i.answered_by
        row["can_reveal"] = auth.has_owner(other)     # false for seeded or simulated attendees (no person to read it)
        row["revealed_by_you"] = _revealed(pid, i.id)
        row["revealed_by_them"] = _revealed(other, i.id)
        m = i.meeting
        row["meeting"] = None if m is None else {"at": m.at, "place": m.place, "status": m.status,
                                                 "proposed_by_you": m.proposed_by == pid, "by_agents": m.by_agents,
                                                 "cancelled_by_you": m.cancelled_by == pid}
        if i.routed_from:                            # #214: a company's hiring agent passed the candidate to this team
            via = store.people.get(i.routed_from)
            row["routed_from"] = i.routed_from
            row["routed_from_name"] = mcp_server.public_line(via.display_name, mcp_server.MAX_NAME) if via else ""
            if not intros.is_stand(pid):             # the hiring agent's sentence is about the candidate: only they read it
                row["route_reason"] = mcp_server.public_line(i.route_reason, 120)   # only the candidate reads it
        if i.prep_status != "none":                  # K1: the stand agent's answers before the meeting (quoted data)
            from app.platform import karumi
            row["prep_status"] = karumi.status_of(i)
            row["prep"] = [{"question": x.question, "answer": x.answer, "source": x.source} for x in i.prep]
    elif sent and i.status == "requested":
        row["match_id"] = i.match_id
    return row


_revealed = intros.revealed                        # also read by the recruiter inbox


def _intro_call(fn, key: str, body: ByBody, token: str | None):
    auth.require_owner(body.by, token)                 # only the person themselves can ask, accept or decline
    try:
        return _row(fn(key, body.by), body.by)
    except intros.IntroError as e:
        raise HTTPException(e.http_status, detail={"code": e.code, "message": e.message})


@app.post("/matches/{mid}/request")
def request_intro(mid: str, body: ByBody, x_edit_token: str | None = Header(None)):
    return _intro_call(intros.request, mid, body, x_edit_token)   # the match email goes out from intros._double_yes


@app.get("/profiles/{pid}/beer")
def beer(pid: str, x_edit_token: str | None = Header(None)):
    from app.people import highlights
    from app.platform.models import BeerCard

    auth.require_owner(pid, x_edit_token)
    results = intros.beer_results(pid)
    beers = {(i.to_id if i.from_id == pid else i.from_id): i
             for i in intros.for_person(pid) if i.kind == "beer"}
    cards = []
    # Conversations have no timestamp. Store iteration preserves insertion order across restarts.
    for cid in reversed(list(store.conversations)):
        if cid not in results:
            continue
        c = store.conversations[cid]
        other = c.b_id if c.a_id == pid else c.a_id
        person = store.people[other]
        i = beers.get(other)
        found = highlights.ready(c, store.cards.get(c.a_id), store.cards.get(c.b_id))   # never waits for the model
        if not i and not highlights.is_fun(found):
            continue                            # BEER5 (#352): only the conversations with something fun (a Cheers stays)
        state = i.status if i else "none"
        if state == "requested":                # BEER6: business cards, not blind. A card sent to you shows at once
            state = "sent" if i.from_id == pid else "received"   # "Send yours back" (accept or your own card) swaps them
        elif state == "declined" and i.from_id == pid:
            state = "sent"                      # "Not now" is not told to the sender
        cards.append(BeerCard(
            conversation_id=cid, person_id=other, matched=results[cid].is_match,
            display_name=mcp_server.public_line(person.display_name, mcp_server.MAX_NAME) or "Attendee",
            headline=mcp_server.public_line(person.headline, mcp_server.MAX_TEXT) or "",
            highlights=found,
            cheers=state, meeting=i.meeting if i else None, intro_id=i.id if i and state != "none" else None,
            interests=[x for x in (mcp_server.public_line(t, mcp_server.MAX_TEXT) for t in
                                   (store.cards[other].interests if other in store.cards else [])[:6]) if x]))
    return cards


@app.post("/conversations/{cid}/cheers", dependencies=[Depends(conversation_reader)])
def cheers(cid: str, body: ByBody, x_edit_token: str | None = Header(None)):
    return _intro_call(intros.cheers, cid, body, x_edit_token)


@app.post("/intros/{iid}/accept")
def accept_intro(iid: str, body: ByBody, x_edit_token: str | None = Header(None)):
    return _intro_call(intros.accept, iid, body, x_edit_token)


@app.post("/intros/{iid}/decline")
def decline_intro(iid: str, body: ByBody, x_edit_token: str | None = Header(None)):
    return _intro_call(intros.decline, iid, body, x_edit_token)


class MeetingBody(BaseModel):
    by: str
    at: datetime                                   # ISO 8601 with a timezone, e.g. 2026-12-13T11:30:00+01:00
    place: str = Field(max_length=500)             # trimmed and checked to 120 characters in intros


@app.post("/intros/{iid}/meeting")
def propose_meeting(iid: str, body: MeetingBody, x_edit_token: str | None = Header(None)):
    """After a double yes, either side proposes when and where; the other confirms. Owner of `by` only."""
    auth.require_owner(body.by, x_edit_token)
    try:
        return _row(intros.propose_meeting(iid, body.by, body.at, body.place), body.by)
    except intros.IntroError as e:
        raise HTTPException(e.http_status, detail={"code": e.code, "message": e.message})


class ConfirmMeetingBody(BaseModel):
    by: str
    at: datetime | None = None                     # the time the person saw; a different current time answers 409


@app.post("/intros/{iid}/meeting/confirm")
def confirm_meeting(iid: str, body: ConfirmMeetingBody, x_edit_token: str | None = Header(None)):
    auth.require_owner(body.by, x_edit_token)
    try:
        return _row(intros.confirm_meeting(iid, body.by, body.at), body.by)
    except intros.IntroError as e:
        raise HTTPException(e.http_status, detail={"code": e.code, "message": e.message})


@app.post("/intros/{iid}/meeting/cancel")
def cancel_meeting(iid: str, body: ByBody, x_edit_token: str | None = Header(None)):
    """C10: "I can't make it". Either side cancels the meeting; the slot is free again and either may propose another."""
    return _intro_call(intros.cancel_meeting, iid, body, x_edit_token)


class OfferClaimBody(BaseModel):
    by: str
    at: datetime
    place: str = Field(max_length=500)


def _offer_call(fn, *args):
    try:
        return fn(*args)
    except intros.IntroError as e:
        raise HTTPException(e.http_status, detail={"code": e.code, "message": e.message})


def _offer_owner(by: str, token: str | None) -> None:
    if not auth.is_owner(by, token):                   # anyone else gets the same 404 as for an offer that does not exist
        raise HTTPException(404, detail={"code": "not_found", "message": "Offer not found."})


@app.get("/offers/{oid}")
def get_offer(oid: str, by: str = Query(max_length=100), x_edit_token: str | None = Header(None)):
    """Meetings v2: a freed meeting place offered to `by` for 15 minutes, with the slots they can take."""
    _offer_owner(by, x_edit_token)
    return _offer_call(waitlist.view, oid, by)


@app.post("/offers/{oid}/claim")
def claim_offer(oid: str, body: OfferClaimBody, x_edit_token: str | None = Header(None)):
    """Takes one of the offered slots: the intro row, its meeting `confirmed`, or `proposed` when the company's team
    (a live recruiter code) confirms it."""
    _offer_owner(body.by, x_edit_token)
    return _row(_offer_call(waitlist.claim, oid, body.by, body.at, body.place), body.by)


@app.post("/offers/{oid}/decline", status_code=204)
def decline_offer(oid: str, body: ByBody, x_edit_token: str | None = Header(None)):
    _offer_owner(body.by, x_edit_token)
    _offer_call(waitlist.decline, oid, body.by)


@app.post("/stands/{sid}/meeting")
def book_stand_meeting(sid: str, body: ByBody, x_edit_token: str | None = Header(None)):
    """C10, fair demo: book a meeting with a company stand of your event, matched or not. The company's yes is given:
    the intro is accepted and the meeting confirmed at once. Anyone who is not a stand answers 409 not_a_stand."""
    return _intro_call(intros.book_stand, sid, body, x_edit_token)


reveal_log = logging.getLogger("app.reveal")      # spec point 10: every reveal is logged (ids only, never the text)


class RevealBody(BaseModel):
    by: str
    revealed_item_ids: list[str] = Field(default_factory=list, max_length=20)


@app.get("/profiles/{pid}/reveal-options")
def reveal_options(pid: str, x_edit_token: str | None = Header(None)):
    """Your own secrets, to tick which ones to reveal after a double yes. Owner only."""
    auth.require_owner(pid, x_edit_token)
    from app.matching import vault
    return [{"id": s.id, "category": s.category, "text": s.text} for s in vault.reveal_options(pid)]


@app.post("/intros/{iid}/reveal")
def reveal(iid: str, body: RevealBody, x_edit_token: str | None = Header(None)):
    """After both said yes, each side may reveal some of their own secrets to the other (ask #102). Owner only;
    a foreign item id is 422. Sending the list again replaces the earlier choice."""
    auth.require_owner(body.by, x_edit_token)
    i = store.intros.get(iid)
    if i is None or body.by not in (i.from_id, i.to_id):
        raise HTTPException(404, detail={"code": "not_found", "message": "No such intro for this person."})
    if i.status != "accepted":
        raise HTTPException(409, detail={"code": "not_accepted", "message": "Reveal only after both said yes."})
    other = i.to_id if body.by == i.from_id else i.from_id
    if not auth.has_owner(other):                       # seeded or simulated: accepted by its agent, no person said yes
        raise HTTPException(409, detail={"code": "no_person", "message": "Nobody can read a reveal to this attendee."})
    if i.meeting is None or i.meeting.status != "confirmed":     # C10: contact only once both have a time and a place
        raise HTTPException(409, detail={"code": "no_meeting", "message": "Reveal once the meeting is confirmed."})
    from app.matching import vault
    ids = list(dict.fromkeys(body.revealed_item_ids))
    if not ids and vault.get(body.by) is None:
        reveal_log.info("reveal intro=%s by=%s to=%s items=- (no vault entry)", iid, body.by, other)
        return _row(i, body.by)                       # nothing to reveal and no vault entry: nothing to store
    try:
        vault.record_reveal(body.by, iid, ids)
    except ValueError as e:
        reveal_log.warning("reveal refused intro=%s by=%s items=%s (%s)", iid, body.by, ",".join(ids), e)
        raise HTTPException(422, detail={"code": "not_your_item", "message": str(e)})
    reveal_log.info("reveal intro=%s by=%s to=%s items=%s", iid, body.by, other, ",".join(ids) or "-")
    return _row(i, body.by)


@app.get("/profiles/{pid}/intros")
def profile_intros(pid: str, x_edit_token: str | None = Header(None)):
    """Who asked whom is private: owner only."""
    auth.require_owner(pid, x_edit_token)
    # BEER6: a business card sent to you is visible here too (it was blind in BEER5); answering it swaps the cards.
    return [_row(i, pid) for i in intros.for_person(pid)]
