"""Part 4. Fixes from the independent review (A5): shortlist privacy, backup cache, results kept, Nova warm-up, /matches filter."""
from __future__ import annotations

import json
import threading
import uuid

import pytest
from fastapi.testclient import TestClient

from app import agents, matching, people
from app.contracts import AgentCard, Candidate, Conversation, Person, Turn, Verdict, now
from app.main import app
from app.platform import cache, pipeline
from app.platform.store import store

client = TestClient(app)
SECRET = "SECRET-why-from-the-vault"


@pytest.fixture
def world(monkeypatch):
    cards = {"me": AgentCard(person_id="me", summary="me", wants=["ai"], offers=["pm"])}
    for i in range(2):
        cards[f"c{i}"] = AgentCard(person_id=f"c{i}", summary=f"c{i}", wants=["x"], offers=["y"])
    monkeypatch.setattr(store, "cards", cards)
    monkeypatch.setattr(store, "people", {})
    monkeypatch.setattr(store, "conversations", {})
    monkeypatch.setattr(store, "results", {})
    monkeypatch.setattr(people, "search_nova", lambda query, limit=5: [])
    return cards


def _run(rid="run_x", **kw):
    ev = []
    pipeline.run("me", emit=ev.append, k=3, with_nova=False, run_id=rid, **kw)
    return ev


# 1. shortlist privacy
def test_shortlist_event_has_no_why_in_stream_or_replay(world, monkeypatch):
    monkeypatch.setattr(matching, "shortlist", lambda me, pool, k=5: [
        Candidate(person_id=c.person_id, prefilter_score=0.5, why=SECRET) for c in pool][:k])
    ev = _run("run_priv")
    sl = next(e for e in ev if e.type == "shortlist")
    assert SECRET not in json.dumps(sl.data, default=str)
    assert all(set(c) == {"person_id", "prefilter_score"} for c in sl.data["candidates"])
    from app.platform import runs as runlog
    runlog.begin(store.db, "run_old_why", "me", 3, False)       # an older saved run that still carries `why`
    store.db.x("INSERT INTO run_events(run_id, seq, type, data, at) VALUES(?,?,?,?,?)",
               ("run_old_why", 1, "shortlist", json.dumps({"candidates": [{"person_id": "c0", "prefilter_score": 0.5, "why": SECRET}],
                                                          "outside": []}), now().isoformat()))
    store.db.x("UPDATE runs SET status='done', finished_at=? WHERE id=?", (now().isoformat(), "run_old_why"))
    assert SECRET not in client.get("/runs/run_old_why/stream").text


# 2a. card hash covers the API key
def test_person_hash_differs_with_and_without_api_key(monkeypatch):
    p = Person(id="x", display_name="X", source="live", interests=["a"])
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    h0 = cache.person_hash(p)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test-not-real")
    h1 = cache.person_hash(p)
    assert h0 != h1
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-another-value")
    assert cache.person_hash(p) == h1                           # a bool: the value itself never enters the hash


# 2b. backup verdicts are not cached
def _pair_row_count() -> int:
    return store.db.q("SELECT COUNT(*) AS n FROM pair_cache")[0]["n"]


def _conv(a, b, n):
    return Conversation(id="cv_" + uuid.uuid4().hex, a_id=a, b_id=b,
                        turns=[Turn(speaker=a if i % 2 == 0 else b, text=f"t{i}") for i in range(n)])


@pytest.mark.parametrize("turns,va,vb,reasons,cached", [
    (8, 4, 4, ["fit"], True),
    (1, 4, 4, ["fit"], False),            # below Part 2's minimum
    (2, 4, 4, ["fit"], True),             # a normal early stop is a result
    (8, 0, 0, [], False),                 # judge fell back after an error
    (8, 0, 0, ["no fit"], True),          # a real 0 and 0 with reasons is a verdict
])
def test_pair_cache_skips_backup_results(world, monkeypatch, turns, va, vb, reasons, cached):
    monkeypatch.setenv("PAIR_CACHE", "1")
    store.db.x("DELETE FROM pair_cache")
    monkeypatch.setattr(agents, "converse", lambda a, b, max_turns=8, on_turn=None: _conv(a.person_id, b.person_id, turns))
    monkeypatch.setattr(matching, "judge", lambda c, a, b: Verdict(
        a_id=a.person_id, b_id=b.person_id, value_for_a=va, value_for_b=vb, dealbreaker_hit=False,
        evidence=[], first_question="q", reasons=reasons))
    _run("run_bk")
    assert (_pair_row_count() == 2) is cached
    store.db.x("DELETE FROM pair_cache")


# 3. a run of only errors keeps the earlier results
def test_all_error_run_keeps_previous_results(world, monkeypatch):
    pid = client.post("/profiles", data={"consent": True, "name": "Keep", "interests": "cofounder", "cv_text": "PM"}).json()
    tok = {"X-Edit-Token": pid["edit_token"]}
    pid = pid["profile_id"]
    pipeline.run(pid, k=3, with_nova=False)
    before = client.get(f"/profiles/{pid}/matches", headers=tok).json()
    assert before
    monkeypatch.setattr(agents, "converse", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom")))
    ev = []
    pipeline.run(pid, emit=ev.append, k=3, with_nova=False)
    assert ev[-1].type == "done" and ev[-1].data["matches"] == 0 and ev[-1].data["errors"] > 0
    assert client.get(f"/profiles/{pid}/matches", headers=tok).json() == before


# 4. Nova warm-up
@pytest.fixture(autouse=True)
def _fresh_warm_state():
    pipeline._warmed.clear()
    yield
    pipeline._warmed.clear()


def _wait_for_warm_threads():
    for t in [t for t in threading.enumerate() if t.name == "nova-warm"]:
        t.join(5)


def test_profile_warms_the_nova_cache_and_intro_does_not_repeat_it(monkeypatch):
    calls, done = [], threading.Event()

    def fake(query, limit=5):
        calls.append((query, limit))
        done.set()
        return [object()]                                        # something found: the query counts as warmed

    monkeypatch.setattr(people, "search_nova", fake)
    r = client.post("/profiles", data={"consent": True, "name": "Warm", "interests": "ai, design", "cv_text": "PM"}).json()
    assert done.wait(5)
    assert calls[0] == (" ".join(r["card"]["wants"]), pipeline.NOVA_OUTSIDE)
    _wait_for_warm_threads()
    seen = []
    real_warm = pipeline.warm_nova
    monkeypatch.setattr(pipeline, "warm_nova", lambda c: seen.append(real_warm(c)) or seen[-1])
    resp = client.post(f"/profiles/{r['profile_id']}/intro", files={"media": ("a.webm", b"x", "audio/webm")},
                       headers={"X-Edit-Token": r["edit_token"]})
    _wait_for_warm_threads()
    assert resp.status_code == 200 and seen == [False] and len(calls) == 1   # called, same query: skipped


def test_nova_warm_up_failure_is_logged_not_raised_and_can_retry(monkeypatch, caplog):
    monkeypatch.setattr(people, "search_nova", lambda query, limit=5: (_ for _ in ()).throw(RuntimeError("nova down")))
    card = AgentCard(person_id="w2", summary="s", wants=["robots"], offers=[])
    with caplog.at_level("ERROR", logger=pipeline.logger.name):
        assert pipeline.warm_nova(card)
        _wait_for_warm_threads()
    assert any("nova warm-up failed" in r.getMessage() for r in caplog.records)
    assert "robots" not in pipeline._warmed                     # a failed warm-up may run again


def test_empty_nova_answer_is_not_counted_as_warmed(monkeypatch):
    monkeypatch.setattr(people, "search_nova", lambda query, limit=5: [])   # Part 1's answer on failure or timeout
    assert pipeline.warm_nova(AgentCard(person_id="w3", summary="s", wants=["drones"], offers=[]))
    _wait_for_warm_threads()
    assert "drones" not in pipeline._warmed
    assert pipeline._warm_slots.acquire(blocking=False)         # and its slot was given back
    pipeline._warm_slots.release()


def test_nova_warm_up_is_bounded_and_skips_empty_wants(monkeypatch):
    gate, started = threading.Event(), []

    def slow(query, limit=5):
        started.append(query)
        gate.wait(5)
        return []

    monkeypatch.setattr(people, "search_nova", slow)
    assert not pipeline.warm_nova(AgentCard(person_id="e", summary="s", wants=[], offers=[]))
    runs = [pipeline.warm_nova(AgentCard(person_id=f"b{i}", summary="s", wants=[f"q{i}"], offers=[]))
            for i in range(pipeline.WARM_MAX + 3)]
    assert sum(runs) == pipeline.WARM_MAX                       # the rest are skipped, not queued
    gate.set()
    _wait_for_warm_threads()


def test_person_hash_treats_mock_llm_as_offline(monkeypatch):
    p = Person(id="x", display_name="X", source="live", interests=["a"])
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    monkeypatch.delenv("MOCK_LLM", raising=False)
    offline = cache.person_hash(p)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test-not-real")
    monkeypatch.setenv("MOCK_LLM", "1")
    assert cache.person_hash(p) == offline
    monkeypatch.setenv("MOCK_LLM", "0")
    assert cache.person_hash(p) != offline


def test_partial_run_replaces_previous_results(world, monkeypatch):
    """A run with some errors but at least one result replaces the list (only an all-error run keeps the old one)."""
    pid = client.post("/profiles", data={"consent": True, "name": "Part", "interests": "cofounder", "cv_text": "PM"}).json()
    tok = {"X-Edit-Token": pid["edit_token"]}
    pid = pid["profile_id"]
    pipeline.run(pid, k=3, with_nova=False)
    before = client.get(f"/profiles/{pid}/matches", headers=tok).json()
    real = agents.converse
    first = before[0]["b_id"]

    def flaky(a, b, **kw):
        if b.person_id == first:
            raise RuntimeError("boom")
        return real(a, b, **kw)

    monkeypatch.setattr(agents, "converse", flaky)
    ev = []
    pipeline.run(pid, emit=ev.append, k=3, with_nova=False)
    after = client.get(f"/profiles/{pid}/matches", headers=tok).json()
    assert ev[-1].data["errors"] >= 1 and after and first not in {m["b_id"] for m in after}


# 6. /matches hides what the stream hides
def test_matches_endpoint_hides_evidence_and_dealbreaker_hit(monkeypatch):
    r = client.post("/profiles", data={"consent": True, "name": "Priv", "interests": "cofounder", "cv_text": "PM"}).json()
    pid, tok = r["profile_id"], {"X-Edit-Token": r["edit_token"]}
    real = matching.judge
    monkeypatch.setattr(matching, "judge",
                        lambda c, a, b: real(c, a, b).model_copy(update={"evidence": [SECRET], "dealbreaker_hit": True}))
    pipeline.run(pid, k=3, with_nova=False)
    body = client.get(f"/profiles/{pid}/matches", headers=tok).json()
    assert body and SECRET not in json.dumps(body) and "dealbreaker_hit" not in json.dumps(body)
    assert {"a_id", "b_id", "is_match", "score", "conversation_id", "verdict"} <= set(body[0])
