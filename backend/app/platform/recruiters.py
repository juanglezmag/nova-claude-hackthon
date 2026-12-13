"""Part 4. Recruiter login (docs/recruiter-login.md): a company's team signs in with the code the organiser gave them
and answers the candidates who asked to meet their stands.

The organiser creates one code per company and event; only its hash is stored and a new code replaces the old one. A
sign-in gives a long random token (stored hashed, sent as X-Recruiter-Token) that works only while its code exists. It
opens this module's routes and nothing else: it is not the stand's edit token, so it cannot edit or delete the stand.
A recruiter sees only candidates with a request to their company, and only public lines about them.
"""
from __future__ import annotations

import hmac
import logging
import re
import secrets
import threading
import time
from collections import OrderedDict, deque
from dataclasses import dataclass
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field

from app.contracts import MatchResult, now
from app.platform import admin as admin_mod
from app.platform import company_route, events, intros, mcp_server
from app.platform.auth import token_hash
from app.platform.models import EventRecord, Intro, IntroError, RecruiterCode, RecruiterSession, SlotOffer, is_double_yes
from app.platform.store import store

logger = logging.getLogger(__name__)
ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"      # no 0/O, 1/I/L: the code is read aloud and typed on a phone
MAX_NAME = 40
SESSION_TTL = timedelta(days=7)
CODE_GROUPS = 3                                   # of 4 characters: about 60 bits, so a copy of the hashes is no use
WRONG_MAX, WRONG_WINDOW_S = 20, 60.0              # wrong codes per address; a right code is never refused
WRONG_ADDRESSES = 1000                            # addresses remembered, the oldest forgotten first
MAX_WHY = 2
MAX_EMAIL = 120
EMAIL_RE = re.compile(r"^[^@\s<>,;\"']+@[^@\s<>,;\"']+\.[^@\s<>,;\"']+$")
EMAIL_CODE_TTL = timedelta(minutes=10)
EMAIL_CODE_TRIES = 5
EMAIL_RESEND_AFTER = timedelta(minutes=1)
_lock = threading.RLock()
_wrong: OrderedDict[str, deque[float]] = OrderedDict()
_index_lock = threading.Lock()


# ---- companies and codes --------------------------------------------------------------------------------------------

def companies(rec: EventRecord) -> dict[str, list[str]]:
    """company -> its stand ids, in the organiser's order: the company route's rule, never the stand's own name. Case is
    ignored."""
    out: dict[str, list[str]] = {}
    for sid in events.stand_ids(rec):
        name = company_route.company_name(rec, sid)
        if name:
            out.setdefault(next((c for c in out if c.casefold() == name.casefold()), name), []).append(sid)
    return out


def _stands_of(slug: str, company: str) -> list[str]:
    rec = events.record(slug)
    if rec is None:
        return []
    return next((sids for c, sids in companies(rec).items() if c.casefold() == company.casefold()), [])


def _codes_of(slug: str, company: str) -> list[str]:
    return [k for k, c in store.recruiter_codes.items() if c.slug == slug and c.company.casefold() == company.casefold()]


def answers(stand_id: str, other_id: str) -> bool:
    """True when a company with a live code staffs this stand at `other_id`'s event: its team answers, so nothing may be
    accepted or confirmed on its behalf (intros._answers_alone, intros._says_yes_alone)."""
    slug = events.event_of(other_id)
    return any(c.slug == slug and stand_id in _stands_of(slug, c.company) for c in store.recruiter_codes.values())


def _normal(code: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", code.upper())


def _drop_code(code_id: str) -> None:
    for k, s in store.recruiter_sessions.items():
        if s.code_id == code_id:
            store.recruiter_sessions.pop(k, None)
    store.recruiter_codes.pop(code_id, None)


def new_code(slug: str, company: str) -> str:
    """Create the company's code and stop the old one, signing its team out. The code is returned once, never stored."""
    prefix = re.sub(r"[^A-Z0-9]", "", company.upper())[:10] or "STAND"
    groups = ["".join(secrets.choice(ALPHABET) for _ in range(4)) for _ in range(CODE_GROUPS)]
    code = "-".join([prefix, *groups])
    with _lock:
        for old in _codes_of(slug, company):
            _drop_code(old)
        store.recruiter_codes[token_hash(_normal(code))] = RecruiterCode(slug=slug, company=company, created_at=now())
    return code


# ---- sign-in --------------------------------------------------------------------------------------------------------

def _expired(s: RecruiterSession) -> bool:
    return now() - s.created_at > SESSION_TTL


def _address(request: Request) -> str:
    """Where a sign-in comes from, for the wrong-code count only. The last X-Forwarded-For entry is the one our own proxy
    wrote; the earlier ones are whatever the caller sent."""
    last = request.headers.get("x-forwarded-for", "").split(",")[-1].strip()
    return (last or (request.client.host if request.client else ""))[:64]


def _count_wrong(address: str) -> bool:
    """Notes a wrong code from `address`; True when it has already sent too many in the last minute."""
    t = time.monotonic()
    tries = _wrong.setdefault(address, deque(maxlen=WRONG_MAX))
    _wrong.move_to_end(address)
    while len(_wrong) > WRONG_ADDRESSES:
        _wrong.popitem(last=False)
    full = len(tries) == tries.maxlen and t - tries[0] <= WRONG_WINDOW_S
    if not full:
        tries.append(t)
    return full


def _code_hash(session_id: str, code: str) -> str:
    return token_hash(f"{session_id}:{code}")          # salted with the session: one table of 10^6 hashes is no use


def _new_email_code(session_id: str, s: RecruiterSession) -> tuple[RecruiterSession, str]:
    """A fresh 6-digit code for the session's email: stored hashed, 10 minutes, 5 tries. Returns the session and the code."""
    code = f"{secrets.randbelow(10**6):06d}"
    return s.model_copy(update={"email_code_hash": _code_hash(session_id, code), "email_code_tries": 0,
                                "email_code_expires": now() + EMAIL_CODE_TTL}), code


def email_status(s: RecruiterSession) -> str:
    return "verified" if s.email and s.email_verified else "pending" if s.email else "none"


def sign_in(code: str, name: str, address: str = "", email: str = "") -> tuple[str, RecruiterCode, RecruiterSession]:
    """`email` (optional, already checked): the work email to verify. The 6-digit code that proves it is mailed here
    (people.send_login_code, after the lock is released); until it is entered no email is ever used."""
    with _lock:
        code_id = token_hash(_normal(code))
        found = store.recruiter_codes.get(code_id)
        if found is None:                           # the code is checked first: nobody's mistakes can lock a team out
            if _count_wrong(address):
                raise HTTPException(429, detail={"code": "too_many_tries", "message": "Too many wrong codes. Check it with the organiser."})
            raise HTTPException(401, detail={"code": "bad_code", "message": "That code does not work. Check it or ask the organiser."})
        for k, s in store.recruiter_sessions.items():
            if _expired(s):
                store.recruiter_sessions.pop(k, None)
        token = secrets.token_urlsafe(32)
        session = RecruiterSession(code_id=code_id, name=name, created_at=now(), email=email)
        sent = None
        if email:
            session, sent = _new_email_code(token_hash(token), session)
        store.recruiter_sessions[token_hash(token)] = session
    if sent:
        intros.send_later("send_login_code", email, sent, found.company)
    return token, found, session


class Recruiter(BaseModel):
    """Who is asking: resolved from the token on every call, so a stopped code or a removed stand counts at once."""
    session_id: str
    slug: str
    company: str
    name: str
    stands: list[str]
    email: str = ""                                  # the VERIFIED work email only (copied to the intros they handle)
    email_status: str = "none"                       # none | pending | verified


def current(x_recruiter_token: str | None = Header(None, max_length=200)) -> Recruiter:
    sid = token_hash(x_recruiter_token or "")
    s = store.recruiter_sessions.get(sid)
    code = store.recruiter_codes.get(s.code_id) if s and not _expired(s) else None
    if s is None or code is None or events.record(code.slug) is None:
        raise HTTPException(401, detail={"code": "signed_out", "message": "Sign in again with your company code."})
    return Recruiter(session_id=sid, slug=code.slug, company=code.company, name=s.name,
                     stands=_stands_of(code.slug, code.company), email_status=email_status(s),
                     email=s.email if s.email and s.email_verified else "")


# ---- requests -------------------------------------------------------------------------------------------------------

def _stand_in(i: Intro, r: Recruiter) -> str | None:
    """The company's stand in this intro, or None when it is not theirs (another company, or another event's copy of a
    fictional stand)."""
    sid = next((s for s in (i.to_id, i.from_id) if s in r.stands), None)
    return sid if sid and admin_mod._intro_event(i) == r.slug else None


def _own_intro(iid: str, r: Recruiter) -> tuple[Intro, str]:
    i = store.intros.get(iid)
    sid = _stand_in(i, r) if i else None
    if i is None or sid is None:                     # same answer whether it exists or not
        raise HTTPException(404, detail={"code": "not_found", "message": "Request not found."})
    return i, sid


@dataclass
class _Index:
    """What a poll needs from one event without walking the whole store. Ids and results only: an intro's status, and
    whether it still exists, is always read live, so an answer or an erase shows at once."""
    at: float
    intro_ids: list[str]
    matches: dict[str, MatchResult]                  # by conversation id, only for those intros
    pairs: list[tuple[str, str]]                     # who talked to whom


_indexes: dict[str, _Index] = {}


def _index(slug: str) -> _Index:
    """Reused for admin.CACHE_TTL seconds, like the counters: a team's phones all poll every 5 s."""
    with _index_lock:
        hit = _indexes.get(slug)
        if hit and time.monotonic() - hit.at < admin_mod.CACHE_TTL:
            return hit
        at = time.monotonic()
        mine = [i for i in store.intros.values() if admin_mod._intro_event(i) == slug]
        wanted = {i.match_id for i in mine}
        matches: dict[str, MatchResult] = {}
        for results in store.results.values():
            for m in results:
                if m.conversation_id in wanted:
                    matches.setdefault(m.conversation_id, m)
        fresh = _Index(at, [i.id for i in mine], matches, [(a, b) for a, b, _ in admin_mod._conversations(slug).values()])
        _indexes[slug] = fresh
        return fresh


def forget_indexes() -> None:
    """After a profile is erased: the reused lists may still hold results about that person."""
    with _index_lock:
        _indexes.clear()


def _why(i: Intro, m: MatchResult | None) -> list[str]:
    """The match's public reasons (written for either side to read); [] when a newer run replaced that result."""
    lines = [mcp_server.public_line(x, mcp_server.MAX_TEXT) for x in (m.verdict.reasons if m else [])]
    return [x for x in lines if x][:MAX_WHY]


def _stand_name(sid: str) -> str:
    p = store.people.get(sid)
    return (mcp_server.public_line(p.display_name, mcp_server.MAX_NAME) if p else "") or "Stand"


MAX_QUESTION = 300                      # #355: one suggested opening question, as the candidate's brief shows it


def _freed(r: "Recruiter") -> list[dict]:
    """#355: the meeting places freed at this company's stands and offered to waitlisted candidates, one row per freed
    place (its newest offer). Who is offered it stays private until they claim it: no candidate name or id here."""
    latest: dict[str, SlotOffer] = {}
    for o in store.slot_offers.values():
        if o.slug == r.slug and o.stand_id in r.stands:
            cur = latest.get(o.freed_from)
            if cur is None or (o.created_at, len(o.skipped)) > (cur.created_at, len(cur.skipped)):   # later in the chain wins a tie
                latest[o.freed_from] = o
    t = now()
    rows = []
    for o in sorted(latest.values(), key=lambda o: o.at):
        state = "taken" if o.status == "claimed" else ("waiting" if o.status == "open" and t < o.expires_at else "expired")
        rows.append({"stand_id": o.stand_id, "stand_name": _stand_name(o.stand_id), "at": o.at,
                     "place": mcp_server.public_line(o.place, mcp_server.MAX_TEXT), "status": state})
    return rows


def _row(i: Intro, sid: str, m: MatchResult | None) -> dict:
    other = i.from_id if i.to_id == sid else i.to_id
    p = store.people.get(other)
    row = {"id": i.id, "stand_id": sid, "stand_name": _stand_name(sid),
           "name": (mcp_server.public_line(p.display_name, mcp_server.MAX_NAME) if p else "") or "Candidate",
           "headline": mcp_server.public_line(p.headline, mcp_server.MAX_TEXT) if p else "",
           "score": i.score, "why": _why(i, m), "status": i.status, "can_answer": i.status == "requested" and i.to_id == sid,
           # #355: the question the agents suggested to open the meeting. `first_question_by` says who asks it: the
           # candidate (the run belongs to them: a_id) or this stand; one plain public line, "" when there is none.
           "first_question": (q := mcp_server.public_line(i.first_question, MAX_QUESTION)),
           "first_question_by": ("you" if i.a_id == sid else "candidate") if q else "",
           "created_at": i.created_at, "decided_at": i.decided_at, "answered_by": i.answered_by}
    if i.status == "accepted":
        meet = i.meeting
        row["meeting"] = None if meet is None else {"at": meet.at, "place": meet.place, "status": meet.status,
                                                    "proposed_by_you": meet.proposed_by == sid, "by_agents": meet.by_agents,
                                                    "cancelled_by_you": meet.cancelled_by == sid}
        row["shared"] = intros.revealed(other, i.id) if is_double_yes(i) else []    # what the candidate chose to show this stand after the yes
    return row


router = APIRouter()


class LoginBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(min_length=1, max_length=60)
    name: str = Field(min_length=1, max_length=200)
    email: str | None = Field(default=None, max_length=MAX_EMAIL)       # optional: the old front sends no email


@router.post("/recruiter/login")
def login(body: LoginBody, request: Request):
    name = mcp_server.public_line(body.name, MAX_NAME)        # candidates read it: one plain line
    if not name:
        raise HTTPException(422, detail={"code": "bad_name", "message": "Type your name."})
    email = (body.email or "").strip().lower()
    if email and not EMAIL_RE.match(email):
        raise HTTPException(422, detail={"code": "bad_email", "message": "Check the work email."})
    token, code, session = sign_in(body.code, name, _address(request), email)
    return {"token": token, "company": code.company, "name": name, "email_status": email_status(session)}


class VerifyBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(max_length=20)


@router.post("/recruiter/email/verify")
def verify_email(body: VerifyBody, r: Recruiter = Depends(current)):
    """The 6-digit code mailed at sign-in. Wrong: 422 bad_code (5 tries per code, then 429 too_many_tries); late: 410
    code_expired. Only a verified email is ever copied to an intro."""
    with _lock:
        s = store.recruiter_sessions.get(r.session_id)
        if s is None or not s.email:
            raise HTTPException(422, detail={"code": "no_email", "message": "No work email to verify."})
        if s.email_verified:
            return {"email_status": "verified"}
        if not s.email_code_hash or s.email_code_expires is None or now() >= s.email_code_expires:
            raise HTTPException(410, detail={"code": "code_expired", "message": "That code expired. Ask for a new one."})
        if s.email_code_tries >= EMAIL_CODE_TRIES:
            raise HTTPException(429, detail={"code": "too_many_tries", "message": "Too many wrong codes. Ask for a new one."})
        typed = re.sub(r"\D", "", body.code)
        if not hmac.compare_digest(_code_hash(r.session_id, typed), s.email_code_hash):
            store.recruiter_sessions[r.session_id] = s.model_copy(update={"email_code_tries": s.email_code_tries + 1})
            raise HTTPException(422, detail={"code": "bad_code", "message": "That code does not match."})
        store.recruiter_sessions[r.session_id] = s.model_copy(update={
            "email_verified": True, "email_code_hash": "", "email_code_expires": None, "email_code_tries": 0})
    return {"email_status": "verified"}


@router.post("/recruiter/email/resend", status_code=204)
def resend_email_code(r: Recruiter = Depends(current)):
    """A new code (the old one stops working), at most once a minute."""
    with _lock:
        s = store.recruiter_sessions.get(r.session_id)
        if s is None or not s.email:
            raise HTTPException(422, detail={"code": "no_email", "message": "No work email to verify."})
        if s.email_verified:
            return
        sent_at = s.email_code_expires - EMAIL_CODE_TTL if s.email_code_expires else None
        if sent_at is not None and now() - sent_at < EMAIL_RESEND_AFTER:
            raise HTTPException(429, detail={"code": "too_soon", "message": "Wait a minute before asking again."})
        s, code = _new_email_code(r.session_id, s)
        store.recruiter_sessions[r.session_id] = s
    intros.send_later("send_login_code", s.email, code, r.company)


@router.post("/recruiter/logout", status_code=204)
def logout(r: Recruiter = Depends(current)):
    store.recruiter_sessions.pop(r.session_id, None)


@router.get("/recruiter/inbox")
def inbox(r: Recruiter = Depends(current)):
    ix = _index(r.slug)
    mine = [(i, sid) for iid in ix.intro_ids if (i := store.intros.get(iid)) and (sid := _stand_in(i, r))]
    mine.sort(key=lambda x: x[0].created_at)
    all_stands = set(events.stand_ids(events.get(r.slug)))        # another company's stand is not a candidate
    talked = {b if a in r.stands else a for a, b in ix.pairs
              if (a in r.stands) != (b in r.stands) and not (a in all_stands and b in all_stands)}
    return {"company": r.company, "name": r.name, "email_status": r.email_status, "event": {"id": r.slug, "name": events.get(r.slug).event.name},
            "stands": [{"id": s, "name": _stand_name(s)} for s in r.stands],
            "candidates_talked": len(talked), "requests": [_row(i, sid, ix.matches.get(i.match_id)) for i, sid in mine],
            "freed_slots": _freed(r)}


def _act(iid: str, r: Recruiter, fn) -> dict:
    _, sid = _own_intro(iid, r)
    try:
        i = fn(sid)
        return _row(i, sid, intros.find_match(i.match_id))
    except IntroError as e:
        raise HTTPException(e.http_status, detail={"code": e.code, "message": e.message})


@router.post("/recruiter/intros/{iid}/accept")
def accept(iid: str, r: Recruiter = Depends(current)):
    return _act(iid, r, lambda sid: intros.accept(iid, sid, name=r.name, email=r.email))


@router.post("/recruiter/intros/{iid}/decline")
def decline(iid: str, r: Recruiter = Depends(current)):
    return _act(iid, r, lambda sid: intros.decline(iid, sid, name=r.name))


class MeetingBody(BaseModel):
    at: datetime
    place: str = Field(max_length=500)


@router.post("/recruiter/intros/{iid}/meeting")
def propose(iid: str, body: MeetingBody, r: Recruiter = Depends(current)):
    return _act(iid, r, lambda sid: intros.propose_meeting(iid, sid, body.at, body.place, name=r.name, email=r.email))


class ConfirmBody(BaseModel):
    at: datetime | None = None                       # the time on screen; a different current time answers 409


@router.post("/recruiter/intros/{iid}/meeting/confirm")
def confirm(iid: str, body: ConfirmBody, r: Recruiter = Depends(current)):
    return _act(iid, r, lambda sid: intros.confirm_meeting(iid, sid, body.at, name=r.name, email=r.email))


@router.post("/recruiter/intros/{iid}/meeting/cancel")
def cancel(iid: str, r: Recruiter = Depends(current)):
    """"We can't make it": the slot is free again. Cancelling is final: nobody proposes another time on it (#309, captain)."""
    return _act(iid, r, lambda sid: intros.cancel_meeting(iid, sid, email=r.email))


# ---- organiser ------------------------------------------------------------------------------------------------------

codes = APIRouter(prefix="/admin/events/{slug}/recruiter-codes", dependencies=[Depends(admin_mod.require_admin)],
                  include_in_schema=admin_mod.admin.include_in_schema)


class CompanyBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    company: str = Field(min_length=1, max_length=80)


@codes.get("")
def list_codes(slug: str):
    out = []
    for company, sids in companies(events.get(slug)).items():
        ids = _codes_of(slug, company)
        team = [s.name for s in store.recruiter_sessions.values() if s.code_id in ids and not _expired(s)]
        out.append({"company": company, "stands": [_stand_name(s) for s in sids], "has_code": bool(ids),
                    "team": sorted(set(team), key=str.casefold)})
    return out


@codes.post("", status_code=201)
def create_code(slug: str, body: CompanyBody):
    known = next((c for c in companies(events.get(slug)) if c.casefold() == body.company.strip().casefold()), None)
    if known is None:
        raise HTTPException(422, detail={"code": "no_stand", "message": "No stand of this event has that company."})
    return {"company": known, "code": new_code(slug, known)}


@codes.delete("", status_code=204)
def stop_code(slug: str, company: str = Query(max_length=80)):
    events.get(slug)
    with _lock:
        for code_id in _codes_of(slug, company.strip()):
            _drop_code(code_id)


router.include_router(codes)
