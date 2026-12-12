"""Part 4. Double-yes introductions. Requester says yes by asking, the other side by accepting.

Match id = MatchResult.conversation_id. Cap: at most MAX_PENDING pending requests received per person
(MAX_PENDING_STAND at a stand whose company has a live recruiter code: a team answers it).
A decline is final in v1: the pair cannot request again. A crossed request (the other side already asked
this person) is treated as the double yes and accepts the existing intro.
accept and decline use the intro id and never look at store.results.
"""
from __future__ import annotations

import logging
import os
import threading
import uuid
from datetime import datetime, timedelta, timezone
from typing import Literal

from app.contracts import MatchResult
from app.platform import auth, events, karumi, settings
from app.platform.live import live
from app.platform.models import Intro, IntroError, Meeting
from app.platform.store import store

__all__ = ["Intro", "IntroError", "MAX_PENDING", "find_match", "request", "accept", "decline", "for_person",
           "propose_meeting", "confirm_meeting", "cancel_meeting"]

MAX_PENDING = 4
MAX_PENDING_STAND = 60
_lock = threading.RLock()                              # re-entrant: K1 updates prep fields under it


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _double_yes(pid: str, intro_id: str | None = None) -> None:
    if events.on_room_screen(pid):                     # the room screen counts the default event only
        live.double_yes(intro_id)
    if intro_id:
        try:
            karumi.prepare_soon(intro_id)             # K1: a Karumi stand's agent answers before the meeting
        except Exception:                             # never breaks the double yes it follows
            logging.getLogger(__name__).warning("karumi prep did not start", exc_info=True)
        _notify_match(intro_id)


def _notify_match(intro_id: str) -> None:
    """D10: every double yes passes here (web, MCP from Claude or ChatGPT), so the match email goes out from here.
    Part 1's people.notify_match sends in its own thread; until it exists this does nothing. Never breaks the yes."""
    try:
        from app import people
        notify = getattr(people, "notify_match", None)
        intro = store.intros.get(intro_id)
        if callable(notify) and intro is not None:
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
        existing = [i for i in store.intros.values() if {i.from_id, i.to_id} == pair]
        for i in existing:
            if i.status == "requested" and i.from_id == to_id and i.to_id == by:
                done = i.model_copy(update={"status": "accepted", "decided_at": _now()})
                store.intros[i.id] = done
                _double_yes(by, done.id)
                return done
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
            _double_yes(by, intro.id)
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


def _decide(intro_id: str, by: str, status: Literal["accepted", "declined"], name: str = "", email: str = "") -> Intro:
    with _lock:
        intro = store.intros.get(intro_id)
        if intro is None:
            raise IntroError("not_found", "Introduction request not found.", 404)
        if by != intro.to_id:
            raise IntroError("wrong_side", "Only the person who received the request can answer it.", 403)
        if intro.status != "requested":
            raise IntroError("not_pending", f"This request is already {intro.status}.", 409)
        update = {"status": status, "decided_at": _now(), "answered_by": name}
        if email and status == "accepted":
            update["recruiter_email"] = email
        intro = intro.model_copy(update=update)
        store.intros[intro_id] = intro
        if status == "accepted":
            _double_yes(by, intro.id)
        return intro


def accept(intro_id: str, by: str, name: str = "", email: str = "") -> Intro:
    """`name`: the recruiter who answers for a stand (shown to the candidate). Empty for a person answering themselves.
    `email`: that recruiter's work email, kept private on the intro for the meeting emails."""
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


def propose_meeting(intro_id: str, by: str, at: datetime, place: str, email: str = "") -> Intro:
    """Either side proposes (or changes) when and where. A change goes back to `proposed` for the other side.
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
        auto = _answers_alone(other, by)
        meeting = Meeting(at=at.astimezone(timezone.utc), place=place, proposed_by=by,
                          status="confirmed" if auto else "proposed", updated_at=now)
        intro = intro.model_copy(update={"meeting": meeting, **_with_email(email)})
        store.intros[intro_id] = intro
        return intro


def confirm_meeting(intro_id: str, by: str, at: datetime | None = None, email: str = "") -> Intro:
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
                                         **_with_email(email)})
        store.intros[intro_id] = intro
        return intro


def _with_email(email: str) -> dict:
    return {"recruiter_email": email} if email else {}


def send_later(name: str, *args) -> None:
    """Calls people.<name>(*args) without making the caller wait for Resend: in a daemon thread when a Resend key is set
    (a real send can take seconds), inline otherwise (nothing goes out, and tests stay deterministic). Never raises."""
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


def cancel_meeting(intro_id: str, by: str, email: str = "", now: datetime | None = None) -> Intro:
    """Either side cancels (a proposed or a confirmed meeting). Cancelling twice is fine. The slot is free again.
    When a candidate cancels a meeting with a company stand, the next candidate on the waitlist is offered the spot
    (platform/waitlist.py); a recruiter cancelling, or two attendees, start nothing. The other side is told by email."""
    with _lock:
        intro = _accepted_for(intro_id, by)
        m = intro.meeting
        if m is None:
            raise IntroError("no_meeting", "There is no meeting to cancel.", 409)
        if m.status == "cancelled":
            return intro
        when = now or _now()
        intro = intro.model_copy(update={"meeting": m.model_copy(update={"status": "cancelled", "cancelled_by": by,
                                                                        "updated_at": when}), **_with_email(email)})
        store.intros[intro_id] = intro
    log = logging.getLogger(__name__)
    send_later("send_cancelled", intro, by)
    try:
        from app.platform import waitlist         # here: waitlist imports this module
        waitlist.on_cancel(intro, by, when)
    except Exception:
        log.warning("waitlist did not start for intro %s", intro_id, exc_info=True)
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
