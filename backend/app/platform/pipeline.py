"""Part 4. The pipeline that joins Parts 1 to 3. Owned by Part 4; it only calls public functions.

Nova profiles (source="nova") never get an agent card or a conversation: they only appear in
Brief.outside as people worth inviting.
"""
from __future__ import annotations

import logging
from typing import Callable

from app import agents, matching, people
from app.contracts import DEFAULT_EVENT, Brief, BriefItem, MatchResult, OutsideItem, RunEvent
from app.platform.store import store

Emit = Callable[[RunEvent], None]
BRIEF_SIZE = 5
log = logging.getLogger(__name__)


def seed() -> None:
    for p in people.load_event_attendees(DEFAULT_EVENT.id):
        store.people[p.id] = p
        if p.source != "nova":
            store.cards[p.id] = agents.build_card(p)


def _pool(person_id: str):
    return [c for pid, c in store.cards.items()
            if pid != person_id and pid in store.people and store.people[pid].source != "nova"]


def _outside(query: str) -> list[OutsideItem]:
    """One live Nova search per run. A failure or an empty result just means no outside list."""
    try:
        found = people.search_nova(query, limit=5)
    except Exception:
        log.exception("search_nova failed; brief goes out without outside")
        return []
    out = []
    for p in found:
        store.people.setdefault(p.id, p)
        out.append(OutsideItem(person_id=p.id, display_name=p.display_name, headline=p.headline,
                               why=str(p.extra.get("why", "")) or f"Found on Nova for: {query}"))
    return out


def build_brief(person_id: str, results: list[MatchResult], outside: list[OutsideItem]) -> Brief:
    """Top BRIEF_SIZE by score. Low scores stay in: the brief is not filtered by is_match."""
    top = sorted(results, key=lambda r: r.score, reverse=True)[:BRIEF_SIZE]
    items = []
    for r in top:
        p = store.people[r.b_id]
        items.append(BriefItem(person_id=p.id, display_name=p.display_name, headline=p.headline, score=r.score,
                               why=r.verdict.reasons, first_question=r.verdict.first_question,
                               conversation_id=r.conversation_id, is_match=r.is_match))
    return Brief(person_id=person_id, items=items, outside=outside)


def run(person_id: str, emit: Emit = lambda e: None, k: int = 5, with_nova: bool = True) -> list[MatchResult]:
    me = store.cards[person_id]
    cands = matching.shortlist(me, _pool(person_id), k=k)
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
    outside = _outside(" ".join(me.wants)) if with_nova else []
    brief = build_brief(person_id, results, outside)
    store.briefs[person_id] = brief
    emit(RunEvent(type="brief", data=brief.model_dump()))
    emit(RunEvent(type="done", data={"matches": sum(r.is_match for r in results), "brief": len(brief.items)}))
    return results
