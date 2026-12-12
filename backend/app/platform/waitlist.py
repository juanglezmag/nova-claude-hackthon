"""Part 4. Meetings v2: the waitlist of a company's stands.

When a CANDIDATE cancels a CONFIRMED meeting with a company stand, the freed place is offered to one waitlisted candidate
at a time for OFFER_TTL (a SlotOffer). The candidate claims one of the offered slots, declines, or lets it expire;
decline and expiry pass the place to the next candidate, and `skipped` keeps who was already offered. A recruiter
cancelling, a meeting that was only proposed, or a meeting between two candidates never starts a waitlist. One cancelled
meeting starts at most one chain (an offer with `freed_from` = its intro is the mark), and a chain offers to at most
MAX_CHAIN candidates.

Waitlist: live candidates (an owner, an email, not a stand, not erased, in the event) with an `is_match=True` result
against a stand of the company. Real matches only. Left out: the canceller, anyone the one-meeting-per-company rule
already covers (`intros._company_intro`: any intro with the company, even a declined or cancelled one), anyone already
offered this place. Order: score (high first), then the earliest result.

The offered place is the company's stand place (`intros.stand_place`: "Stand N · Company", #309 captain), never a table:
one meeting per stand and slot, whichever agent of the company it is with, and a plain "Stand N" holds its slot too.
Cancelling is final (a cancelled meeting is never reopened), so the freed place only goes to the waitlist. Everything that reads or writes meetings, offers and intros
here runs under `intros._lock` (the only lock; it is re-entrant), so two claims on one slot cannot both win. Emails
leave the request path (`intros.send_later`).
"""
from __future__ import annotations

import logging
import uuid
from datetime import datetime, timedelta, timezone

from app.contracts import MatchResult
from app.platform import admin, auth, company_route, events, intros, recruiters, tombstone
from app.platform.models import Intro, IntroError, Meeting, SlotOffer
from app.platform.store import store

logger = logging.getLogger(__name__)

OFFER_TTL = timedelta(minutes=15)
HORIZON = timedelta(hours=3)
MARGIN = timedelta(minutes=5)
MAX_EXTRA = 5                               # slots offered besides the freed one
MAX_CHAIN = 5                               # candidates offered one freed place, at most


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _live(m: Meeting | None) -> bool:
    return m is not None and m.status != "cancelled"


def _live_meetings(*pids: str) -> list[Meeting]:
    return [i.meeting for i in list(store.intros.values())
            if _live(i.meeting) and (set(pids) & {i.from_id, i.to_id})]


def _company(slug: str, stand_id: str) -> tuple[str, list[str]]:
    """(the company's name as shown, its stand ids) by the organiser's StandInfo, never the stand's own text."""
    rec = events.record(slug)
    if rec is None:
        return "", [stand_id]
    key = company_route.company_of(rec, stand_id)
    stands = [s for s in events.stand_ids(rec) if company_route.company_of(rec, s) == key] or [stand_id]
    p = store.people.get(stand_id)
    return company_route.company_name(rec, stand_id) or (p.display_name if p else "") or "Stand", stands


def _stand_side(i: Intro, by: str) -> tuple[str, str] | None:
    """(event slug, stand id) when `by` is a candidate and the other side of the intro is a stand; else None."""
    other = i.to_id if by == i.from_id else i.from_id
    if by not in (i.from_id, i.to_id) or intros.is_stand(by) or not intros.is_stand(other):
        return None
    return admin._intro_event(i), other


def ranked(slug: str, stands: list[str], canceller: str, skipped: list[str]) -> list[tuple[str, MatchResult]]:
    """The waitlist, best first, as (candidate id, the match result that put them there). Real matches only."""
    rec = events.record(slug)
    if rec is None or not stands:
        return []
    all_stands = set(events.stand_ids(rec))
    mine = set(stands)
    best: dict[str, tuple[tuple, MatchResult]] = {}
    n = 0
    for results in list(store.results.values()):
        for m in results:
            n += 1
            if not m.is_match or (m.a_id in mine) == (m.b_id in mine):
                continue
            cand = m.b_id if m.a_id in mine else m.a_id
            key = (-m.score, n)
            if cand not in best or key < best[cand][0]:
                best[cand] = (key, m)
    out = []
    with intros._lock:
        for cand, (_key, m) in sorted(best.items(), key=lambda kv: kv[1][0]):
            p = store.people.get(cand)
            if (p is None or cand in all_stands or cand == canceller or cand in skipped or tombstone.is_erased(cand)
                    or not auth.has_owner(cand) or events.event_of(cand) != slug
                    or not (p.email or "").strip()):       # no address: the offer would sit unseen for 15 minutes
                continue
            if intros._company_intro(cand, stands[0]) is not None:     # one meeting per person and company
                continue
            out.append((cand, m))
    return out


def _target(cand: str, o: SlotOffer) -> tuple[str, MatchResult] | None:
    """The stand `cand` would meet and the real match behind it: the freed stand first, else another stand of the company."""
    _, stands = _company(o.slug, o.stand_id)
    best: dict[str, MatchResult] = {}
    for results in list(store.results.values()):
        for m in results:
            if not m.is_match or cand not in (m.a_id, m.b_id):
                continue
            other = m.b_id if m.a_id == cand else m.a_id
            if other in stands and not events.apart(cand, other) and (other not in best or m.score > best[other].score):
                best[other] = m
    if not best:
        return None
    sid = o.stand_id if o.stand_id in best else max(best, key=lambda s: best[s].score)
    return sid, best[sid]


def _offer_next(template: SlotOffer, now: datetime, chain: list[str]) -> SlotOffer | None:
    """Offer the place of `template` to the best waitlisted candidate not in `chain`; None (logged) when nobody is left."""
    with intros._lock:
        made = sum(1 for o in store.slot_offers.values() if o.freed_from == template.freed_from)
        if made >= MAX_CHAIN:
            logger.info("waitlist: chain of intro %s is full", template.freed_from)
            return None
        if now >= template.at:                          # the meeting time has come: nothing to offer any more
            return None
        _, stands = _company(template.slug, template.stand_id)
        freed = store.intros.get(template.freed_from)
        canceller = freed.meeting.cancelled_by if freed and freed.meeting else ""
        chain = list(chain)
        for cand, _m in ranked(template.slug, stands, canceller, chain):
            offer = SlotOffer(id=uuid.uuid4().hex, slug=template.slug, company=template.company,
                              stand_id=template.stand_id, candidate_id=cand, at=template.at, place=template.place,
                              status="open", created_at=now, expires_at=now + OFFER_TTL, freed_from=template.freed_from,
                              skipped=list(chain))
            if not slots(offer, now):                   # the candidate cannot make it and nothing else is free
                chain.append(cand)
                continue
            store.slot_offers[offer.id] = offer
            intros.send_later("send_spot_offer", offer)
            return offer
    logger.info("waitlist: nobody to offer the freed place of intro %s", template.freed_from)
    return None


def on_cancel(intro: Intro, by: str, freed: Meeting, now: datetime | None = None) -> SlotOffer | None:
    """After a cancel of a CONFIRMED meeting (`freed`): starts the waitlist when a candidate freed a place at a company
    stand, once per cancelled meeting."""
    side = _stand_side(intro, by)
    if side is None:
        return None
    slug, sid = side
    now = now or _now()
    with intros._lock:
        if any(o.freed_from == intro.id for o in store.slot_offers.values()):
            return None                                 # this intro already had its chain (cancel, propose, cancel...)
        name, _ = _company(slug, sid)
        template = SlotOffer(id="", slug=slug, company=name, stand_id=sid, candidate_id="", at=freed.at,
                             place=freed.place, status="open", created_at=now, expires_at=now, freed_from=intro.id)
        return _offer_next(template, now, [])


def _pass_on(offer: SlotOffer, status: str, now: datetime) -> SlotOffer | None:
    """Close `offer` (declined or expired) and offer the same place to the next candidate."""
    store.slot_offers[offer.id] = offer.model_copy(update={"status": status})
    return _offer_next(offer, now, [*offer.skipped, offer.candidate_id])


def expire_due(now: datetime) -> int:
    """Open offers past their time become expired and pass on. Returns how many expired."""
    n = 0
    for o in list(store.slot_offers.values()):
        with intros._lock:
            cur = store.slot_offers.get(o.id)
            if cur is None or cur.status != "open" or now < cur.expires_at:
                continue
            _pass_on(cur, "expired", now)
            n += 1
    return n


# ---- slots -----------------------------------------------------------------------------------------------------------

def _close(a: datetime, b: datetime, gap: timedelta) -> bool:
    return abs(a - b) < gap


def slots(offer: SlotOffer, now: datetime) -> list[dict]:
    """The choices for the offered candidate, all at the company's stand place (`intros.stand_place`): the freed time
    first (if still free), then up to MAX_EXTRA free ones in the next HORIZON. Free, by the base's booking rules
    (intros._agents_meeting): the stand holds one meeting per slot (any live meeting at the same stand number whose 15
    minutes overlap, whichever agent it is with and however its place was labelled), none of the stand's own agents
    within 15 minutes, none of the candidate within 30 minutes. No stand place (event unreadable): no slots."""
    target = _target(offer.candidate_id, offer)
    if target is None:
        return []
    place = intros.stand_place(target[0])
    if place is None:
        return []
    no = intros._stand_no(place)
    with intros._lock:
        stand_m = _live_meetings(offer.stand_id, target[0])
        cand_m = _live_meetings(offer.candidate_id)
        held = [i.meeting.at for i in list(store.intros.values())
                if _live(i.meeting) and admin._intro_event(i) == offer.slug and intros._stand_no(i.meeting.place) == no]
    person_gap = intros.BOOK_SLOT * intros.BOOK_GAP_SLOTS

    def free(at: datetime) -> bool:
        return not (at <= now or any(_close(m.at, at, intros.BOOK_SLOT) for m in stand_m)
                    or any(_close(m.at, at, person_gap) for m in cand_m)
                    or any(_close(ha, at, intros.BOOK_SLOT) for ha in held))

    out: list[dict] = []
    if free(offer.at):
        out.append({"at": offer.at, "place": place})
    step = int(intros.BOOK_SLOT.total_seconds())
    first = (int((now + MARGIN).timestamp()) // step + 1) * step
    at = datetime.fromtimestamp(first, timezone.utc)
    while at <= now + HORIZON and len(out) < 1 + MAX_EXTRA:
        if at != offer.at and free(at):
            out.append({"at": at, "place": place})
        at += intros.BOOK_SLOT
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
    stand = store.people.get(o.stand_id)
    from app.platform import mcp_server
    return {"id": o.id, "company": o.company, "stand_name": (mcp_server.public_line(stand.display_name, mcp_server.MAX_NAME)
                                                              if stand else "") or "Stand",
            "at": o.at, "place": o.place, "status": status, "expires_at": o.expires_at,
            "slots": slots(o, now) if status == "open" else []}


def decline(oid: str, by: str, now: datetime | None = None) -> None:
    now = now or _now()
    with intros._lock:
        o = _offer_for(oid, by)
        if o.status != "open":
            return                                                      # declining twice, or after it ended, is fine
        _pass_on(o, "expired" if now >= o.expires_at else "declined", now)


def claim(oid: str, by: str, at: datetime, place: str, now: datetime | None = None) -> Intro:
    """The candidate takes one of the offered slots. All of it under the intros lock: the offer, the erase state of both
    sides, the slot (still free), the one-meeting-per-company rule. A company with a live recruiter code gets a PROPOSED
    meeting its team confirms in the inbox (not a double yes until then); any other company's time is confirmed, since it
    already gave that time. Then the double yes goes through intros._signal_yes / _notify_match like every other booking."""
    now = now or _now()
    place = " ".join((place or "").split())
    if at.tzinfo is None:
        raise IntroError("bad_time", "The time needs a timezone.", 422)
    at = at.astimezone(timezone.utc)
    with intros._lock:
        o = _offer_for(oid, by)
        if o.status == "open" and now >= o.expires_at:
            _pass_on(o, "expired", now)
            raise IntroError("offer_expired", "This offer is over.", 409)
        if o.status != "open":
            raise IntroError("offer_expired", "This offer is over.", 409)
        target = _target(by, o)
        if (target is None or any(tombstone.is_erased(x) for x in (by, o.stand_id, target[0]))
                or by not in store.people or target[0] not in store.people):
            raise IntroError("not_found", "Offer not found.", 404)
        stand, m = target
        if not any(s["at"] == at and s["place"] == place for s in slots(o, now)):
            raise IntroError("slot_taken", "That time is no longer free. Pick another one.", 409)
        if intros._company_intro(by, stand) is not None:
            raise IntroError("not_available", "You already have a meeting or an answer from this company.", 409)
        team = recruiters.answers(stand, by)
        if team and intros._proposed_received(stand) >= intros._cap(stand, by):
            raise IntroError("cap_reached", "This company has too many meetings to confirm. Try again later.", 409,
                             limit=intros._cap(stand, by))
        old = store.intros.get(o.freed_from)
        meeting = Meeting(at=at, place=place, proposed_by=by if team else stand, updated_at=now,
                          status="proposed" if team else "confirmed", by_agents=team)
        intro = Intro(id=uuid.uuid4().hex, match_id=m.conversation_id, a_id=m.a_id, b_id=m.b_id, score=m.score,
                      first_question=m.verdict.first_question, from_id=by, to_id=stand, status="accepted",
                      created_at=now, decided_at=now, meeting=meeting,
                      answered_by="" if team or old is None else old.answered_by,
                      recruiter_email="" if team or old is None else old.recruiter_email)
        store.intros[intro.id] = intro
        store.slot_offers[oid] = o.model_copy(update={"status": "claimed"})
    intros._signal_yes(by, intro.id)                   # a no-op while the team has not confirmed (is_double_yes)
    if not team:
        intros._notify_match(intro.id)
    return store.intros.get(intro.id, intro)
