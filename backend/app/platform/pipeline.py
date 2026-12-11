"""Part 4. The pipeline that joins Parts 1 to 3. Owned by Part 4; it only calls public functions."""
from __future__ import annotations

from typing import Callable

from app import agents, matching, people
from app.contracts import DEFAULT_EVENT, MatchResult, RunEvent
from app.platform.store import store

Emit = Callable[[RunEvent], None]


def seed() -> None:
    for p in people.load_event_attendees(DEFAULT_EVENT.id):
        store.people[p.id] = p
        store.cards[p.id] = agents.build_card(p)


def run(person_id: str, emit: Emit = lambda e: None, k: int = 5, with_nova: bool = True) -> list[MatchResult]:
    me = store.cards[person_id]
    if with_nova:
        for p in people.search_nova(" ".join(me.wants), limit=2):
            store.people[p.id] = p
            store.cards[p.id] = agents.build_card(p)
    pool = [c for pid, c in store.cards.items() if pid != person_id]
    cands = matching.shortlist(me, pool, k=k)
    emit(RunEvent(type="shortlist", data={"candidates": [c.model_dump() for c in cands]}))
    results = []
    for c in cands:
        other = store.cards[c.person_id]
        conv = agents.converse(me, other, on_turn=lambda t, cid=c.person_id: emit(RunEvent(type="turn", data={"with": cid, **t.model_dump()})))
        store.conversations[conv.id] = conv
        v = matching.judge(conv, me, other)
        emit(RunEvent(type="verdict", data=v.model_dump()))
        r = matching.decide(v, conv.id)
        emit(RunEvent(type="result", data=r.model_dump()))
        store.matches[r.id] = r
        results.append(r)
    results.sort(key=lambda r: (r.is_match, r.score), reverse=True)
    store.results[person_id] = results
    emit(RunEvent(type="done", data={"matches": sum(r.is_match for r in results)}))
    return results
