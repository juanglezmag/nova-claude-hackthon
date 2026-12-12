"""Part 4. Double-yes introductions. Requester says yes by asking, the other side by accepting.

Match id = MatchResult.conversation_id. Cap: at most MAX_PENDING pending requests received per person
(MAX_PENDING_STAND at a stand whose company has a live recruiter code: a team answers it).
A decline is final in v1: the pair cannot request again. A crossed request (the other side already asked
this person) is treated as the double yes and accepts the existing intro.
accept and decline use the intro id and never look at store.results.

C10 (#297): after a run the agents book the meeting themselves (`book`): for every match the runner's intro is created
already accepted, with a meeting at a free place and slot (people.meeting.suggest_meeting). Running is the runner's
yes; the other side's agent said yes in the match, and the person confirms the time or says they cannot. A side with
nobody behind it (seeded, simulated) and a stand of the event (a company: the yes is given) confirm at once.
A stand that did not match can still be booked from the fair (`book_stand`). The match email goes out when the meeting
is confirmed, not when the intro is created. Repeating a run never adds a second intro or meeting for a pair.
Company route (#214): with a company's hiring agent, the meeting is booked with the team agent it named (`book`, route).
"""
from __future__ import annotations

import logging
import os
import re
import threading
import uuid
from datetime import datetime, timedelta, timezone
from typing import Literal

from app.contracts import MatchResult
from app.platform import auth, events, karumi, settings, tombstone
from app.platform.live import live
from app.platform.models import Intro, IntroError, Meeting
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
    from app.platform.models import is_double_yes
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
            if intro is None or intro.match_email_sent or not callable(notify):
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
    return sum(1 for i in store.intros.values() if i.kind == "intro" and i.to_id == to_id and i.status == "requested")


def _cap(to_id: str, by: str) -> int:
    """A stand with a team signed up to answer takes more than a person: many candidates ask at once. Any other stand
    keeps the person's cap."""
    from app.platform import recruiters               # here: recruiters imports this module
    return MAX_PENDING_STAND if recruiters.answers(to_id, by) else MAX_PENDING


def _answers_alone(pid: str, other: str) -> bool:
    """True when nobody can sign in for `pid` (seeded or simulated), so their agent says yes at once (UNOWNED_ANSWER).
    A stand whose company has a recruiter code is answered by its team instead."""
    if auth.has_owner(pid) or settings.unowned_answer() != "accept":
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
    with _lock:
        pair = {by, to_id}
        existing = [i for i in store.intros.values() if i.kind == "intro" and {i.from_id, i.to_id} == pair]
        for i in existing:
            if i.status == "requested" and i.from_id == to_id and i.to_id == by:
                done = i.model_copy(update={"status": "accepted", "decided_at": _now()})
                store.intros[i.id] = done
                _signal_yes(by, done.id)
                return done
        for i in existing:
            if i.status == "accepted":                 # C10: the run already booked it; asking again is not an error
                return i
        if existing:
            raise IntroError("already_requested", "An introduction was already requested for this pair.", 409)
        if _answers_alone(to_id, by):
            # Nobody can sign in for a seeded or simulated attendee: their agent answers at once. A request is only
            # possible on a match, which both agents already said yes to. UNOWNED_ANSWER=none leaves it pending.
            now = _now()
            intro = Intro(id=uuid.uuid4().hex, match_id=match_id, a_id=m.a_id, b_id=m.b_id, score=m.score,
                          first_question=m.verdict.first_question, from_id=by, to_id=to_id,
                          status="accepted", created_at=now, decided_at=now)
            store.intros[intro.id] = intro
            _signal_yes(by, intro.id)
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


def send_later(name: str, *args) -> None:
    """Meetings v2: calls people.<name>(*args) without making the caller wait for Resend: in a daemon thread when a Resend
    key is set (a real send can take seconds), inline otherwise (nothing goes out, and tests stay deterministic). The
    function is looked up on `people` at call time, so a part that is not built yet is simply skipped. Never raises."""
    def go() -> None:
        try:
            from app import people
            fn = getattr(people, name, None)
            if callable(fn):
                fn(*args)
        except Exception:
            logging.getLogger(__name__).warning("%s not sent", name, exc_info=True)
    if os.getenv("RESEND_API_KEY", "").strip():
        try:
            threading.Thread(target=go, name=name, daemon=True).start()
            return
        except Exception:
            logging.getLogger(__name__).warning("%s thread did not start", name, exc_info=True)
    go()


def _with_email(email: str) -> dict:
    """The update that copies a recruiter's VERIFIED work email onto an intro (callers pass "" for anyone else)."""
    return {"recruiter_email": email} if email else {}


def _decide(intro_id: str, by: str, status: Literal["accepted", "declined"], name: str = "", email: str = "") -> Intro:
    with _lock:
        intro = store.intros.get(intro_id)
        if intro is None:
            raise IntroError("not_found", "Introduction request not found.", 404)
        if by != intro.to_id:
            raise IntroError("wrong_side", "Only the person who received the request can answer it.", 403)
        if intro.status != "requested":
            raise IntroError("not_pending", f"This request is already {intro.status}.", 409)
        intro = intro.model_copy(update={"status": status, "decided_at": _now(), "answered_by": name,
                                         **(_with_email(email) if status == "accepted" else {})})
        if intro.kind == "beer" and status == "accepted":
            intro = intro.model_copy(update={"meeting": _bar(intro, _now())})
        store.intros[intro_id] = intro
        if status == "accepted":
            _signal_yes(by, intro.id)
        return intro


def accept(intro_id: str, by: str, name: str = "", email: str = "") -> Intro:
    """`name`: the recruiter who answers for a stand (shown to the candidate). Empty for a person answering themselves.
    `email`: that recruiter's VERIFIED work email, kept private on the intro for the meeting emails; never `name`."""
    return _decide(intro_id, by, "accepted", name, email)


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


def propose_meeting(intro_id: str, by: str, at: datetime, place: str, name: str = "", email: str = "") -> Intro:
    """`name`: the recruiter doing it for a stand, kept as who answered (also in confirm_meeting); `email`: their verified
    work email, kept private (also in confirm_meeting and cancel_meeting). Pass both by keyword. Either side proposes (or changes) when and where. A change goes back to `proposed` for the other side.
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
        if intro.kind == "beer":
            raise IntroError("fixed_meeting", "Bar meetings cannot be rescheduled manually.", 409)
        if intro.meeting is not None and intro.meeting.status == "cancelled":    # cancelling is final (#309, captain)
            raise IntroError("cancelled", "This meeting was cancelled.", 409)
        other = intro.to_id if by == intro.from_id else intro.from_id
        auto = _says_yes_alone(other, by)
        meeting = Meeting(at=at.astimezone(timezone.utc), place=place, proposed_by=by,
                          status="confirmed" if auto else "proposed", updated_at=now)
        intro = intro.model_copy(update={"meeting": meeting, "answered_by": intro.answered_by or name,
                                         **_with_email(email)})
        store.intros[intro_id] = intro
        _move_conflicting_beers(intro)
    if auto:
        _signal_yes(by, intro_id)
        _notify_match(intro_id)
    return intro


def confirm_meeting(intro_id: str, by: str, at: datetime | None = None, name: str = "", email: str = "") -> Intro:
    """The side that did not propose confirms. Confirming twice is fine; the proposer cannot confirm their own.
    `at` is the time the person saw: if the other side changed it meanwhile, 409 meeting_changed (nothing confirmed)."""
    with _lock:
        intro = _accepted_for(intro_id, by)
        m = intro.meeting
        if m is None or m.status == "cancelled":
            raise IntroError("no_meeting", "Nobody has proposed a time yet.", 409)
        if m.proposed_by == by:
            raise IntroError("wrong_side", "The other person confirms the time you proposed.", 403)
        if at is not None and (at.tzinfo is None or at.astimezone(timezone.utc) != m.at):
            raise IntroError("meeting_changed", "The time changed while you were looking. Check it and confirm again.", 409)
        if m.status == "confirmed":
            return intro
        intro = intro.model_copy(update={"meeting": m.model_copy(update={"status": "confirmed", "updated_at": _now()}),
                                         "answered_by": intro.answered_by or name, **_with_email(email)})
        store.intros[intro_id] = intro
    _signal_yes(by, intro_id)                          # a meeting the agents booked: this confirm is the person's yes
    _notify_match(intro_id)
    return intro


def cancel_meeting(intro_id: str, by: str, email: str = "") -> Intro:
    """C10: either side says it cannot make it. The meeting is cancelled and its slot is free again. Cancelling is final:
    nobody proposes another time on it and no booking reopens it (#309, captain). Cancelling twice is fine.
    The other side is told by email (meetings v2).
    Only a CANDIDATE cancelling a CONFIRMED meeting with a company stand frees a place for the waitlist
    (platform/waitlist.py): a proposed meeting, a recruiter, or two attendees start nothing, and one cancelled meeting
    starts at most one chain."""
    with _lock:
        intro = _accepted_for(intro_id, by)
        m = intro.meeting
        if m is None:
            raise IntroError("no_meeting", "There is no meeting to cancel.", 409)
        if m.status == "cancelled":
            return intro
        was_confirmed = m.status == "confirmed"
        when = _now()
        intro = intro.model_copy(update={"meeting": m.model_copy(update={"status": "cancelled", "cancelled_by": by,
                                                                        "updated_at": when}), **_with_email(email)})
        store.intros[intro_id] = intro
    send_later("send_cancelled", intro, by)
    if was_confirmed:
        try:
            from app.platform import waitlist         # here: waitlist imports this module
            waitlist.on_cancel(intro, by, m, when)
        except Exception:
            logging.getLogger(__name__).warning("waitlist did not start for intro %s", intro_id, exc_info=True)
    return intro


# ---- C10: the agents book the meeting ------------------------------------------------------------------------------

BOOK_SLOT = timedelta(minutes=15)       # people.meeting's default slot
BOOK_GAP_SLOTS = 2                      # one person's booked meetings are at least 30 minutes apart (the web's clash rule)


def is_stand(pid: str) -> bool:
    """A stand of its event (a company that recruits). Its yes to a meeting is given: the fair demo."""
    try:
        return pid in events.stand_ids(events.get(events.event_of(pid)))
    except Exception:
        logging.getLogger(__name__).warning("could not read the stands of %s's event", pid, exc_info=True)
        return False


def _says_yes_alone(pid: str, other: str) -> bool:
    """Nobody has to confirm for this side: a stand, or an attendee nobody can sign in for (UNOWNED_ANSWER=accept).
    Never a stand whose company has a live recruiter code at `other`'s event: its team confirms (docs/recruiter-login.md)."""
    from app.platform import recruiters               # here: recruiters imports this module
    if recruiters.answers(pid, other):
        return False
    return is_stand(pid) or (not auth.has_owner(pid) and settings.unowned_answer() == "accept")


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
    """"Stand N · Company" for a company's agent: N is its company's place in the organiser's order, the number the fair
    page and its floor plan show. Every agent of a company meets at the same stand. None for anyone who is not a stand,
    or when the event cannot be read."""
    try:
        from app.people.meeting import PLACE_MAX
        from app.platform import company_route
        rec = events.get(events.event_of(pid))
        ids = list(events.stand_ids(rec))
        if pid not in ids:
            return None
        keys = [c.key for c in company_route.companies(rec, ids)]
        place = f"Stand {keys.index(company_route.company_of(rec, pid)) + 1}"
        p = store.people.get(pid)
        company = company_route.company_name(rec, pid) or ((p.display_name if p else "") or "").split("·")[0].strip()
        return " ".join(f"{place} · {company}".split())[:PLACE_MAX] if company else place
    except Exception:
        logging.getLogger(__name__).warning("no stand number for %s", pid, exc_info=True)
        return None


_STAND_NO = re.compile(r"^Stand (\d+)(?!\d)")


def _stand_no(place: str) -> str | None:
    """"Stand 2" for "Stand 2 · Karumi" or a meeting booked as plain "Stand 2" before the company was in the place."""
    m = _STAND_NO.match(" ".join((place or "").split()))
    return m.group(0) if m else None


def _agents_meeting(intro: Intro, by: str, now: datetime) -> Meeting:
    """The first free place and slot from now on, never one another live meeting already holds. Caller holds _lock."""
    from app.people.meeting import spots_for, suggest_meeting
    live_ = [i for i in store.intros.values()
             if i.kind == "intro" and i.id != intro.id and i.meeting is not None and i.meeting.status != "cancelled"]
    stand = stand_place(intro.to_id) or stand_place(intro.from_id)
    spots = [stand] if stand else spots_for()            # a company meets you at its own stand, on the floor plan
    # #309 review (Codex): compare intervals, not start times. A meeting may start off the grid (a person typed 12:01):
    # every grid slot whose 15 minutes overlap it is taken at its place, and every slot closer than BOOK_GAP to it is
    # taken everywhere for its two people (neither can be in two places).
    taken: list[tuple[str, datetime]] = []
    pair = {intro.from_id, intro.to_id}
    for i in live_:
        # one meeting per stand and slot: the stand is the table, whatever its label said when it was booked
        place = stand if stand and _stand_no(i.meeting.place) == _stand_no(stand) else i.meeting.place
        taken.extend((place, at) for at in _grid_near(i.meeting.at, BOOK_SLOT))
        if pair & {i.from_id, i.to_id}:
            taken.extend((p, at) for at in _grid_near(i.meeting.at, BOOK_SLOT * BOOK_GAP_SLOTS) for p in spots)
    try:
        s = suggest_meeting(intro.id, now, taken, spots, slot_min=int(BOOK_SLOT.total_seconds() // 60))
    except ValueError:                                   # every slot of the day taken (one place per stand)
        raise IntroError("no_slot", "No free time left at this stand. Try another company.", 409) from None
    other = intro.to_id if by == intro.from_id else intro.from_id
    return Meeting(at=datetime.fromisoformat(s["at"]).astimezone(timezone.utc), place=s["place"], proposed_by=by,
                   status="confirmed" if _says_yes_alone(other, by) else "proposed", updated_at=now, by_agents=True)


def _proposed_received(pid: str) -> int:
    """Meetings waiting for `pid` to confirm, plus requests waiting for their answer (the 4-pending rule)."""
    return sum(1 for i in store.intros.values()
               if i.kind == "intro"
               if (i.to_id == pid and i.status == "requested")
               or (pid in (i.from_id, i.to_id) and i.meeting is not None and i.meeting.status == "proposed"
                   and i.meeting.proposed_by != pid))


def _book_pair(by: str, to_id: str, new_intro) -> tuple[Intro | None, bool, bool]:
    """Under _lock: the pair's intro, accepted, with a meeting. Returns (intro, became_accepted, meeting_confirmed_now).
    A declined pair stays declined (None). An intro that already has a meeting keeps it, even one somebody cancelled:
    the agents do not book over a person's no."""
    now = _now()
    # #309 review: never book for someone erased or gone (an erase can land between the run's check and this write).
    if tombstone.is_erased(by) or tombstone.is_erased(to_id) or by not in store.people or to_id not in store.people:
        return None, False, False
    existing = [i for i in store.intros.values() if i.kind == "intro" and {i.from_id, i.to_id} == {by, to_id}]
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
        intro = intro.model_copy(update={"meeting": meeting})
        confirmed_now = meeting.status == "confirmed"
    store.intros[intro.id] = intro
    _move_conflicting_beers(intro)
    return intro, accepted_now, confirmed_now


def _after_booking(by: str, intro: Intro | None, accepted_now: bool, confirmed_now: bool) -> None:
    if intro is None:
        return
    if accepted_now or confirmed_now:                  # announced only once it is a double yes (see _signal_yes)
        _signal_yes(by, intro.id)
    if confirmed_now:
        _notify_match(intro.id)


def _company_intro(by: str, stand_id: str) -> Intro | None:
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
    """End of a run: book every match. One failure never stops the others. Returns how many intros have a meeting.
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


def book_stand(stand_id: str, by: str) -> Intro:
    """C10, fair demo: a student books a meeting with a stand of their event that did not match. The company's yes is
    given, so the intro is accepted and the meeting confirmed in one step, unless the company's team signed up to answer: then they confirm it. Only stands: a person without a match 409."""
    if stand_id == by:
        raise IntroError("not_a_stand", "You cannot book a meeting with yourself.", 409)
    if stand_id not in store.people or events.apart(by, stand_id) or not events.same_event(by, stand_id):
        raise IntroError("not_found", "Stand not found.", 404)
    if not is_stand(stand_id):
        raise IntroError("not_a_stand", "Only a company stand can be booked without a match.", 409)
    if is_stand(by):
        raise IntroError("not_a_stand", "A stand books meetings through its agent's runs.", 409)
    try:                                               # a team agent: book its company's front (the web lists any stand)
        from app.platform import company_route
        rec = events.get(events.event_of(stand_id))
        front = company_route.front_of(rec, stand_id, set(store.cards))
        if front and front != stand_id and front in store.people:
            stand_id = front
    except Exception:
        logging.getLogger(__name__).warning("could not read the company of %s's stand", stand_id, exc_info=True)
    seen = next((r for r in store.results.get(by, []) if stand_id in (r.a_id, r.b_id)), None)

    def new(now: datetime) -> Intro:
        return Intro(id=uuid.uuid4().hex, match_id=seen.conversation_id if seen else "stand:" + stand_id,
                     a_id=by, b_id=stand_id, score=seen.score if seen else 0,
                     first_question=seen.verdict.first_question if seen else "", from_id=by, to_id=stand_id,
                     status="accepted", created_at=now, decided_at=now)

    with _lock:
        prior = _company_intro(by, stand_id)            # the company already has a meeting with `by`: that one
        target = (prior.to_id if prior.from_id == by else prior.from_id) if prior is not None else stand_id
        intro, accepted_now, confirmed_now = _book_pair(by, target, new)
        if intro is None:
            if any({i.from_id, i.to_id} == {by, target} and i.status == "declined" for i in store.intros.values()):
                raise IntroError("declined", "This meeting was declined.", 409)
            if not _says_yes_alone(target, by) and _proposed_received(target) >= _cap(target, by):
                raise IntroError("cap_reached", "This company has too many meetings to confirm. Try again later.", 409,
                                 limit=_cap(target, by))
            raise IntroError("not_found", "Stand not found.", 404)
    _after_booking(by, intro, accepted_now, confirmed_now)
    return intro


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


BAR = "Bar after the event"
BAR_TABLES = 6                          # beers at the bar in the same 15-minute slot, per event: 48 from 20:00 to 22:00


def _bar(intro: Intro, now: datetime) -> Meeting:
    """Under the C10 lock. One bar per event with BAR_TABLES tables, with a personal gap across all venues."""
    from app.people.meeting import EVENT_TZ, MARGIN, suggest_meeting
    slug = events.event_of(intro.from_id)
    try:
        end = datetime.fromisoformat(events.get(slug).event.ends)
    except ValueError:
        raise IntroError("no_slot", "Unknown event closing time.", 409) from None
    if end.tzinfo is None:
        end = end.replace(tzinfo=EVENT_TZ)
    local = max(now + MARGIN, end).astimezone(EVENT_TZ)
    opening = local.replace(hour=20, minute=0, second=0, microsecond=0)
    closing = opening.replace(hour=22)
    taken = []
    tables: dict[datetime, int] = {}                     # other people's beers in each slot
    pair = {intro.from_id, intro.to_id}
    for i in store.intros.values():
        if i.id == intro.id or not i.meeting or i.meeting.status == "cancelled":
            continue
        if pair.intersection((i.from_id, i.to_id)):
            taken.extend((BAR, at) for at in _grid_near(i.meeting.at, BOOK_SLOT * BOOK_GAP_SLOTS))
        elif i.kind == "beer" and events.event_of(i.from_id) == slug:
            for at in _grid_near(i.meeting.at, BOOK_SLOT):
                tables[at] = tables.get(at, 0) + 1
    taken.extend((BAR, at) for at, n in tables.items() if n >= BAR_TABLES)
    slot = suggest_meeting(intro.id, max(local, opening) - MARGIN, taken, [BAR])
    at = datetime.fromisoformat(slot["at"])
    if at + BOOK_SLOT > closing:
        raise IntroError("no_slot", "No free time at the bar after the event.", 409)
    return Meeting(at=at.astimezone(timezone.utc), place=BAR, proposed_by=intro.from_id,
                   status="confirmed", updated_at=now, by_agents=True)


def _move_conflicting_beers(pro: Intro) -> None:
    """A later professional booking takes precedence, even if it starts off the grid."""
    if not pro.meeting or pro.meeting.status == "cancelled":
        return
    for i in list(store.intros.values()):
        m = i.meeting
        if (i.kind != "beer" or not m or m.status != "confirmed"
                or not {pro.from_id, pro.to_id}.intersection((i.from_id, i.to_id))
                or abs(m.at - pro.meeting.at) >= BOOK_SLOT * BOOK_GAP_SLOTS):
            continue
        try:
            updated = _bar(i, _now())
        except IntroError:
            updated = m.model_copy(update={"status": "cancelled", "updated_at": _now()})
        store.intros[i.id] = i.model_copy(update={"meeting": updated})


def beer_results(pid: str) -> dict[str, MatchResult]:
    """Only judged conversations. The other participant may have initiated the run."""
    rec = events.get(events.event_of(pid))
    stands = set(events.stand_ids(rec))
    out = {}
    if pid in stands or pid not in store.people:
        return out
    for results in store.results.values():
        for r in results:
            if pid not in (r.a_id, r.b_id) or r.verdict.dealbreaker_hit:
                continue
            other = r.b_id if pid == r.a_id else r.a_id
            c = store.conversations.get(r.conversation_id)
            if (other != pid and other in store.people and other not in stands and events.same_event(pid, other)
                    and c and {c.a_id, c.b_id} == {pid, other}
                    and "live" in (store.people[pid].source, store.people[other].source)):
                out[c.id] = r
    return out


def cheers(cid: str, by: str) -> Intro:
    with _lock:
        r = beer_results(by).get(cid)
        if not r:
            raise IntroError("not_found", "Conversation unavailable for Cheers.", 404)
        other = r.b_id if by == r.a_id else r.a_id
        for i in for_person(by):
            if i.kind == "beer" and other in (i.from_id, i.to_id):
                return accept(i.id, by) if i.status == "requested" and i.to_id == by else i
        now = _now()
        i = Intro(id=uuid.uuid4().hex, kind="beer", match_id=cid, a_id=r.a_id, b_id=r.b_id,
                  score=0, first_question="", from_id=by, to_id=other, status="requested", created_at=now)
        if _answers_alone(other, by):
            i = i.model_copy(update={"status": "accepted", "decided_at": now, "meeting": _bar(i, now)})
        store.intros[i.id] = i
        return i
