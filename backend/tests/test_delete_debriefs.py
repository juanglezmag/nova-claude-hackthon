"""Delete my profile also drops Part 2's in-memory debriefs (#149). No Claude, no network."""
import pytest

from app.agents import debrief as dbr
from app.contracts import AgentCard, Person
from app.platform import erase, tombstone
from app.platform import runs as runlog
from app.platform.store import store


@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    for name in ("people", "cards", "conversations", "results", "intros", "edit_tokens", "connector_tokens"):
        monkeypatch.setattr(store, name, {})
    for t in ("runs", "run_events", "run_stages", "pair_cache"):
        store.db.x(f"DELETE FROM {t}")
    monkeypatch.setattr(runlog.runs, "_runs", {})
    monkeypatch.setattr(runlog.runs, "_active", {})
    tombstone._reset()
    dbr.clear()
    yield
    dbr.clear()


def person(pid):
    store.people[pid] = Person(id=pid, source="live", display_name=pid)
    store.cards[pid] = AgentCard(person_id=pid, summary="s", wants=[], offers=[], style="")


def keep(cid, a, b):
    d = {"interest": 4, "what_my_human_gets": "x", "concern": "y", "would_meet": True, "evidence_turns": []}
    assert dbr._remember(cid, {a: d, b: d}, (1, 1), (a, b))


def test_both_sides_gone_others_stay():
    for p in ("A", "B", "C", "D"):
        person(p)
    keep("c-ab", "A", "B")
    keep("c-cd", "C", "D")
    erase.erase_profile("A")
    assert dbr.for_conversation("c-ab") == {}           # B's debrief is about A too
    assert dbr.last_usage("c-ab") == (0, 0)
    assert set(dbr.for_conversation("c-cd")) == {"C", "D"}


def test_second_delete_is_fine():
    person("A")
    person("B")
    keep("c-ab", "A", "B")
    erase.erase_profile("A")
    erase.erase_profile("A")
    assert dbr.for_conversation("c-ab") == {}


def test_forget_error_does_not_stop_the_delete(monkeypatch):
    person("A")
    person("B")

    def boom(pid):
        raise RuntimeError("x")

    monkeypatch.setattr(dbr, "forget", boom)
    erase.erase_profile("A")
    assert "A" not in store.people and "A" not in store.cards
    assert tombstone.is_erased("A")
