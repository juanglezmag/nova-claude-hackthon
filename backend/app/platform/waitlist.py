"""Part 4. Meetings v2: the waitlist of a company's stands.

When a candidate cancels a meeting with a company stand, the freed spot is offered to one waitlisted candidate at a time
for OFFER_TTL (a SlotOffer). The candidate claims one of the offered slots, declines, or lets it expire; decline and
expiry pass the spot to the next candidate, and `skipped` keeps the chain of who was already offered. A recruiter
cancelling, or a meeting between two candidates, never starts a waitlist.

Waitlist: every live candidate (has an owner, not a stand, not erased, in the event) with a MatchResult against any stand
of the company. Left out: the canceller, anyone with a live meeting with the company, any declined pair, anyone already
offered this spot. Order: is_match first, then score (high first), then the earliest result.
Lock order: waitlist._lock, then intros._lock. Nothing here holds a lock while it sends an email.
"""
from __future__ import annotations

import logging
import math
import threading
import uuid
from datetime import datetime, timedelta, timezone

from app.contracts import MatchResult
from app.platform import admin, auth, events, intros, recruiters, tombstone
from app.platform.models import Intro, IntroError, Meeting, SlotOffer
from app.platform.store import store

logger = logging.getLogger(__name__)

OFFER_TTL = timedelta(minutes=15)
SLOT = timedelta(minutes=15)
GAP = timedelta(minutes=30)                 # a person keeps this much time between two meetings
HORIZON = timedelta(hours=3)
MARGIN = timedelta(minutes=5)
MAX_EXTRA = 5
_lock = threading.RLock()


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _live(m: Meeting | None) -> bool:
    return m is not None and m.status != "cancelled"


def _live_meetings(pid: str) -> list[Meeting]:
    return [i.meeting for i in list(store.intros.values())
            if i.status == "accepted" and pid in (i.from_id, i.to_id) and _live(i.meeting)]


def _stand_side(i: Intro, by: str) -> tuple[str, str] | None:
    """(event slug, stand id) when `by` is a candidate and the other side of the intro is a stand; else None."""
    other = i.to_id if by == i.from_id else i.from_id
    slug = admin._intro_event(i)
    rec = events.record(slug)
    if rec is None:
        return None
    stands = events.stand_ids(rec)
    return (slug, other) if other in stands and by not in stands else None


def _company(slug: str, stand_id: str) -> tuple[str, list[str]]:
    rec = events.record(slug)
    name = recruiters.company_of(rec, stand_id) if rec else ""
    return name, (recruiters._stands_of(slug, name) if name else []) or [stand_id]


def ranked(slug: str, stands: list[str], canceller: str, skipped: list[str]) -> list[tuple[str, MatchResult]]:
    """The waitlist, best first, as (candidate id, the match result that put them there)."""
    rec = events.record(slug)
    if rec is None:
        return []
    all_stands = set(events.stand_ids(rec))
    mine = set(stands)
    best: dict[str, tuple[tuple, MatchResult]] = {}
    n = 0
    for results in list(store.results.values()):
        for m in results:
            n += 1
            if (m.a_id in mine) == (m.b_id in mine):
                continue
            cand = m.b_id if m.a_id in mine else m.a_id
            key = (0 if m.is_match else 1, -m.score, n)
            if cand not in best or key < best[cand][0]:
                best[cand] = (key, m)
    out = []
    for cand, (key, m) in sorted(best.items(), key=lambda kv: kv[1][0]):
        p = store.people.get(cand)
        if (p is None or cand in all_stands or cand == canceller or cand in skipped or tombstone.is_erased(cand)
                or not auth.has_owner(cand) or events.event_of(cand) != slug):
            continue
        out.append((cand, m))
    taken = set()
    for i in list(store.intros.values()):
        side = i.to_id if i.from_id in mine else i.from_id if i.to_id in mine else None
        if side is None:
            continue
        if i.status == "declined" or (i.status == "accepted" and _live(i.meeting)):
            taken.add(side)
    return [(c, m) for c, m in out if c not in taken]


def _offer_next(template: SlotOffer, now: datetime, chain: list[str]) -> SlotOffer | None:
    """Offer the spot of `template` to the best waitlisted candidate not in `chain`; None (logged) when nobody is left."""
    with _lock:
        _, stands = _company(template.slug, template.stand_id)
        freed = store.intros.get(template.freed_from)
        canceller = freed.meeting.cancelled_by if freed and freed.meeting else ""
        waiting = ranked(template.slug, stands, canceller, chain)
        for cand, _m in waiting:
            if now >= template.at:                      # the meeting time has come: nothing to offer any more
                break
            offer = SlotOffer(id=uuid.uuid4().hex, slug=template.slug, company=template.company, stand_id=template.stand_id,
                              candidate_id=cand, at=template.at, place=template.place, status="open", created_at=now,
                              expires_at=now + OFFER_TTL, freed_from=template.freed_from, skipped=list(chain))
            if not slots(offer, now):                   # the candidate cannot make it and nothing else is free
                chain = [*chain, cand]
                continue
            store.slot_offers[offer.id] = offer
            _send_offer(offer)
            return offer
    logger.info("waitlist: nobody to offer the freed spot of intro %s", template.freed_from)
    return None


def _send_offer(offer: SlotOffer) -> None:
    try:
        from app import people
        send = getattr(people, "send_spot_offer", None)
        if callable(send):
            send(offer)
    except Exception:
        logger.warning("spot offer email not sent for offer %s", offer.id, exc_info=True)


def on_cancel(intro: Intro, by: str, now: datetime | None = None) -> SlotOffer | None:
    """Called after a cancel. Starts the waitlist only when a candidate freed a spot at a company stand."""
    side = _stand_side(intro, by)
    m = intro.meeting
    if side is None or m is None:
        return None
    slug, sid = side
    now = now or _now()
    name, _ = _company(slug, sid)
    template = SlotOffer(id="", slug=slug, company=name or "", stand_id=sid, candidate_id="", at=m.at, place=m.place,
                         status="open", created_at=now, expires_at=now, freed_from=intro.id)
    return _offer_next(template, now, [])


def _pass_on(offer: SlotOffer, status: str, now: datetime) -> SlotOffer | None:
    """Close `offer` (declined or expired) and offer the same spot to the next candidate."""
    store.slot_offers[offer.id] = offer.model_copy(update={"status": status})
    return _offer_next(offer, now, [*offer.skipped, offer.candidate_id])


def expire_due(now: datetime) -> int:
    """Open offers past their time become expired and pass on. Returns how many expired."""
    n = 0
    for o in list(store.slot_offers.values()):
        with _lock:
            cur = store.slot_offers.get(o.id)
            if cur is None or cur.status != "open" or now < cur.expires_at:
                continue
            _pass_on(cur, "expired", now)
            n += 1
    return n


# ---- slots -----------------------------------------------------------------------------------------------------------

def _clash_stand(at: datetime, meetings: list[Meeting]) -> bool:
    return any(abs(m.at - at) < SLOT for m in meetings)


def _clash_person(at: datetime, meetings: list[Meeting]) -> bool:
    return any(abs(m.at - at) < GAP for m in meetings)


def slots(offer: SlotOffer, now: datetime) -> list[dict]:
    """The choices for the offered candidate: the freed spot first (if still free), then up to MAX_EXTRA free ones of that
    stand in the next HORIZON. Free: no live meeting of the stand in the same 15 minutes, none of the candidate within
    30 minutes, and the place not used at that time by any live meeting of the event."""
    from app.people.meeting import spots_for
    stand_m, cand_m = _live_meetings(offer.stand_id), _live_meetings(offer.candidate_id)
    rec = events.record(offer.slug)
    places = spots_for(rec.event if rec else None)
    used = {(i.meeting.place, i.meeting.at) for i in list(store.intros.values())
            if i.status == "accepted" and _live(i.meeting) and admin._intro_event(i) == offer.slug}

    def free(at: datetime, place: str) -> bool:
        return at > now and not _clash_stand(at, stand_m) and not _clash_person(at, cand_m) and (place, at) not in used

    out: list[dict] = []
    if free(offer.at, offer.place):
        out.append({"at": offer.at, "place": offer.place})
    step = SLOT.total_seconds()
    at = datetime.fromtimestamp(math.ceil((now + MARGIN).timestamp() / step) * step, timezone.utc)
    while at <= now + HORIZON and len(out) < 1 + MAX_EXTRA:
        if at != offer.at and not _clash_stand(at, stand_m) and not _clash_person(at, cand_m):
            place = next((p for p in places if (p, at) not in used), None)
            if place and free(at, place):
                out.append({"at": at, "place": place})
        at += SLOT
    return out


# ---- the candidate's side --------------------------------------------------------------------------------------------

def _offer_for(oid: str, by: str) -> SlotOffer:
    o = store.slot_offers.get(oid)
    if o is None or o.candidate_id != by:
        raise IntroError("not_found", "Offer not found.", 404)           # same answer whether it exists or not
    return o


def view(oid: str, by: str, now: datetime | None = None) -> dict:
    now = now or _now()
    o = _offer_for(oid, by)
    status = "expired" if o.status == "open" and now >= o.expires_at else o.status
    rec = events.record(o.slug)
    stand = store.people.get(o.stand_id)
    from app.platform import mcp_server
    return {"id": o.id, "company": o.company, "stand_name": (mcp_server.public_line(stand.display_name, mcp_server.MAX_NAME)
                                                              if stand else "") or "Stand",
            "at": o.at, "place": o.place, "status": status, "expires_at": o.expires_at,
            "slots": slots(o, now) if status == "open" and rec else []}


def decline(oid: str, by: str, now: datetime | None = None) -> None:
    now = now or _now()
    with _lock:
        o = _offer_for(oid, by)
        if o.status != "open":
            return                                                      # declining twice, or after it ended, is fine
        if now >= o.expires_at:
            _pass_on(o, "expired", now)
            return
        _pass_on(o, "declined", now)


def claim(oid: str, by: str, at: datetime, place: str, now: datetime | None = None) -> Intro:
    """The candidate takes one of the offered slots: an accepted intro with a confirmed meeting (the company already gave
    that time), keeping the recruiter's email of the cancelled intro."""
    now = now or _now()
    place = " ".join((place or "").split())
    if at.tzinfo is None:
        raise IntroError("bad_time", "The time needs a timezone.", 422)
    at = at.astimezone(timezone.utc)
    with _lock:
        o = _offer_for(oid, by)
        if o.status == "open" and now >= o.expires_at:
            _pass_on(o, "expired", now)
            o = store.slot_offers[oid]
        if o.status != "open":
            raise IntroError("offer_expired", "This offer is over.", 409)
        if not any(s["at"] == at and s["place"] == place for s in slots(o, now)):
            raise IntroError("slot_taken", "That time is no longer free. Pick another one.", 409)
        old = store.intros.get(o.freed_from)
        with intros._lock:
            pair = {by, o.stand_id}
            existing = next((i for i in store.intros.values() if {i.from_id, i.to_id} == pair), None)
            if existing is not None and (existing.status == "declined" or (existing.status == "accepted" and _live(existing.meeting))):
                raise IntroError("not_available", "You already have a meeting or an answer from this company.", 409)
            meeting = Meeting(at=at, place=place, proposed_by=o.stand_id, status="confirmed", updated_at=now)
            email = old.recruiter_email if old else ""
            answered = old.answered_by if old else ""
            if existing is not None:
                intro = existing.model_copy(update={"status": "accepted", "decided_at": now, "meeting": meeting,
                                                    "recruiter_email": email, "answered_by": answered or existing.answered_by})
            else:
                m = _best_match(by, o.stand_id)
                if m is None:
                    raise IntroError("not_found", "Offer not found.", 404)
                intro = Intro(id=uuid.uuid4().hex, match_id=m.conversation_id, a_id=m.a_id, b_id=m.b_id, score=m.score,
                              first_question=m.verdict.first_question, from_id=by, to_id=o.stand_id, status="accepted",
                              created_at=now, decided_at=now, answered_by=answered, meeting=meeting, recruiter_email=email)
            store.intros[intro.id] = intro
        store.slot_offers[oid] = o.model_copy(update={"status": "claimed"})
    try:
        intros._double_yes(by, intro.id)
    except Exception:
        logger.warning("double-yes hooks failed after a claim on intro %s", intro.id, exc_info=True)
    return intro


def _best_match(cand: str, stand: str) -> MatchResult | None:
    found = [m for rows in list(store.results.values()) for m in rows if {m.a_id, m.b_id} == {cand, stand}]
    return min(found, key=lambda m: (0 if m.is_match else 1, -m.score), default=None)
