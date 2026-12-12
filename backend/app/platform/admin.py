"""Part 4. Event admin (backend/docs/events-admin-plan.md, PR 3): /admin/events and the public /events/{slug}/stats.

Admin routes need ADMIN_TOKEN in the environment and `Authorization: Bearer <token>`. With no ADMIN_TOKEN every
/admin/* route answers 404, as if it did not exist. The token is compared with secrets.compare_digest and is never
read from the URL, returned, or logged. The stats route is public and answers numbers only: no names, ids or texts.
"""
from __future__ import annotations

import logging
import os
import secrets
import threading
import time
from typing import Literal

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.contracts import DEFAULT_EVENT, now
from app.platform import events
from app.platform.models import EventRecord, StandInfo
from app.platform.store import store

logger = logging.getLogger(__name__)
MAX_STANDS = 30
CACHE_TTL = 3.0                     # seconds a counters answer is reused: the projected screen polls every 5 s
_cache: dict[str, tuple[float, dict]] = {}
_cache_lock = threading.Lock()
_company_cache: dict[str, tuple[float, list[dict]]] = {}
MAX_COMPANIES = 6                    # rows the projector board fits
if os.getenv("ADMIN_TOKEN") and len(os.getenv("ADMIN_TOKEN", "")) < 32:
    logger.warning("ADMIN_TOKEN is shorter than 32 characters: use a long random one")


def is_admin(authorization: str | None) -> bool:
    """True when the header is `Bearer <ADMIN_TOKEN>` and an admin token is set."""
    expected = os.getenv("ADMIN_TOKEN", "")
    scheme, _, token = (authorization or "").partition(" ")
    return bool(expected) and scheme.lower() == "bearer" and secrets.compare_digest(token.strip().encode(), expected.encode())


def require_admin(authorization: str | None = Header(None)) -> None:
    expected = os.getenv("ADMIN_TOKEN", "")
    if not expected:
        raise HTTPException(404, "Not Found")
    scheme, _, token = (authorization or "").partition(" ")
    if scheme.lower() != "bearer" or not secrets.compare_digest(token.strip().encode(), expected.encode()):
        raise HTTPException(401, "invalid admin token", headers={"WWW-Authenticate": "Bearer"})


router = APIRouter()
admin = APIRouter(prefix="/admin", dependencies=[Depends(require_admin)],
                  include_in_schema=bool(os.getenv("ADMIN_TOKEN")))   # no token: not even in /docs


# ---- numbers --------------------------------------------------------------------------------------------------------

def _conversations(slug: str) -> dict[frozenset, tuple[str, str, bool]]:
    """unordered pair -> (a, b, is_match) for every run whose runner is in this event. A pair that ran from both
    sides counts once; it is a match if either run said so."""
    out: dict[frozenset, tuple[str, str, bool]] = {}
    for runner, results in list(store.results.items()):
        if events.event_of(runner) != slug:
            continue
        for m in results:
            key = frozenset((m.a_id, m.b_id))
            old = out.get(key)
            out[key] = (m.a_id, m.b_id, m.is_match or bool(old and old[2]))
    return out


def _intro_event(i) -> str:
    """An intro belongs to the event of its live side; two fictional people are in the default event."""
    for pid in (i.from_id, i.to_id):
        p = store.people.get(pid)
        if p is not None and p.source == "live":
            return events.event_of(pid)
    return DEFAULT_EVENT.id


def _double_yes(slug: str) -> list:
    """Intros both people said yes to. A meeting the agents booked counts once the person confirmed it (C10, #309 review):
    until then only the agents agreed."""
    from app.platform.models import is_double_yes
    return [i for i in list(store.intros.values()) if is_double_yes(i) and _intro_event(i) == slug]


def counts(rec: EventRecord) -> dict:
    """Counters of one event, reused for CACHE_TTL seconds (a room of screens polling must not rescan the store)."""
    slug = rec.event.id
    t = time.monotonic()
    with _cache_lock:
        hit = _cache.get(slug)
        if hit and t - hit[0] < CACHE_TTL:
            return dict(hit[1])
    fresh = _counts(rec)
    with _cache_lock:
        _cache[slug] = (t, fresh)
    return dict(fresh)


def _counts(rec: EventRecord) -> dict:
    slug = rec.event.id
    people_ = events.members(slug)
    convs = _conversations(slug)
    yes = _double_yes(slug)
    return {"attendees": len(people_), "attendees_live": sum(1 for p in people_ if p.source == "live"),
            "stands": len(events.stand_ids(rec)),
            "runs": sum(1 for r in list(store.results) if events.event_of(r) == slug),
            "conversations": len(convs), "matches": sum(1 for c in convs.values() if c[2]),
            "double_yes": len(yes), "meetings": sum(1 for i in yes if i.meeting is not None and i.meeting.status != "cancelled")}


def stand_counts(rec: EventRecord) -> list[dict]:
    slug = rec.event.id
    convs = _conversations(slug)
    yes = _double_yes(slug)
    out = []
    for sid in events.stand_ids(rec):
        info = rec.stand_info.get(sid)
        mine = [c for c in convs.values() if sid in (c[0], c[1])]
        out.append({"person_id": sid, "name": store.people[sid].display_name, "conversations": len(mine),
                    "matches": sum(1 for c in mine if c[2]),
                    "double_yes": sum(1 for i in yes if sid in (i.from_id, i.to_id)),
                    "company": info.company if info else "", "in_nova": bool(info and info.in_nova),
                    "role": info.role if info else ""})
    return out


def _admin_view(rec: EventRecord) -> dict:
    return {**events.public(rec), "kind": rec.kind, "seeded": rec.seeded, "created_at": rec.created_at,
            "stands": events.stand_ids(rec), "counts": counts(rec)}


# ---- public ---------------------------------------------------------------------------------------------------------

@router.get("/events/{slug}/stats")
def event_stats(slug: str):
    """Counts only, for the projected screen."""
    return counts(events.get(slug))


def company_counts(rec: EventRecord) -> list[dict]:
    """F3 (#285): per company with a stand, how many candidates its agents talked to, matches (pairs with one of its
    agents), double yes and meetings. Numbers and the organiser's company names only: a stand without a company set
    is left out, so no person's name can show here. Other stands never count as candidates. At most MAX_COMPANIES,
    the busiest first, so the projector never cuts a row."""
    slug = rec.event.id
    t = time.monotonic()
    with _cache_lock:
        hit = _company_cache.get(slug)
        if hit and t - hit[0] < CACHE_TTL:
            return [dict(r) for r in hit[1]]
    convs = _conversations(slug)
    yes = _double_yes(slug)
    all_stands = set(events.stand_ids(rec))
    groups: dict[str, set[str]] = {}
    for sid in all_stands:
        info = rec.stand_info.get(sid)
        company = (info.company or "").strip() if info else ""
        if company:
            groups.setdefault(company, set()).add(sid)
    out = []
    for company, sids in groups.items():
        mine = [c for c in convs.values() if (c[0] in sids or c[1] in sids) and not (c[0] in all_stands and c[1] in all_stands)]
        candidates = {c[1] if c[0] in sids else c[0] for c in mine}
        theirs = [i for i in yes if (i.from_id in sids or i.to_id in sids)
                  and not (i.from_id in all_stands and i.to_id in all_stands)]
        out.append({"company": company, "agents": len(sids), "candidates": len(candidates),
                    "matches": sum(1 for c in mine if c[2]), "double_yes": len(theirs),
                    "meetings": sum(1 for i in theirs if i.meeting is not None and i.meeting.status != "cancelled")})
    out.sort(key=lambda r: (-r["candidates"], r["company"]))
    out = out[:MAX_COMPANIES]
    with _cache_lock:
        _company_cache[slug] = (t, out)
    return [dict(r) for r in out]


@router.get("/events/{slug}/companies")
def event_companies(slug: str):
    """Per company counts for the projected screen (F3)."""
    return company_counts(events.get(slug))


# ---- admin ----------------------------------------------------------------------------------------------------------

class NewEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    slug: str
    name: str = Field(min_length=1, max_length=120)
    city: str = Field(default=DEFAULT_EVENT.city, max_length=120)
    starts: str = Field(default=DEFAULT_EVENT.starts, max_length=40)
    ends: str = Field(default=DEFAULT_EVENT.ends, max_length=40)
    theme: str = Field(default=DEFAULT_EVENT.theme, max_length=200)
    kind: Literal["test", "demo"] = "demo"


class EventPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    join_open: bool | None = None
    name: str | None = Field(default=None, min_length=1, max_length=120)
    stands: list[str] | None = Field(default=None, max_length=MAX_STANDS)
    stand_info: dict[str, StandInfo] | None = Field(default=None, max_length=MAX_STANDS)  # per stand: company, in Nova


@admin.get("/events")
def list_events():
    return [_admin_view(r) for r in list(store.events.values())]


@admin.post("/events", status_code=201)
def create_event(body: NewEvent):
    if not events.valid_slug(body.slug):
        raise HTTPException(422, "slug: 3 to 40 characters, a-z, 0-9 and dashes, not at the ends")
    if body.slug in store.events or body.slug == DEFAULT_EVENT.id:
        raise HTTPException(409, detail={"code": "event_exists", "message": "An event with that slug exists."})
    ev = DEFAULT_EVENT.model_copy(update={"id": body.slug, "name": body.name.strip(), "city": body.city,
                                          "starts": body.starts, "ends": body.ends, "theme": body.theme})
    rec = EventRecord(event=ev, kind=body.kind, seeded=body.kind != "test", created_at=now())
    store.events[body.slug] = rec
    return _admin_view(rec)


@admin.patch("/events/{slug}")
def patch_event(slug: str, body: EventPatch):
    rec = events.get(slug)
    upd: dict = {}
    if body.join_open is not None:
        upd["join_open"] = body.join_open
    if body.name is not None:
        upd["event"] = rec.event.model_copy(update={"name": body.name.strip()})
    if body.stands is not None:
        ids = list(dict.fromkeys(body.stands))
        for sid in ids:
            p = store.people.get(sid)
            if p is None or not events.in_event(p, rec):
                raise HTTPException(422, detail={"code": "not_in_event", "message": "A stand must be a person in this event."})
        upd["stands"] = ids
    if body.stand_info is not None:
        listed = set(upd["stands"]) if "stands" in upd else set(events.stand_ids(rec))   # also the suggested stands
        if any(pid not in listed for pid in body.stand_info):
            raise HTTPException(422, detail={"code": "not_a_stand", "message": "Stand info is only for people marked as stands."})
        merged = dict(rec.stand_info)                   # stands the body leaves out keep their info
        for pid, i in body.stand_info.items():        # field by field: what the body leaves out keeps its saved value
            old = rec.stand_info.get(pid) or StandInfo()
            sent = i.model_fields_set
            merged[pid] = StandInfo(company=(i.company if "company" in sent else old.company).strip(),
                                    in_nova=i.in_nova if "in_nova" in sent else old.in_nova,
                                    photo=i.photo if "photo" in sent else old.photo,
                                    title=" ".join((i.title if "title" in sent else old.title).split()),
                                    role=i.role if "role" in sent else old.role)
        upd["stand_info"] = merged
    if "stands" in upd or "stand_info" in upd:            # no stale photo or title for someone who is no longer a stand
        keep = set(upd["stands"]) if "stands" in upd else set(events.stand_ids(rec))
        upd["stand_info"] = {k: v for k, v in upd.get("stand_info", rec.stand_info).items() if k in keep}
    rec = rec.model_copy(update=upd)
    store.events[slug] = rec
    return _admin_view(rec)


@admin.get("/events/{slug}/stands")
def event_stands(slug: str):
    return stand_counts(events.get(slug))


@admin.delete("/profiles/{pid}", status_code=204)
def remove_profile(pid: str):
    """F2 (#284): the organiser removes a live profile (a test sign-up, or one that should not be on the list), with the
    same full erase as the owner's Delete. Seeded and demo attendees have no owner and are refused (409): they belong to
    the dataset, not to the room. 404 for an unknown id."""
    from app.platform import auth, erase              # here: erase pulls in modules that import this one
    if pid not in store.people and not auth.has_owner(pid):
        raise HTTPException(404, "not found")
    if not auth.has_owner(pid):
        raise HTTPException(409, {"code": "not_live", "message": "Only profiles made by someone at the event can be removed."})
    try:
        erase.erase_profile(pid)
    except Exception:
        logger.exception("admin remove %s failed", pid)
        raise HTTPException(500, "could not delete everything, try again")


router.include_router(admin)
