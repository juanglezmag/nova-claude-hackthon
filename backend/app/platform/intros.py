"""Part 4. Double-yes introductions. Requester says yes by asking, the other side by accepting.

Match id = MatchResult.conversation_id. Cap: at most MAX_PENDING pending requests received per person.
A decline is final in v1: the pair cannot request again. A crossed request (the other side already asked
this person) is treated as the double yes and accepts the existing intro.
accept and decline use the intro id and never look at store.results.
"""
from __future__ import annotations

import threading
import uuid
from datetime import datetime, timezone
from typing import Literal

from app.contracts import MatchResult
from app.platform import auth, events, settings
from app.platform.live import live
from app.platform.models import Intro, IntroError
from app.platform.store import store

__all__ = ["Intro", "IntroError", "MAX_PENDING", "find_match", "request", "accept", "decline", "for_person"]

MAX_PENDING = 4
_lock = threading.Lock()


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _double_yes(pid: str) -> None:
    if events.on_room_screen(pid):                     # the room screen counts the default event only
        live.double_yes()


def find_match(match_id: str) -> MatchResult | None:
    for results in list(store.results.values()):
        for m in results:
            if m.conversation_id == match_id:
                return m
    return None


def _pending_received(to_id: str) -> int:
    return sum(1 for i in store.intros.values() if i.to_id == to_id and i.status == "requested")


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
                _double_yes(by)
                return done
        if existing:
            raise IntroError("already_requested", "An introduction was already requested for this pair.", 409)
        if not auth.has_owner(to_id) and settings.unowned_answer() == "accept":
            # Nobody can sign in for a seeded or simulated attendee: their agent answers at once. A request is only
            # possible on a match, which both agents already said yes to. UNOWNED_ANSWER=none leaves it pending.
            now = _now()
            intro = Intro(id=uuid.uuid4().hex, match_id=match_id, a_id=m.a_id, b_id=m.b_id, score=m.score,
                          first_question=m.verdict.first_question, from_id=by, to_id=to_id,
                          status="accepted", created_at=now, decided_at=now)
            store.intros[intro.id] = intro
            _double_yes(by)
            return intro
        if _pending_received(to_id) >= MAX_PENDING:
            p = store.people.get(to_id)
            name = ((p.display_name if p else "") or to_id)[:60]
            raise IntroError("cap_reached", f"{name} already has {MAX_PENDING} pending requests. Try again later.", 409)
        intro = Intro(id=uuid.uuid4().hex, match_id=match_id, a_id=m.a_id, b_id=m.b_id, score=m.score,
                      first_question=m.verdict.first_question, from_id=by, to_id=to_id,
                      status="requested", created_at=_now())
        store.intros[intro.id] = intro
        return intro


def _decide(intro_id: str, by: str, status: Literal["accepted", "declined"]) -> Intro:
    with _lock:
        intro = store.intros.get(intro_id)
        if intro is None:
            raise IntroError("not_found", "Introduction request not found.", 404)
        if by != intro.to_id:
            raise IntroError("wrong_side", "Only the person who received the request can answer it.", 403)
        if intro.status != "requested":
            raise IntroError("not_pending", f"This request is already {intro.status}.", 409)
        intro = intro.model_copy(update={"status": status, "decided_at": _now()})
        store.intros[intro_id] = intro
        if status == "accepted":
            _double_yes(by)
        return intro


def accept(intro_id: str, by: str) -> Intro:
    return _decide(intro_id, by, "accepted")


def decline(intro_id: str, by: str) -> Intro:
    return _decide(intro_id, by, "declined")


def for_person(pid: str) -> list[Intro]:
    return [i for i in list(store.intros.values()) if pid in (i.from_id, i.to_id)]
