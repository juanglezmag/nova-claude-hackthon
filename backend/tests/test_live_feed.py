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


def test_totals_come_from_the_store_and_survive_a_restart(hub, monkeypatch):
    """Conversations, no's and double yeses are the saved totals of the event, not memory: a new hub (a deploy) shows the same."""
    from datetime import datetime, timezone
    from app.contracts import Conversation
    from app.platform.models import Intro
    for name in ("people", "results", "conversations", "intros"):
        monkeypatch.setattr(store, name, {})
    ids = ("zz_a", "zz_b", "zz_c", "zz_d", "zz_e")
    for pid in ids:
        store.people[pid] = Person(id=pid, source="dataset", display_name=pid)
    v = Verdict(a_id="zz_a", b_id="zz_b", value_for_a=1, value_for_b=1, dealbreaker_hit=False, evidence=[], first_question="q", reasons=[])
    store.results["zz_a"] = [MatchResult(a_id="zz_a", b_id=o, is_match=o == "zz_e", score=50, verdict=v, conversation_id="c_" + o)
                             for o in ids[1:]]                       # three no's, one match
    for o in ids[1:]:
        store.conversations["c_" + o] = Conversation(id="c_" + o, a_id="zz_a", b_id=o, turns=[])
    store.conversations["c_old"] = Conversation(id="c_old", a_id="zz_a", b_id="zz_b", turns=[])   # an older run, results since replaced
    store.intros["i1"] = Intro(id="i1", match_id="c_zz_e", a_id="zz_a", b_id="zz_e", score=50, first_question="q", from_id="zz_a",
                               to_id="zz_e", status="accepted", created_at=datetime.now(timezone.utc))
    store.intros["i2"] = store.intros["i1"].model_copy(update={"id": "i2", "status": "requested"})
    turn(hub, "run_1", "zz_x")                                       # one still going
    for h in (hub, LiveHub()):
        snap = h.snapshot()
        assert (snap["conversations_done"], snap["said_no"], snap["double_yes"]) == (5, 3, 1)
    assert hub.snapshot()["talking"] == 1
    kinds = [t["kind"] for t in hub.snapshot()["ticker"]]
    assert kinds == ["talk"] and len(hub.snapshot()["ticker"]) <= live_mod.TICKER_KEEP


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
    TestClient(main_mod.app).post("/profiles", data={"name": NAME, "interests": "x", "cv_text": "PM"})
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
