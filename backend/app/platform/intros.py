"""Part 4. Double-yes introductions. Requester says yes by asking, the other side by accepting.

Match id = MatchResult.conversation_id. Cap: at most MAX_PENDING pending requests received per person
(MAX_PENDING_STAND at a stand whose company has a live recruiter code: a team answers it).
A decline is final in v1: the pair cannot request again. A crossed request (the other side already asked
this person) is treated as the double yes and accepts the existing intro.
accept and decline use the intro id and never look at store.results.

A recommendation alone never creates an introduction. A candidate can inspect a stand slot
without holding it. A staffed stand must confirm a request before any meeting is counted.
"""
from __future__ import annotations

import logging
import threading
import uuid
from datetime import datetime, timedelta, timezone
from typing import Literal
from zoneinfo import ZoneInfo

from app.contracts import MatchResult
from app.platform import auth, events, karumi, settings, tombstone
from app.platform.live import live
from app.platform.models import Intro, IntroError, Meeting, can_share, is_double_yes, simulated
from app.platform.store import store

__all__ = ["Intro", "IntroError", "MAX_PENDING", "find_match", "request", "accept", "decline", "for_person",
           "propose_meeting", "confirm_meeting", "cancel_meeting", "book", "book_matches", "book_stand", "is_stand"]

MAX_PENDING = 4
MAX_PENDING_STAND = 60
_lock = threading.RLock()                              # re-entrant: K1 updates prep fields under it


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _double_yes(pid: str, intro_id: str | None = None) -> None:
    """An intro became accepted. The match email waits for the confirmed meeting (`_notify_match`, C10)."""
    if events.on_room_screen(pid):                     # the room screen counts the default event only
        live.double_yes(intro_id)
    if intro_id:
        try:
            karumi.prepare_soon(intro_id)             # K1: a Karumi stand's agent answers before the meeting
        except Exception:                             # never breaks the double yes it follows
            logging.getLogger(__name__).warning("karumi prep did not start", exc_info=True)


def _signal_yes(by: str, intro_id: str) -> None:
    """Announce a double yes once per intro, whichever path made it one (accept, a confirmed meeting, a crossed run)."""
    with _lock:
        i = store.intros.get(intro_id)
        if i is None or i.yes_signalled or not is_double_yes(i):
            return
        store.intros[intro_id] = i.model_copy(update={"yes_signalled": True})
    _double_yes(by, intro_id)


def _notify_match(intro_id: str) -> None:
    """D10 + C10: every meeting that becomes confirmed passes here (web, MCP, a run's booking), so the match email goes
    out from here, once both sides have a time and a place.
    Part 1's people.notify_match sends in its own thread; until it exists this does nothing. Never breaks the yes."""
    try:
        from app import people
        notify = getattr(people, "notify_match", None)
        with _lock:                                   # once per intro: a cancel and re-book, or a changed time, never resends
            intro = store.intros.get(intro_id)
            if intro is None or not can_share(intro) or intro.match_email_sent or not callable(notify):
                return
            intro = intro.model_copy(update={"match_email_sent": True})
            store.intros[intro_id] = intro
        notify(intro)
    except Exception:
        logging.getLogger(__name__).warning("match email not started for intro %s", intro_id, exc_info=True)


def find_match(match_id: str) -> MatchResult | None:
    for results in list(store.results.values()):
        for m in results:
            if m.conversation_id == match_id:
                return m
    return None


def _pending_received(to_id: str) -> int:
    return sum(1 for i in store.intros.values() if i.to_id == to_id and i.status == "requested")


def _cap(to_id: str, by: str) -> int:
    """A stand with a team signed up to answer takes more than a person: many candidates ask at once. Any other stand
    keeps the person's cap."""
    from app.platform import recruiters               # here: recruiters imports this module
    return MAX_PENDING_STAND if recruiters.answers(to_id, by) else MAX_PENDING


def _answers_alone(pid: str, other: str) -> bool:
    """True when nobody can sign in for `pid` (seeded or simulated), so their agent says yes at once (UNOWNED_ANSWER).
    A stand whose company has a recruiter code is answered by its team instead."""
    if is_stand(pid) or auth.has_owner(pid) or settings.unowned_answer() != "accept":
        return False
    from app.platform import recruiters               # here: recruiters imports this module
    return not recruiters.answers(pid, other)


def request(match_id: str, by: str) -> Intro:
    m = find_match(match_id)
    if m is None:
        raise IntroError("not_found", "Match not found.", 404)
    if by not in (m.a_id, m.b_id):
        raise IntroError("not_party", "Only the two people in a match can request an introduction.", 403)
    if not m.is_match:
        raise IntroError("not_a_match", "This pair is not a match.", 409)
    to_id = m.b_id if by == m.a_id else m.a_id
    if events.apart(by, to_id):                        # an old result from before runs were scoped per event
        raise IntroError("not_found", "Match not found.", 404)
    if is_stand(to_id):
        _require_staff(to_id, by)
    with _lock:
        pair = {by, to_id}
        existing = [i for i in store.intros.values() if not unverified_stand(i) and {i.from_id, i.to_id} == pair]
        for i in existing:
            if i.status == "requested" and i.from_id == to_id and i.to_id == by:
                done = i.model_copy(update={"status": "accepted", "decided_at": _now()})
                store.intros[i.id] = done
                _signal_yes(by, done.id)
                return done
        for i in existing:
            if i.status == "accepted":                 # existing request: do not create a duplicate
                return i
        if existing:
            raise IntroError("already_requested", "An introduction was already requested for this pair.", 409)
        if _answers_alone(to_id, by):
            # Nobody can sign in for a seeded or simulated attendee: their agent answers at once. A request is only
            # possible on a match, which both agents already said yes to. UNOWNED_ANSWER=none leaves it pending.
            now = _now()
            intro = Intro(id=uuid.uuid4().hex, match_id=match_id, a_id=m.a_id, b_id=m.b_id, score=m.score,
                          first_question=m.verdict.first_question, from_id=by, to_id=to_id,
                          status="accepted", created_at=now, decided_at=now, simulated=True)
            store.intros[intro.id] = intro
            return intro
        if _pending_received(to_id) >= (cap := _cap(to_id, by)):
            p = store.people.get(to_id)
            name = ((p.display_name if p else "") or to_id)[:60]
            raise IntroError("cap_reached", f"{name} already has {cap} pending requests. Try again later.", 409, limit=cap)
        intro = Intro(id=uuid.uuid4().hex, match_id=match_id, a_id=m.a_id, b_id=m.b_id, score=m.score,
                      first_question=m.verdict.first_question, from_id=by, to_id=to_id,
                      status="requested", created_at=_now())
        store.intros[intro.id] = intro
        return intro


def _decide(intro_id: str, by: str, status: Literal["accepted", "declined"], name: str = "") -> Intro:
    with _lock:
        intro = store.intros.get(intro_id)
        if intro is None:
            raise IntroError("not_found", "Introduction request not found.", 404)
        if by != intro.to_id:
            raise IntroError("wrong_side", "Only the person who received the request can answer it.", 403)
        if intro.status != "requested":
            raise IntroError("not_pending", f"This request is already {intro.status}.", 409)
        intro = intro.model_copy(update={"status": status, "decided_at": _now(), "answered_by": name})
        store.intros[intro_id] = intro
        if status == "accepted":
            _signal_yes(by, intro.id)
        return intro


def accept(intro_id: str, by: str, name: str = "") -> Intro:
    """`name`: the recruiter who answers for a stand (shown to the candidate). Empty for a person answering themselves."""
    return _decide(intro_id, by, "accepted", name)


def decline(intro_id: str, by: str, name: str = "") -> Intro:
    return _decide(intro_id, by, "declined", name)


MEETING_PLACE_MAX = 120
MEETING_PAST = timedelta(hours=1)          # a little slack for clocks and for logging a meeting that just started
MEETING_AHEAD = timedelta(days=60)


def _accepted_for(intro_id: str, by: str) -> Intro:
    intro = store.intros.get(intro_id)
    if intro is None or by not in (intro.from_id, intro.to_id):
        raise IntroError("not_found", "Introduction not found.", 404)       # same answer whether it exists or not
    if intro.status != "accepted":
        raise IntroError("not_accepted", "Set a meeting only after both said yes.", 409)
    return intro


def propose_meeting(intro_id: str, by: str, at: datetime, place: str, name: str = "") -> Intro:
    """`name`: the recruiter doing it for a stand, kept as who answered (also in confirm_meeting). Either side proposes (or changes) when and where. A change goes back to `proposed` for the other side.
    The agent of a seeded or simulated attendee confirms at once, as it accepts intros (UNOWNED_ANSWER)."""
    place = " ".join((place or "").split())
    if not place or len(place) > MEETING_PLACE_MAX:
        raise IntroError("bad_place", f"Say where, in 1 to {MEETING_PLACE_MAX} characters.", 422)
    if at.tzinfo is None:
        raise IntroError("bad_time", "The time needs a timezone.", 422)
    now = _now()
    if at < now - MEETING_PAST or at > now + MEETING_AHEAD:
        raise IntroError("bad_time", "Pick a time from now to 60 days ahead.", 422)
    with _lock:
        intro = _accepted_for(intro_id, by)
        other = intro.to_id if by == intro.from_id else intro.from_id
        sid = _stand_of(intro)
        if sid:
            if unverified_stand(intro):
                raise IntroError("not_requested", "Choose a new time from the stand page.", 409)
            _require_staff(sid, _candidate(intro, sid))
            _validate_slot(intro, at)
            place = stand_place(sid) or place
        auto = _says_yes_alone(other, by)
        meeting = Meeting(at=at.astimezone(timezone.utc), place=place, proposed_by=by,
                          status="confirmed" if auto else "proposed", updated_at=now)
        intro = intro.model_copy(update={"meeting": meeting, "answered_by": name, "simulated": intro.simulated or auto})
        store.intros[intro_id] = intro
    return intro


def confirm_meeting(intro_id: str, by: str, at: datetime | None = None, name: str = "") -> Intro:
    """The side that did not propose confirms. Confirming twice is fine; the proposer cannot confirm their own.
    `at` is the time the person saw: if the other side changed it meanwhile, 409 meeting_changed (nothing confirmed)."""
    with _lock:
        intro = _accepted_for(intro_id, by)
        m = intro.meeting
        if m is None or m.status == "cancelled":
            raise IntroError("no_meeting", "Nobody has proposed a time yet.", 409)
        if unverified_stand(intro):
            raise IntroError("not_requested", "The candidate needs to request this time first.", 409)
        if m.proposed_by == by:
            raise IntroError("wrong_side", "The other person confirms the time you proposed.", 403)
        if at is not None and (at.tzinfo is None or at.astimezone(timezone.utc) != m.at):
            raise IntroError("meeting_changed", "The time changed while you were looking. Check it and confirm again.", 409)
        if m.status == "confirmed":
            return intro
        sid = _stand_of(intro)
        if sid:
            _require_staff(sid, _candidate(intro, sid))
            _validate_slot(intro, m.at)
        intro = intro.model_copy(update={"meeting": m.model_copy(update={"status": "confirmed", "agreed": True, "updated_at": _now()}),
                                         "answered_by": intro.answered_by or name})
        store.intros[intro_id] = intro
    _signal_yes(by, intro_id)                          # a meeting the agents booked: this confirm is the person's yes
    _notify_match(intro_id)
    return intro


def cancel_meeting(intro_id: str, by: str) -> Intro:
    """C10: either side says it cannot make it. The meeting is cancelled (its slot is free again); the intro stays, so
    either side may propose another time. Cancelling twice is fine."""
    with _lock:
        intro = _accepted_for(intro_id, by)
        m = intro.meeting
        if m is None:
            raise IntroError("no_meeting", "There is no meeting to cancel.", 409)
        if m.status == "cancelled":
            return intro
        intro = intro.model_copy(update={"meeting": m.model_copy(update={"status": "cancelled", "updated_at": _now()})})
        store.intros[intro_id] = intro
        return intro


# ---- Slot suggestions and explicit meeting requests ------------------------------------------------------------------------------

BOOK_SLOT = timedelta(minutes=15)       # people.meeting's default slot
BOOK_GAP_SLOTS = 2                      # one person's booked meetings are at least 30 minutes apart (the web's clash rule)


def is_stand(pid: str) -> bool:
    """True for an exhibitor profile, including demo stands."""
    try:
        return pid in events.stand_ids(events.get(events.event_of(pid)))
    except Exception:
        logging.getLogger(__name__).warning("could not read the stands of %s's event", pid, exc_info=True)
        return False


def _says_yes_alone(pid: str, other: str) -> bool:
    """Only unowned fictional non-stand contacts can answer automatically."""
    return _answers_alone(pid, other)


def _stand_of(i: Intro) -> str | None:
    return next((s for s in (i.to_id, i.from_id) if is_stand(s)), None)


def unverified_stand(i: Intro) -> bool:
    """A pre-change agent-created stand meeting has no record of the candidate requesting it."""
    m = i.meeting
    return bool(m and m.by_agents and not m.agreed and _stand_of(i))


def _candidate(i: Intro, sid: str) -> str:
    return i.from_id if sid == i.to_id else i.to_id


def _require_staff(sid: str, candidate: str) -> None:
    from app.platform import recruiters
    if not recruiters.answers(sid, candidate):
        raise IntroError("demo_stand", "Demo stand. No recruiting team is taking requests here.", 409)


def _hours(candidate: str) -> tuple[datetime, datetime]:
    rec = events.get(events.event_of(candidate))
    try:
        start, end = datetime.fromisoformat(rec.event.starts), datetime.fromisoformat(rec.event.ends)
        if not start.tzinfo or not end.tzinfo or end <= start:
            raise ValueError
        return start, end
    except (ValueError, TypeError):
        raise IntroError("bad_schedule", "The organiser needs to set the event dates.", 409) from None


MADRID = ZoneInfo("Europe/Madrid")


def _inside(at: datetime, start: datetime, end: datetime) -> bool:
    local = at.astimezone(MADRID)
    return (at >= start and at + BOOK_SLOT <= end and local.hour >= settings.stand_open_hour()
            and local + BOOK_SLOT <= local.replace(hour=settings.stand_close_hour(), minute=0, second=0, microsecond=0))


def _validate_slot(i: Intro, at: datetime) -> None:
    sid = _stand_of(i)
    if not sid:
        return
    candidate = _candidate(i, sid)
    if at <= _now() or not _inside(at, *_hours(candidate)):
        raise IntroError("outside_event", "Choose a future time during the fair’s opening hours.", 409)
    place = stand_place(sid)
    for j in store.intros.values():
        m = j.meeting
        if j.id == i.id or simulated(j) or unverified_stand(j) or not m or m.status == "cancelled" or events.apart(candidate, j.from_id):
            continue
        gap = abs(m.at - at)
        if ((place and place == m.place and gap < BOOK_SLOT)
                or ({i.from_id, i.to_id} & {j.from_id, j.to_id} and gap < BOOK_SLOT * BOOK_GAP_SLOTS)):
            raise IntroError("slot_taken", "This time conflicts with another meeting. Pick another time.", 409)


def _grid_near(at: datetime, within: timedelta) -> list[datetime]:
    """The BOOK_SLOT grid starts S with |S - at| < within, as people.meeting proposes them (on the slot boundary; the
    event's offset is whole hours, so the UTC grid is the same). With within = BOOK_SLOT: the slots overlapping a
    meeting of BOOK_SLOT that starts at `at`."""
    step = int(BOOK_SLOT.total_seconds())
    at = at.astimezone(timezone.utc)
    epoch = datetime(2000, 1, 1, tzinfo=timezone.utc)
    first = epoch + timedelta(seconds=(int((at - within - epoch).total_seconds()) // step) * step)
    out, s = [], first
    while s < at + within:
        if abs(s - at) < within:
            out.append(s)
        s += BOOK_SLOT
    return out


def stand_place(pid: str) -> str | None:
    """"Stand N" for a company's agent: N is its company's place in the organiser's order, the number the fair page and
    its floor plan show. None for anyone who is not a stand, or when the event cannot be read."""
    try:
        from app.platform import company_route
        rec = events.get(events.event_of(pid))
        ids = list(events.stand_ids(rec))
        if pid not in ids:
            return None
        keys = [c.key for c in company_route.companies(rec, ids)]
        return f"Stand {keys.index(company_route.company_of(rec, pid)) + 1}"
    except Exception:
        logging.getLogger(__name__).warning("no stand number for %s", pid, exc_info=True)
        return None


def _agents_meeting(intro: Intro, by: str, now: datetime) -> Meeting:
    """The first free place and slot from now on, never one another live meeting already holds. Caller holds _lock."""
    from app.people.meeting import MARGIN, MAX_SLOTS, spots_for, suggest_meeting
    live_ = [i for i in store.intros.values()
             if i.id != intro.id and not simulated(i) and not unverified_stand(i) and i.meeting is not None and i.meeting.status != "cancelled"]
    stand = stand_place(intro.to_id) or stand_place(intro.from_id)
    if stand:
        start, end = _hours(by)
        # Work from the next eligible quarter-hour. Never manufacture a time after the last day.
        now = max(now, start - MARGIN)
        first = now.astimezone(MADRID).replace(minute=0, second=0, microsecond=0)
    spots = [stand] if stand else spots_for()            # a company meets you at its own stand, on the floor plan
    # #309 review (Codex): compare intervals, not start times. A meeting may start off the grid (a person typed 12:01):
    # every grid slot whose 15 minutes overlap it is taken at its place, and every slot closer than BOOK_GAP to it is
    # taken everywhere for its two people (neither can be in two places).
    taken: list[tuple[str, datetime]] = []
    if stand:
        taken.extend((stand, at) for n in range(MAX_SLOTS + 1 + timedelta(hours=1) // BOOK_SLOT) if not _inside(at := first + n * BOOK_SLOT, start, end))
    pair = {intro.from_id, intro.to_id}
    for i in live_:
        if events.apart(by, i.from_id):
            continue
        taken.extend((i.meeting.place, at) for at in _grid_near(i.meeting.at, BOOK_SLOT))
        if pair & {i.from_id, i.to_id}:
            taken.extend((p, at) for at in _grid_near(i.meeting.at, BOOK_SLOT * BOOK_GAP_SLOTS) for p in spots)
    try:
        s = suggest_meeting(intro.id, now, taken, spots, slot_min=int(BOOK_SLOT.total_seconds() // 60))
    except ValueError:                                   # every slot of the day taken (one place per stand)
        raise IntroError("no_slot", "No free time left at this stand. Try another company.", 409) from None
    if stand and not _inside(datetime.fromisoformat(s["at"]), start, end):
        raise IntroError("no_slot", "No more time slots during this fair.", 409)
    other = intro.to_id if by == intro.from_id else intro.from_id
    return Meeting(at=datetime.fromisoformat(s["at"]).astimezone(timezone.utc), place=s["place"], proposed_by=by,
                   status="confirmed" if _says_yes_alone(other, by) else "proposed", updated_at=now, by_agents=True)


def _proposed_received(pid: str) -> int:
    """Meetings waiting for `pid` to confirm, plus requests waiting for their answer (the 4-pending rule)."""
    return sum(1 for i in store.intros.values()
               if (i.to_id == pid and i.status == "requested")
               or (pid in (i.from_id, i.to_id) and i.meeting is not None and i.meeting.status == "proposed"
                   and i.meeting.proposed_by != pid and not unverified_stand(i)))


def _book_pair(by: str, to_id: str, new_intro) -> tuple[Intro | None, bool, bool]:
    """Under _lock: the pair's intro, accepted, with a meeting. Returns (intro, became_accepted, meeting_confirmed_now).
    A declined pair stays declined (None). An intro that already has a meeting keeps it, even one somebody cancelled:
    the agents do not book over a person's no."""
    now = _now()
    # #309 review: never book for someone erased or gone (an erase can land between the run's check and this write).
    if tombstone.is_erased(by) or tombstone.is_erased(to_id) or by not in store.people or to_id not in store.people:
        return None, False, False
    existing = [i for i in store.intros.values() if {i.from_id, i.to_id} == {by, to_id}]
    if any(i.status == "declined" for i in existing):
        return None, False, False
    intro = existing[0] if existing else None
    accepted_now = False
    if intro is None:
        if not _says_yes_alone(to_id, by) and _proposed_received(to_id) >= _cap(to_id, by):
            return None, False, False                  # the 4-pending rule holds for meetings the agents book too
        intro = new_intro(now)
        accepted_now = True
    elif intro.status == "requested":
        if intro.from_id == by:                        # my own unanswered request: my re-run is not the other's yes
            return intro, False, False
        intro = intro.model_copy(update={"status": "accepted", "decided_at": now})   # the receiver's run: a crossed yes
        accepted_now = True
    confirmed_now = False
    if intro.meeting is None:
        meeting = _agents_meeting(intro, by, now)
        intro = intro.model_copy(update={"meeting": meeting, "simulated": meeting.status == "confirmed"})
        confirmed_now = meeting.status == "confirmed"
    store.intros[intro.id] = intro
    return intro, accepted_now, confirmed_now


def _after_booking(by: str, intro: Intro | None, accepted_now: bool, confirmed_now: bool) -> None:
    if intro is None:
        return
    if accepted_now or confirmed_now:                  # announced only once it is a double yes (see _signal_yes)
        _signal_yes(by, intro.id)
    if confirmed_now and not intro.simulated:
        _notify_match(intro.id)


def _company_intro(by: str, stand_id: str, *, requested_only: bool = False) -> Intro | None:
    """Under _lock. #309 review (Codex): `by`'s intro with any stand of `stand_id`'s company (the organiser's StandInfo),
    direct (Book a meeting) or routed, whatever its meeting's status: a cancelled one counts, so nothing is booked on top
    of a person's "I can't make it". None when `stand_id` is not a stand or there is no such intro."""
    if not is_stand(stand_id):
        return None
    from app.platform import company_route
    try:
        rec = events.get(events.event_of(stand_id))
    except Exception:
        return None
    company = company_route.company_of(rec, stand_id)
    same = {s for s in events.stand_ids(rec) if company_route.company_of(rec, s) == company} | {stand_id}
    mine = [i for i in store.intros.values() if by in (i.from_id, i.to_id) and ({i.from_id, i.to_id} - {by}) & same]
    if requested_only:
        mine = [i for i in mine if not simulated(i) and not unverified_stand(i)]
    return min(mine, key=lambda i: i.created_at) if mine else None


def book(m: MatchResult, by: str, route: tuple[str, str] | None = None) -> Intro | None:
    """C10: `by` ran and matched: their agents book the meeting. No request; None for a non-match, a pair from
    different events or a pair one side declined. Idempotent: a second run of the same pair returns the same intro.
    Company route (#214): `route` = (team agent id, reason) when the other side is a company's hiring agent that passed
    `by` to one of its teams; the intro and the meeting are then with that team agent, and say who routed and why."""
    if not m.is_match or by not in (m.a_id, m.b_id):
        return None
    other = m.b_id if by == m.a_id else m.a_id
    to_id, reason = route if route else (other, "")
    routed_from = other if route else ""
    if to_id == by or events.apart(by, to_id) or (route and to_id not in store.people):
        return None

    def new(now: datetime) -> Intro:
        a_id, b_id = (to_id if x == other else x for x in (m.a_id, m.b_id))
        return Intro(id=uuid.uuid4().hex, match_id=m.conversation_id, a_id=a_id, b_id=b_id, score=m.score,
                     first_question=m.verdict.first_question, from_id=by, to_id=to_id,
                     status="accepted", created_at=now, decided_at=now,
                     routed_from=routed_from, route_reason=reason[:120])

    with _lock:
        prior = _company_intro(by, other)               # one meeting per person and company, direct or routed
        if prior is not None and to_id not in (prior.from_id, prior.to_id):
            return None if prior.status == "declined" else prior     # kept as it is, even a cancelled one
        out = _book_pair(by, to_id, new)
        intro = out[0]
        if intro is not None and routed_from and not intro.routed_from and intro.from_id == by:   # met before, e.g. at the fair
            intro = intro.model_copy(update={"routed_from": routed_from, "route_reason": reason[:120]})
            store.intros[intro.id] = intro
            out = (intro, *out[1:])
    _after_booking(by, *out)
    return out[0]


def _at_a_fair(pid: str) -> bool:
    """The organiser set company stands for this event: the agents book only meetings with companies there. The kit's
    default recruiters of a seeded event (rec.stands None) do not make it a fair: people still meet people there."""
    try:
        rec = events.get(events.event_of(pid))
        return rec.stands is not None and bool(events.stand_ids(rec))
    except Exception:
        return False


def book_matches(person_id: str, results: list[MatchResult], routes: dict[str, tuple[str, str]] | None = None) -> int:
    """Legacy helper, never called by the run pipeline. One failure never stops the others. Returns how many intros have a meeting.
    `routes`: match id to (team agent id, reason), for matches with a company's hiring agent (#214)."""
    n = 0
    fair = _at_a_fair(person_id)
    for r in results:
        if not r.is_match:
            continue
        other = r.b_id if r.a_id == person_id else r.a_id
        if fair and not is_stand(other):               # at a fair the agents book companies; a person stays a match
            continue                                   # you can ask for an intro (the double yes still applies)
        try:
            if (i := book(r, person_id, (routes or {}).get(r.conversation_id))) is not None and i.meeting is not None:
                n += 1
        except Exception:
            logging.getLogger(__name__).warning("booking failed for a match of %s", person_id, exc_info=True)
    return n


def _stand_proposal(stand_id: str, by: str) -> Intro:
    from app.platform import company_route, pipeline
    if stand_id == by or is_stand(by):
        raise IntroError("not_a_stand", "Only candidates can request a stand meeting.", 409)
    if by not in store.people or stand_id not in store.people or not events.same_event(by, stand_id):
        raise IntroError("not_found", "Stand not found.", 404)
    rec = events.get(events.event_of(by))
    if stand_id not in events.stand_ids(rec):
        raise IntroError("not_a_stand", "Choose a stand in your fair.", 409)
    front = company_route.front_of(rec, stand_id, set(store.cards)) or stand_id
    seen = next((r for r in store.results.get(by, []) if front in (r.a_id, r.b_id)), None)
    if seen and not seen.is_match:
        raise IntroError("not_a_match", "This stand was ruled out in your latest round.", 409)
    existing = _company_intro(by, front, requested_only=True)
    if existing is not None:
        if existing.status == "declined":
            raise IntroError("declined", "This meeting was declined.", 409)
        if existing.meeting is None or existing.meeting.status != "cancelled":
            return existing
        return existing.model_copy(update={"meeting": _agents_meeting(existing, by, _now()), "answered_by": ""})
    route = pipeline._routes(by, [seen]).get(seen.conversation_id) if seen else None
    target, reason = route or (front, "")
    now = _now()
    intro = Intro(id=uuid.uuid4().hex, match_id=seen.conversation_id if seen else "stand:" + front,
                  a_id=by, b_id=target, score=seen.score if seen else 0,
                  first_question=seen.verdict.first_question if seen else "", from_id=by, to_id=target,
                  status="accepted", created_at=now, decided_at=now,
                  routed_from=front if route else "", route_reason=reason[:120])
    return intro.model_copy(update={"meeting": _agents_meeting(intro, by, now)})


def preview_stand(stand_id: str, by: str) -> dict:
    from app.platform import recruiters
    with _lock:
        i = _stand_proposal(stand_id, by)
        if not i.meeting:
            raise IntroError("already_requested", "Check your existing request in Requests.", 409)
        return {"at": i.meeting.at, "place": i.meeting.place, "team": store.people[i.to_id].display_name,
                "reason": i.route_reason, "staffed": recruiters.answers(i.to_id, by),
                "target": i.to_id, "opening_hour": settings.stand_open_hour(), "closing_hour": settings.stand_close_hour()}


def book_stand(stand_id: str, by: str, at: datetime | None = None, target: str | None = None) -> Intro:
    """An explicit candidate action. Recheck availability under the same lock as the write."""
    from app.platform import recruiters
    with _lock:
        i = _stand_proposal(stand_id, by)
        if tombstone.is_erased(by) or tombstone.is_erased(i.to_id):
            raise IntroError("not_found", "Stand not found.", 404)
        old = store.intros.get(i.id)
        if old is not None and old.meeting and old.meeting.status != "cancelled":
            if (at is not None and at != old.meeting.at) or (target is not None and target != old.to_id):
                raise IntroError("meeting_changed", "Check the latest time in Meetings.", 409)
            return old
        if not i.meeting:
            raise IntroError("already_requested", "Check your existing request in Requests.", 409)
        _require_staff(i.to_id, by)
        if (at is not None and i.meeting.at != at) or (target is not None and i.to_id != target):
            raise IntroError("meeting_changed", "This proposal changed. Review the new time and team.", 409)
        if _proposed_received(i.to_id) >= (cap := _cap(i.to_id, by)):
            raise IntroError("cap_reached", "The team has too many requests. Try again later.", 409, limit=cap)
        # After the candidate reviews it, this is a human request, not a legacy automatic booking.
        i = i.model_copy(update={"meeting": i.meeting.model_copy(update={"by_agents": False})})
        store.intros[i.id] = i
    recruiters.forget_indexes()
    return i


def for_person(pid: str) -> list[Intro]:
    return [i for i in list(store.intros.values()) if pid in (i.from_id, i.to_id)]


def revealed(person_id: str, intro_id: str) -> list[dict]:
    """The secrets `person_id` chose to reveal for this intro (Part 3 vault). Only ever shown after a double yes."""
    from app.matching import vault
    try:
        entry = vault.get(person_id)
    except Exception:
        logging.getLogger(__name__).exception("vault read failed")
        return []
    if entry is None:
        return []
    own = {s.id: s for s in entry.secrets}
    return [{"id": k, "category": own[k].category, "text": own[k].text} for k in entry.revealed.get(intro_id, []) if k in own]


def update_prep(intro_id: str, **fields) -> None:
    """K1: set only the prep fields, re-reading the intro under the intros lock so a meeting set meanwhile is kept."""
    with _lock:
        cur = store.intros.get(intro_id)
        if cur is not None:
            store.intros[intro_id] = cur.model_copy(update=fields)
