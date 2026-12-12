"""Part 4. GET /event/live: the room screen feed. Anonymous and aggregated (#98): no id, name, turn text or verdict leaves.
A slow screen never slows the pipeline. No sleeps. The counting tests use a private LiveHub: the global one can be moved
by pipeline threads that other tests leave running, so the wiring tests only look at what is unique to their own run."""
from __future__ import annotations

import asyncio
import gc
import json
import time

import pytest

from app import main as main_mod
from app.contracts import MatchResult, Person, RunEvent, Verdict
from app.platform import auth, intros
from app.platform import live as live_mod
from app.platform import runs as runlog
from app.platform.live import LiveHub, live
from app.platform.store import store

SECRET = "SECRET-turn-text-do-not-leak"
NAME = "Zebulon Quarterstaff"


@pytest.fixture
def hub():
    return LiveHub()


def drain(q) -> list[tuple[str, dict]]:
    out = []
    while not q.empty():
        out.append(q.get_nowait())
    return out


def turn(h, run, other, text=SECRET):
    h.observe(run, "turn", {"with": other, "speaker": "A", "text": text})


def result(h, run, other, match):
    h.observe(run, "result", {"with": other, "a_id": "zz_me", "b_id": other, "is_match": match, "score": 0.5,
                              "conversation_id": "conv_" + other, "verdict": {"reasons": [SECRET]}})


def chat(h, run, other, match=False, turns=2):
    for _ in range(turns):
        turn(h, run, other)
    result(h, run, other, match)


def test_feed_never_carries_ids_names_texts_or_verdicts(hub):
    hub.subscribe()
    q = hub.subscribe()
    for o in ("zz_other_1", "zz_other_2"):
        chat(hub, "run_zz", o, match=False)
    chat(hub, "run_zz", "zz_other_3", match=True)
    hub.joined()
    hub.double_yes()
    hub.run_ended("run_zz")
    msgs = drain(q)
    wire = "".join(live_mod._sse(e, d) for e, d in msgs) + json.dumps(hub.snapshot())
    for leak in (SECRET, NAME, "zz_me", "zz_other", "conv_", "run_zz", "reasons", "verdict", "first_question", "a_id", "b_id"):
        assert leak not in wire
    assert {e for e, _ in msgs} <= {"snapshot", "stats", "tick"}
    for e, d in msgs:
        if e == "tick":
            assert set(d) == {"kind", "text", "at"}
        else:
            assert all(isinstance(v, (int, list)) for v in d.values())


def test_a_real_run_object_feeds_the_global_hub_without_leaking(monkeypatch):
    """RunState.emit is the wiring: a fake run with a SECRET turn and a name in its events, read back from the feed."""
    monkeypatch.setitem(store.people, "zz_me", Person(id="zz_me", display_name=NAME, source="live"))
    q = live.subscribe()
    state = runlog.RunState("run_zz_wire", "zz_me", db=store.db)
    state.emit(RunEvent(type="turn", data={"with": "zz_w1", "speaker": "A", "text": SECRET}))
    assert ("run_zz_wire", "zz_w1") in live._talking
    state.emit(RunEvent(type="result", data={"with": "zz_w1", "a_id": "zz_me", "b_id": "zz_w1", "is_match": False,
                                             "score": 0.1, "conversation_id": "conv_x", "verdict": {"reasons": [SECRET]}}))
    assert ("run_zz_wire", "zz_w1") not in live._talking
    wire = "".join(live_mod._sse(e, d) for e, d in drain(q)) + json.dumps(live.snapshot())
    for leak in (SECRET, NAME, "zz_me", "zz_w1", "conv_x", "run_zz_wire"):
        assert leak not in wire
    live.unsubscribe(q)


def _fill(st):
    """A room: four dataset people, one Nova member, one person of another event; 3 no's, 1 match, an old conversation."""
    from datetime import datetime, timezone
    from app.contracts import Conversation
    from app.platform.models import Intro
    for pid, src in (("zz_a", "dataset"), ("zz_b", "dataset"), ("zz_c", "dataset"), ("zz_d", "dataset"), ("zz_e", "dataset"),
                     ("zz_nova", "nova"), ("zz_far", "live")):
        st.people[pid] = Person(id=pid, source=src, display_name=NAME + pid)
    st.event_of["zz_far"] = "ev-test"
    v = Verdict(a_id="zz_a", b_id="zz_b", value_for_a=1, value_for_b=1, dealbreaker_hit=False, evidence=[], first_question="q", reasons=[])
    others = ("zz_b", "zz_c", "zz_d", "zz_e", "zz_nova", "zz_far")
    st.results["zz_a"] = [MatchResult(a_id="zz_a", b_id=o, is_match=o == "zz_e", score=50, verdict=v, conversation_id="c_" + o)
                          for o in others]                           # three room no's, one match, two outside the room
    for o in others:
        st.conversations["c_" + o] = Conversation(id="c_" + o, a_id="zz_a", b_id=o, turns=[])
    st.conversations["c_old"] = Conversation(id="c_old", a_id="zz_a", b_id="zz_b", turns=[])   # its results were replaced since
    iv = Intro(id="i1", match_id="c_zz_e", a_id="zz_a", b_id="zz_e", score=50, first_question="q", from_id="zz_a", to_id="zz_e",
               status="accepted", created_at=datetime.now(timezone.utc))
    st.intros["i1"] = iv
    st.intros["i2"] = iv.model_copy(update={"id": "i2", "status": "requested"})
    st.intros["i3"] = iv.model_copy(update={"id": "i3", "b_id": "zz_far", "to_id": "zz_far"})     # accepted, outside the room


@pytest.fixture
def reopened(tmp_path, monkeypatch):
    """A Store written to a SQLite file, closed, and opened again: what a redeploy sees. It stands in for the global one."""
    from app.platform.store import Store
    path = str(tmp_path / "room.db")
    first = Store(path)
    _fill(first)
    del first
    gc.collect()
    again = Store(path)
    monkeypatch.setenv("EVENTS", "ev-test:test:Test room")
    for name in ("people", "cards", "conversations", "results", "intros", "events", "event_of"):
        monkeypatch.setattr(store, name, getattr(again, name))
    from app.platform import events
    events.ensure()
    return again


def test_a_restart_rebuilds_the_totals_from_the_store(reopened):
    """Conversations and double yeses come back in full. The no's are only those still in store.results (known limit)."""
    for h in (LiveHub(), LiveHub()):                                 # two boots read the same file
        snap = h.snapshot()
        assert (snap["conversations_done"], snap["said_no"], snap["double_yes"], snap["talking"]) == (5, 3, 1, 0)
        assert snap["people"] == 5                                    # not the Nova member, not the other event
        assert snap["conversations_done"] == 5                       # c_zz_nova and c_zz_far are left out
        wire = json.dumps(snap) + "".join(live_mod._sse(e, d) for e, d in [("snapshot", snap)])
        for leak in ("zz_", "c_", NAME):
            assert leak not in wire


def test_a_saved_conversation_still_in_progress_counts_once(reopened):
    h = LiveHub()
    base = h.snapshot()["conversations_done"]
    turn(h, "run_n", "zz_c")                                          # talking ...
    from app.contracts import Conversation
    store.conversations["c_new"] = Conversation(id="c_new", a_id="zz_a", b_id="zz_c", turns=[])   # ... saved, not judged yet
    snap = h.snapshot()
    assert snap["talking"] == 1 and snap["conversations_done"] == base
    assert snap["conversations_done"] + snap["talking"] == base + 1  # what the screen shows: one new conversation
    h.observe("run_n", "result", {"with": "zz_c", "is_match": False, "conversation_id": "c_new"})
    h.observe("run_n", "result", {"with": "zz_c", "is_match": False, "conversation_id": "c_new"})   # a replayed result
    snap = h.snapshot()
    assert (snap["talking"], snap["conversations_done"], snap["said_no"]) == (0, base + 1, 4)


def test_counters_never_go_down(reopened):
    h = LiveHub()
    before = h.snapshot()
    store.results["zz_a"] = []                                        # a new run rewrote the results
    del store.intros["i1"]
    del store.conversations["c_old"]
    for n in (1, 2):                                                  # the same pair again, twice: new conversations each time
        h.observe("run_2", "result", {"with": "zz_d", "is_match": False, "conversation_id": f"c_again{n}"})
    after = h.snapshot()
    for k in ("conversations_done", "said_no", "double_yes"):
        assert after[k] >= before[k], k
    assert after["conversations_done"] == before["conversations_done"] + 2 and after["said_no"] == before["said_no"] + 2


def test_events_carry_the_no_tick_and_no_ids(reopened):
    h = LiveHub()
    q = h.subscribe()
    chat(h, "run_3", "zz_d", match=False)
    h.double_yes()
    msgs = drain(q)
    assert "no" in [t["kind"] for t in h.snapshot()["ticker"]]
    assert h.snapshot()["ticker"][-1]["kind"] == "double_yes"
    assert len(h.snapshot()["ticker"]) <= live_mod.TICKER_KEEP
    wire = json.dumps(h.snapshot()) + "".join(live_mod._sse(e, d) for e, d in msgs)
    for leak in ("zz_", "c_", "conv_", "run_3", NAME):
        assert leak not in wire


def test_people_counts_come_from_the_store(hub, monkeypatch):
    monkeypatch.setattr(store, "people", {
        "d1": Person(id="d1", display_name="x", source="dataset"), "l1": Person(id="l1", display_name="y", source="live"),
        "l2": Person(id="l2", display_name="z", source="live"), "n1": Person(id="n1", display_name="w", source="nova")})
    snap = hub.snapshot()
    assert snap["people"] == 3 and snap["people_live"] == 2          # Nova members are not in the room


def test_turn_count_in_the_ticker(hub):
    turn(hub, "r", "zz_a")
    assert hub.snapshot()["talking"] == 1
    turn(hub, "r", "zz_a")
    turn(hub, "r", "zz_a")
    assert hub.snapshot()["talking"] == 1                    # same conversation: still one
    result(hub, "r", "zz_a", True)
    snap = hub.snapshot()
    assert snap["talking"] == 0 and snap["ticker"][-1]["text"] == "Two agents finished talking · 3 turns"


def test_bursts_of_the_same_sentence_collapse(hub):
    for i in range(15):
        turn(hub, "r", f"zz_{i}")
    assert [t["kind"] for t in hub.snapshot()["ticker"]] == ["talk"]
    assert hub.snapshot()["talking"] == 15                   # the number is exact, only the sentence is thinned


def test_run_end_clears_unfinished_conversations(hub):
    turn(hub, "r", "zz_a")
    hub.run_ended("r")
    assert hub.snapshot()["talking"] == 0


def test_a_slow_client_does_not_slow_the_pipeline(hub):
    slow = hub.subscribe()                                   # never read
    t0 = time.monotonic()
    for i in range(500):
        turn(hub, "r", f"zz_{i}")
        hub.double_yes()
    assert time.monotonic() - t0 < 5
    assert slow.qsize() <= live_mod.QUEUE_MAX
    assert drain(slow)[-1][0] in ("stats", "tick")           # it still holds the most recent messages


def test_endpoint_snapshot_first_then_events_and_cleans_up():
    async def go():
        resp = main_mod.event_live()
        assert resp.media_type == "text/event-stream"
        it = resp.body_iterator
        assert await anext(it) == "retry: 3000\n\n"
        first = await anext(it)
        assert first.startswith("event: snapshot\ndata: ")
        body = json.loads(first.split("data: ", 1)[1])
        assert {"people", "people_live", "runs_active", "talking", "conversations_done", "said_no", "double_yes", "ticker"} <= set(body)
        live.double_yes()
        seen = ""
        for _ in range(5):                                   # other threads may add their own messages first
            seen += await anext(it)
            if "A double yes just happened" in seen:
                break
        assert "event: tick" in seen and "A double yes just happened" in seen
        assert len(live._subs) >= 1
        await it.aclose()
    live.reset()
    asyncio.run(go())
    gc.collect()                                             # the closed stream frees its slot
    assert len(live._subs) == 0


def test_endpoint_busy_answers_503():
    from fastapi import HTTPException
    live.reset()
    qs = [live.subscribe() for _ in range(live_mod.MAX_SUBSCRIBERS)]
    with pytest.raises(HTTPException) as e:
        main_mod.event_live()
    assert e.value.status_code == 503
    live.reset()
    assert qs


def test_heartbeat_when_idle(hub):
    it = hub.stream(heartbeat=0.05)
    next(it), next(it)                                       # retry, snapshot
    assert next(it) == ": ping\n\n"
    it.close()
    assert not hub._subs


def test_joining_a_profile_is_announced_without_the_name():
    from fastapi.testclient import TestClient
    live.reset()
    q = live.subscribe()
    TestClient(main_mod.app).post("/profiles", data={"consent": True, "name": NAME, "interests": "x", "cv_text": "PM"})
    wire = "".join(live_mod._sse(e, d) for e, d in drain(q))
    assert "Someone just joined the room" in wire
    assert NAME not in wire and "Zebulon" not in wire
    live.reset()


def test_double_yes_counts_once_per_accepted_intro_and_only_the_number(monkeypatch):
    monkeypatch.setattr(store, "people", {})
    monkeypatch.setattr(store, "results", {})
    monkeypatch.setattr(store, "intros", {})
    for pid in ("zz_a", "zz_b"):
        store.people[pid] = Person(id=pid, source="nova", display_name=NAME + pid)
        auth.new_token(pid)
    v = Verdict(a_id="zz_a", b_id="zz_b", value_for_a=4, value_for_b=4, dealbreaker_hit=False, evidence=[SECRET],
                first_question=SECRET, reasons=[SECRET])
    store.results["zz_a"] = [MatchResult(a_id="zz_a", b_id="zz_b", is_match=True, score=80, verdict=v, conversation_id="zz_m")]
    live.reset()
    q = live.subscribe()
    intro = intros.request("zz_m", "zz_a")
    assert "double yes" not in "".join(d.get("text", "") for e, d in drain(q) if e == "tick")    # a request is not one
    intros.accept(intro.id, "zz_b")
    msgs = drain(q)
    assert sum(1 for e, d in msgs if e == "tick" and d["text"] == "A double yes just happened") == 1
    wire = "".join(live_mod._sse(e, d) for e, d in msgs)
    assert SECRET not in wire and "zz_" not in wire
    live.reset()


def test_first_touch_is_a_double_yes_for_an_intro_already_stored(reopened):
    """A fresh hub whose first call is the accept of an intro that is already saved as accepted: +1 exactly, not +2."""
    from datetime import datetime, timezone
    from app.platform.models import Intro
    h = LiveHub()
    iv = Intro(id="i9", match_id="c_zz_b", a_id="zz_a", b_id="zz_b", score=5, first_question="q", from_id="zz_a", to_id="zz_b",
               status="accepted", created_at=datetime.now(timezone.utc))
    store.intros["i9"] = iv                                          # intros.accept stores it, then tells the feed
    h.double_yes("i9")                                               # the hub's first touch: the seed already finds i9
    assert h.snapshot()["double_yes"] == 2                           # i1 and i9 once each, not three
    h2 = LiveHub()
    h2.snapshot()                                                    # seeded before the accept
    store.intros["i8"] = iv.model_copy(update={"id": "i8"})
    h2.double_yes("i8")
    h2.double_yes("i8")                                              # reported again: still once
    h2.double_yes("i1")                                              # already accepted when the hub started: not new
    assert h2.snapshot()["double_yes"] == 3                          # i1, i9 and i8
    assert [t["kind"] for t in h2.snapshot()["ticker"]].count("double_yes") == 1      # and one sentence for it


def test_accept_through_intros_on_a_fresh_global_hub_counts_one(monkeypatch):
    from app.platform import intros
    monkeypatch.setattr(store, "people", {})
    monkeypatch.setattr(store, "results", {})
    monkeypatch.setattr(store, "intros", {})
    monkeypatch.setattr(store, "conversations", {})
    for pid in ("zz_a", "zz_b"):
        store.people[pid] = Person(id=pid, source="nova", display_name=pid)
        auth.new_token(pid)
    store.people["zz_a"] = Person(id="zz_a", source="dataset", display_name="a")
    store.people["zz_b"] = Person(id="zz_b", source="dataset", display_name="b")
    v = Verdict(a_id="zz_a", b_id="zz_b", value_for_a=4, value_for_b=4, dealbreaker_hit=False, evidence=[], first_question="q", reasons=[])
    store.results["zz_a"] = [MatchResult(a_id="zz_a", b_id="zz_b", is_match=True, score=80, verdict=v, conversation_id="zz_m")]
    live.reset()                                                     # a restarted process: nothing touched yet
    intro = intros.request("zz_m", "zz_a")
    intros.accept(intro.id, "zz_b")
    assert live.snapshot()["double_yes"] == 1
    live.reset()


def test_two_threads_seeding_at_once_count_once(reopened):
    import threading
    h = LiveHub()
    go = threading.Barrier(2)
    def seed():
        go.wait()
        h.seed()
    ts = [threading.Thread(target=seed) for _ in range(2)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    snap = h.snapshot()
    assert (snap["conversations_done"], snap["said_no"], snap["double_yes"]) == (5, 3, 1)


def test_a_failing_seed_never_breaks_the_feed_and_is_retried_later(monkeypatch, caplog):
    calls = []
    def boom():
        calls.append(1)
        raise RuntimeError("db down: zz_secret_name")
    monkeypatch.setattr(live_mod, "_stored_totals", boom)
    h = LiveHub()
    q = h.subscribe()
    h.joined()
    h.double_yes("i_x")
    h.double_yes("i_x")
    snap = h.snapshot()
    assert snap["double_yes"] == 1 and len(calls) == 1                 # one try inside the retry window
    assert "zz_secret_name" not in caplog.text and "could not be read" in caplog.text
    assert any(e == "tick" and d["kind"] == "join" for e, d in drain(q))
    monkeypatch.setattr(live_mod, "_stored_totals", lambda: ({"c_s"}, set(), {"i_x"}))
    h._retry_at = 0.0                                                  # the window has passed
    assert h.snapshot()["double_yes"] == 1 and h.snapshot()["conversations_done"] == 1   # i_x not counted twice
    monkeypatch.setattr(h, "_changed", lambda: (_ for _ in ()).throw(RuntimeError("publish broke")))
    h.joined()
    h.double_yes("i_y")                                                # nothing propagates
