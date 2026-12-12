"""BEER4 (#337): the highlights are made in the background. The model is a stub: no Claude call."""
import threading
import time

import pytest
from fastapi.testclient import TestClient

from app.contracts import AgentCard, Conversation, MatchResult, Person, Verdict
from app.main import app
from app.people import highlights as hl
from app.platform import auth, erase, events, tombstone
from app.platform import runs as runlog
from app.platform.models import Highlight
from app.platform.store import store

client = TestClient(app)
REAL = ["They both hum while they code.", "You both love jazz.", "Bruno once got lost in his own game."]


class Model:
    """Stands in for highlights._llm: counts the calls per conversation and can be held or made to fail."""

    def __init__(self):
        self.calls: list[str] = []
        self.entered, self.release = threading.Event(), threading.Event()
        self.release.set()
        self.fail: Exception | bool = False
        self.now = self.peak = 0
        self._lock = threading.Lock()

    def __call__(self, conversation, cards, client=None):
        with self._lock:
            self.calls.append(conversation.id)
            self.now += 1
            self.peak = max(self.peak, self.now)
        self.entered.set()
        self.release.wait(5)
        with self._lock:
            self.now -= 1
        if isinstance(self.fail, Exception):
            raise self.fail
        if self.fail:
            return None
        return [hl._Item(kind=k, text=t) for k, t in zip(("funny", "common", "curious"), REAL)]


def idle():
    """Waits until the background queue is empty."""
    end = time.monotonic() + 5
    while time.monotonic() < end:
        if not any(t.name.startswith("highlights") or t.name.endswith("-beer") for t in threading.enumerate()):
            return
        time.sleep(0.005)
    raise AssertionError("the highlights queue did not end")


@pytest.fixture
def model(monkeypatch):
    for name in ("people", "conversations", "results", "intros", "edit_tokens", "cards", "highlights", "event_of"):
        monkeypatch.setattr(store, name, {})
    tombstone._reset()
    monkeypatch.setattr(erase, "_part3", lambda pid: None)
    monkeypatch.setattr(hl, "_retry_at", {})
    monkeypatch.setattr(hl, "use_mock", lambda: False)
    m = Model()
    monkeypatch.setattr(hl, "_llm", m)
    for pid in ("A", "B", "C"):
        person(pid)
    yield m
    m.release.set()
    idle()
    tombstone._reset()


def person(pid, source="live"):
    store.people[pid] = Person(id=pid, source=source, display_name=pid)
    store.cards[pid] = AgentCard(person_id=pid, summary="s", wants=[], offers=[], style="")


def add(cid, a="A", b="B", blocked=False):
    store.conversations[cid] = Conversation(id=cid, a_id=a, b_id=b, turns=[])
    v = Verdict(a_id=a, b_id=b, value_for_a=2, value_for_b=2, dealbreaker_hit=blocked, evidence=[], first_question="",
                reasons=[])
    r = MatchResult(a_id=a, b_id=b, conversation_id=cid, score=40, is_match=False, verdict=v)
    store.results[a] = [*store.results.get(a, []), r]
    return r


def texts(pid="A"):
    r = client.get(f"/profiles/{pid}/beer", headers={"X-Edit-Token": auth.new_token(pid)})
    assert r.status_code == 200
    return {c["conversation_id"]: [h["text"] for h in c["highlights"]] for c in r.json()}


def test_first_open_does_not_wait_for_the_model_and_a_later_open_shows_the_real_ones(model):
    for n in range(12):
        add(f"c{n}")
    model.release.clear()                                     # the model hangs: the tab still answers
    assert texts() == {}                                      # BEER5 (#352): nothing fun yet, so nothing shown yet
    assert texts("B") == texts()                              # more opens while it works: nothing is asked twice
    assert store.highlights == {}
    model.release.set()
    idle()
    assert texts() == {f"c{n}": REAL for n in range(12)}
    assert sorted(model.calls) == sorted(f"c{n}" for n in range(12))
    assert 1 < model.peak <= hl.WORKERS


def test_old_spanish_highlights_show_until_the_english_ones_are_made(model):
    add("c")
    old = [Highlight(kind=k, text=t) for k, t in (("funny", "Uno."), ("common", "Dos."), ("curious", "Tres."))]
    store.highlights["c"] = old
    model.fail = True
    assert texts() == {"c": ["Uno.", "Dos.", "Tres."]}
    idle()
    assert texts() == {"c": ["Uno.", "Dos.", "Tres."]} and model.calls == ["c"]
    model.fail = False
    hl._retry_at.clear()
    texts()
    idle()
    assert texts() == {"c": REAL} and texts() == {"c": REAL} and model.calls == ["c", "c"]


def test_a_failed_call_is_not_repeated_on_every_poll(model, monkeypatch):
    add("c")
    for failure in (True, ValueError("not JSON: private text")):
        model.fail = failure
        model.calls.clear()
        hl._retry_at.clear()
        for _ in range(3):
            assert texts() == {}                              # BEER5 (#352): generic lines are not shown
            idle()
        assert model.calls == ["c"] and store.highlights == {}
    model.fail = False
    hl._retry_at["c"] = time.monotonic() - 1                  # the pause is over
    texts()
    idle()
    assert texts() == {"c": REAL}


def test_a_worker_that_cannot_start_never_breaks_the_tab(model, monkeypatch):
    add("c")
    with monkeypatch.context() as m:
        def no_thread(self):
            raise RuntimeError("can't start new thread")
        m.setattr(threading.Thread, "start", no_thread)
        hl.prepare(["c"])
    assert hl._workers == 0 and model.calls == []
    hl.prepare([])                                            # the next call picks up what was waiting
    idle()
    assert model.calls == ["c"] and "c" in store.highlights


def test_the_mock_never_asks_the_model(model, monkeypatch):
    add("c")
    monkeypatch.setattr(hl, "use_mock", lambda: True)
    hl.prepare(["c"])
    assert hl.warm("A") == 1
    assert model.calls == [] and not hl._pending and [h.text for h in store.highlights["c"]] == [h.text for h in hl.FIXED]


# ---- the end of a run ----------------------------------------------------------------------------------------------

def test_only_listed_conversations_are_prepared(model, monkeypatch):
    for pid, source in (("stand", "live"), ("seeded", "dataset"), ("other", "dataset")):
        person(pid, source)
    monkeypatch.setattr(events, "stand_ids", lambda rec: ["stand"])
    add("person"), add("seeded", b="seeded"), add("stand", b="stand"), add("blocked", b="C", blocked=True)
    add("no_live", a="seeded", b="other")                     # scripts/warm.sh: nobody opens that tab
    for pid in ("A", "seeded", "stand"):
        hl.warm(pid)
    idle()
    assert sorted(model.calls) == ["person", "seeded"]


def finished(state):
    end = time.monotonic() + 10
    while state.running and time.monotonic() < end:
        time.sleep(0.005)
    assert not state.running
    return [e.type for e in state.events]


def test_a_run_prepares_them_after_done_without_waiting(model, monkeypatch):
    person("seeded", "dataset")
    monkeypatch.setattr(events, "stand_ids", lambda rec: [])
    model.release.clear()
    kinds = finished(runlog.RunManager().start("A", with_nova=False))
    assert kinds[-1] == "done" and "error" not in kinds       # the run is over while the model still hangs
    assert model.entered.wait(5) and store.highlights == {}
    model.release.set()
    idle()
    made = sorted(model.calls)
    assert made == sorted(r.conversation_id for r in store.results["A"])
    assert all(t == REAL for t in texts().values()) and sorted(model.calls) == made


def test_a_warm_up_and_the_tab_at_once_ask_once(model):
    add("c")
    model.release.clear()
    hl.warm("A")
    assert model.entered.wait(5)
    texts(), hl.warm("A"), texts()
    model.release.set()
    idle()
    assert model.calls == ["c"]


def test_a_failure_there_never_reaches_the_run(model, monkeypatch):
    def boom(*a):
        raise RuntimeError("boom")
    monkeypatch.setattr(hl, "prepare", boom)
    state = runlog.RunManager().start("A", with_nova=False)
    kinds = finished(state)
    idle()
    assert kinds[-1] == "done" and "error" not in kinds and state.status == "done"


# ---- erase ---------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("gone", ["A", "B"])
def test_highlights_being_written_when_a_person_is_erased_are_not_saved(model, gone):
    add("c")
    model.release.clear()
    hl.prepare(["c"])
    assert model.entered.wait(5)
    erase.erase_profile(gone)
    model.release.set()
    idle()
    assert store.highlights == {} and not hl._pending and not hl._retry_at


def test_the_row_is_not_saved_between_the_tombstone_and_the_delete(model):
    """The erase has marked the person but not reached the conversation yet: the write is refused already."""
    add("c")
    model.release.clear()
    hl.prepare(["c"])
    assert model.entered.wait(5)
    tombstone.mark("B")
    model.release.set()
    idle()
    assert "c" in store.conversations and store.highlights == {}


def test_a_queued_conversation_of_an_erased_person_is_never_asked(model, monkeypatch):
    monkeypatch.setattr(hl, "WORKERS", 1)
    add("first", b="C"), add("second", b="B")
    model.release.clear()
    hl.prepare(["first", "second"])
    assert model.entered.wait(5)
    erase.erase_profile("B")
    model.release.set()
    idle()
    assert model.calls == ["first"] and list(store.highlights) == ["first"]
