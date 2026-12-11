"""Part 4. The pipeline that joins Parts 1 to 3. Owned by Part 4; it only calls public functions."""
from __future__ import annotations

import logging
import os
import threading
from concurrent.futures import ThreadPoolExecutor
from typing import Callable

from app import agents, matching, people
from app.contracts import DEFAULT_EVENT, AgentCard, MatchResult, Person, RunEvent
from app.platform import cache
from app.platform.store import store

Emit = Callable[[RunEvent], None]

logger = logging.getLogger(__name__)


def _int_env(name: str, default: int) -> int:
    try:
        v = int(os.getenv(name, ""))
    except ValueError:
        return default
    return v if v > 0 else default


MAX_PARALLEL = _int_env("PIPELINE_MAX_PARALLEL", 5)


seed_state = {"status": "pending", "people": 0, "cards_built": 0, "cards_reused": 0, "errors": []}
_seed_lock = threading.Lock()


def card_for(p: Person) -> tuple[AgentCard, bool]:
    """Card for a person, reusing the saved one when the person's data has not changed. Returns (card, reused)."""
    hit = cache.cached_card(p)
    if hit:
        return hit, True
    card = agents.build_card(p)
    cache.save_card(p, card)
    return card, False


def seed() -> None:
    """Safe to repeat. A person whose data has not changed keeps the saved card and build_card is not called.
    A card that fails is recorded in seed_state["errors"] and skipped; the boot goes on.
    Cards are built in parallel but stored in the order Part 1 returned the people."""
    with _seed_lock:
        seed_state.update(status="running", errors=[], cards_built=0, cards_reused=0)
        try:
            attendees = people.load_event_attendees(DEFAULT_EVENT.id)
        except Exception as e:
            seed_state.update(status="error")
            seed_state["errors"].append(str(e)[:200])
            raise

        def build(p: Person):
            try:
                return (p, *card_for(p))       # always the card cached for THIS data, never whatever store.cards holds
            except Exception as e:
                logger.exception("seed: build_card failed for %s", p.id)
                store.cards.pop(p.id, None)
                return p, None, f"{p.id}: {type(e).__name__}: {e}"[:200]

        with ThreadPoolExecutor(max_workers=max(1, MAX_PARALLEL), thread_name_prefix="seed") as ex:
            built = list(ex.map(build, attendees))
        for p, card, reused in built:                       # single thread, input order
            if card is None:
                seed_state["errors"].append(reused)
                continue
            store.people[p.id] = p
            store.cards[p.id] = card
            seed_state["cards_reused" if reused is True else "cards_built"] += 1
        seed_state.update(status="done", people=len(store.people))


def run(person_id: str, emit: Emit = lambda e: None, k: int = 5, with_nova: bool = True,
        cancel: threading.Event | None = None) -> list[MatchResult]:
    lock = threading.Lock()

    def cancelled() -> bool:
        return cancel is not None and cancel.is_set()

    def safe_emit(ev: RunEvent) -> None:
        with lock:
            emit(ev)

    def error(with_id: str | None, stage: str, e: Exception) -> None:
        logger.exception("pipeline %s failed (with=%s)", stage, with_id, exc_info=e)
        data = {"stage": stage, "message": f"{stage} failed"}
        if with_id is not None:
            data["with"] = with_id
        try:
            safe_emit(RunEvent(type="error", data=data))
        except Exception:
            logger.exception("emit of error event failed (stage=%s, with=%s)", stage, with_id)

    errors = 0
    try:
        me = store.cards[person_id]
    except Exception as e:
        error(None, "shortlist", e)
        store.results[person_id] = []
        safe_emit(RunEvent(type="done", data={"matches": 0, "errors": 1}))
        return []
    if with_nova and " ".join(me.wants).strip():
        try:
            for p in people.search_nova(" ".join(me.wants), limit=2):
                store.people[p.id] = p
                store.cards[p.id] = card_for(p)[0]
        except Exception as e:
            errors += 1
            error(None, "nova", e)
    try:
        pool = [c for pid, c in list(store.cards.items()) if pid != person_id]
        cands = matching.shortlist(me, pool, k=k)
    except Exception as e:
        error(None, "shortlist", e)
        store.results[person_id] = []
        safe_emit(RunEvent(type="done", data={"matches": 0, "errors": errors + 1}))
        return []
    safe_emit(RunEvent(type="shortlist", data={"candidates": [c.model_dump() for c in cands]}))

    def task(c) -> tuple[MatchResult | None, bool]:
        """Returns (result, failed). A cancelled task is (None, False)."""
        if cancelled():
            return None, False
        cid = c.person_id
        stage = "converse"
        try:
            other = store.cards[cid]

            def on_turn(t):
                if not cancelled():
                    safe_emit(RunEvent(type="turn", data={"with": cid, **t.model_dump()}))

            conv = agents.converse(me, other, on_turn=on_turn)
            store.conversations[conv.id] = conv
            if cancelled():
                return None, False
            stage = "judge"
            v = matching.judge(conv, me, other)
            safe_emit(RunEvent(type="verdict", data={**v.model_dump(), "with": cid}))
            if cancelled():
                return None, False
            stage = "decide"
            r = matching.decide(v, conv.id)
            safe_emit(RunEvent(type="result", data={**r.model_dump(), "with": cid}))
            return r, False
        except Exception as e:
            error(cid, stage, e)
            return None, True

    with ThreadPoolExecutor(max_workers=max(1, MAX_PARALLEL)) as pool_ex:
        outcomes = list(pool_ex.map(task, cands))
    results = [r for r, _ in outcomes if r is not None]
    errors += sum(1 for _, failed in outcomes if failed)
    results.sort(key=lambda r: (r.is_match, r.score), reverse=True)
    store.results[person_id] = results
    safe_emit(RunEvent(type="done", data={"matches": sum(r.is_match for r in results), "errors": errors}))
    return results
