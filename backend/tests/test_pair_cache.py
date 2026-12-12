"""Part 4. Pair cache (#20): conversaciones y veredictos guardados por pareja de tarjetas. Sin sleeps ni red.
Cada prueba activa la cache (conftest la apaga) y vacia la tabla antes y despues."""
from __future__ import annotations

import threading

import pytest
from fastapi.testclient import TestClient

from app import agents, matching, people
from app.contracts import AgentCard
from app.main import app
from app.platform import cache, pipeline
from app.platform import runs as runlog
from app.platform.store import store

ORIG_CONVERSE = agents.converse
ORIG_JUDGE = matching.judge
ORIG_DECIDE = matching.decide
client = TestClient(app)


@pytest.fixture
def world(monkeypatch):
    cards = {"me": AgentCard(person_id="me", summary="me", wants=["ai"], offers=["pm"])}
    for i in range(3):
        cards[f"c{i}"] = AgentCard(person_id=f"c{i}", summary=f"c{i}", wants=["x"], offers=["y"])
    monkeypatch.setattr(store, "cards", cards)
    monkeypatch.setattr(store, "people", {})
    monkeypatch.setattr(store, "conversations", {})
    monkeypatch.setattr(store, "results", {})
    monkeypatch.setattr(people, "search_nova", lambda query, limit=5: [])
    monkeypatch.setenv("PAIR_CACHE", "1")
    store.db.x("DELETE FROM pair_cache")
    calls = {"converse": [], "judge": [], "decide": 0, "fail_converse": set(), "fail_judge": set()}

    def converse(a, b, max_turns=8, on_turn=None):
        calls["converse"].append(b.person_id)
        if b.person_id in calls["fail_converse"]:
            raise RuntimeError("boom")
        return ORIG_CONVERSE(a, b, max_turns=max_turns, on_turn=on_turn)

    def judge(conv, a, b):
        calls["judge"].append(b.person_id)
        if b.person_id in calls["fail_judge"]:
            raise RuntimeError("boom")
        return ORIG_JUDGE(conv, a, b)

    def decide(v, cid):
        calls["decide"] += 1
        return ORIG_DECIDE(v, cid)

    monkeypatch.setattr(agents, "converse", converse)
    monkeypatch.setattr(matching, "judge", judge)
    monkeypatch.setattr(matching, "decide", decide)
    yield calls, cards
    store.db.x("DELETE FROM pair_cache")


def _run(rid: str):
    ev = []
    pipeline.run("me", emit=ev.append, k=3, with_nova=False, run_id=rid)
    return ev


def _shape(ev):
    return [(e.type, e.data.get("with")) for e in ev]


def test_real_prompts_never_get_ask_from_the_card_or_the_interview_vault(world, monkeypatch):
    """Run the actual dialogue wrapper, turn loop and mediator prompt builders. No model or network."""
    from app.agents import conversation, debrief
    from app.interview.card import CardItem, InterviewCard
    from app.matching import mediator, vault
    from app.platform import parts

    _, cards = world
    cards["me"].ask = ["I can start in January 2087"]
    hidden = "My shift begins at six"
    saved = InterviewCard(person_id="c0", items=[CardItem(id="a", tier="ask", category="other", text=hidden)])
    vault.put_card(saved, "")
    prompts, reflections, scores, briefs = [], [], [], []

    def turn(client, model, system, messages, left_s):
        prompts.append(system)
        return conversation.TurnOut(text="Can we meet?", decision="yes"), 1, 1, 0

    def reflect(conv, a, b):
        reflections.extend(debrief.user_message(conv, c) for c in (a, b))
        return {}

    def judge(conv, a, b):
        scores.append(mediator.scorer_input(conv, a, b))
        mediator.write_pair(conv, a, b)
        return ORIG_JUDGE(conv, a, b)

    monkeypatch.setenv("PART2_DEBRIEF", "1")
    monkeypatch.setattr(agents, "converse", parts.real("converse", "converse"))
    monkeypatch.setattr(conversation, "make_client", object)
    monkeypatch.setattr(conversation, "_call_retrying", turn)
    monkeypatch.setattr(debrief, "run_for", reflect)
    monkeypatch.setattr(matching, "judge", judge)
    monkeypatch.setattr(mediator.claude_client, "ask", lambda model, system, user, schema: briefs.append(user))
    try:
        assert vault.get("c0").ask[0].text == hidden and not cards["c0"].ask
        emitted = _run("run_private")
        assert len(briefs) == len(scores) == 3 and len(reflections) == 6 and len(prompts) >= 6
        assert len([e for e in emitted if e.type == "result"]) == 3
        assert cards["me"].ask == ["I can start in January 2087"]  # owner data remains intact
        for text in prompts + reflections + scores + briefs + [e.model_dump_json() for e in emitted]:
            assert hidden not in text and "2087" not in text
    finally:
        vault.delete("c0")


def test_second_run_makes_no_calls_and_emits_the_same_events(world):
    calls, _ = world
    first = _run("run_p1")
    assert len(calls["converse"]) == 3 and len(calls["judge"]) == 3
    second = _run("run_p2")
    assert len(calls["converse"]) == 3 and len(calls["judge"]) == 3        # nothing new
    assert sorted(_shape(second)) == sorted(_shape(first))
    for cid in ("c0", "c1", "c2"):                                         # per candidate, same order of types
        assert [t for t, w in _shape(second) if w == cid] == [t for t, w in _shape(first) if w == cid]
    assert second[-1].type == "done" and second[-1].data == first[-1].data
    r1 = [e.data for e in first if e.type == "result"]
    r2 = [e.data for e in second if e.type == "result"]
    assert sorted((d["with"], d["score"], d["is_match"]) for d in r1) == sorted((d["with"], d["score"], d["is_match"]) for d in r2)


def test_decide_is_called_again_on_a_hit(world):
    calls, _ = world
    _run("run_d1")
    assert calls["decide"] == 3
    _run("run_d2")
    assert calls["decide"] == 6


def test_a_hit_gets_a_new_conversation_id_that_resolves(world):
    first, second = _run("run_i1"), _run("run_i2")
    ids1 = {e.data["conversation_id"] for e in first if e.type == "result"}
    ids2 = {e.data["conversation_id"] for e in second if e.type == "result"}
    assert len(ids2) == 3 and not ids1 & ids2
    for cid in ids2:
        assert client.get(f"/conversations/{cid}").status_code == 200
        assert cid in store.conversations


def test_the_run_log_marks_cached_stages_with_zero_tokens(world):
    _run("run_l1")
    _run("run_l2")
    s1, s2 = runlog.summary("run_l1"), runlog.summary("run_l2")
    assert s1["cached"] is False and s2["cached"] is True
    assert s2["input_tokens"] == 0 and s2["output_tokens"] == 0
    assert s2["stages"]["converse"]["cached"] == 3 and s2["stages"]["judge"]["cached"] == 3
    assert s2["stages"]["converse"]["models"] == [] and "cache" not in s2["models"]
    assert s1["stages"]["converse"]["cached"] == 0


def test_changing_a_card_invalidates_only_that_pair(world):
    calls, cards = world
    _run("run_c1")
    cards["c1"] = cards["c1"].model_copy(update={"offers": ["something else"]})
    _run("run_c2")
    assert calls["converse"][3:] == ["c1"]


def test_changing_my_card_invalidates_all(world):
    calls, cards = world
    _run("run_m1")
    cards["me"] = cards["me"].model_copy(update={"wants": ["other"]})
    _run("run_m2")
    assert len(calls["converse"]) == 6


def test_turn_limit_and_mock_mode_are_part_of_the_key(world, monkeypatch):
    _, cards = world
    a, b = cards["me"], cards["c0"]
    base = cache.pair_key(a, b, 8)
    assert cache.pair_key(a, b, 6) != base
    assert cache.pair_key(b, a, 8) != base                                  # ordered: a speaks first
    monkeypatch.setenv("MOCK_PARTS", "cards")                               # converse and judge no longer mocked
    assert cache.pair_key(a, b, 8) != base


def test_changing_the_mock_mode_makes_the_next_run_call_again(world, monkeypatch):
    calls, _ = world
    _run("run_k1")
    monkeypatch.setenv("MOCK_PARTS", "cards")
    _run("run_k2")
    assert len(calls["converse"]) == 6


def test_pair_cache_off_always_calls(world, monkeypatch):
    calls, _ = world
    monkeypatch.setenv("PAIR_CACHE", "0")
    _run("run_o1")
    _run("run_o2")
    assert len(calls["converse"]) == 6 and len(calls["judge"]) == 6
    assert store.db.q("SELECT COUNT(*) AS n FROM pair_cache")[0]["n"] == 0


def test_a_failed_conversation_is_not_cached(world):
    calls, _ = world
    calls["fail_converse"].add("c1")
    first = _run("run_f1")
    assert [e.data["stage"] for e in first if e.type == "error"] == ["converse"]
    calls["fail_converse"].clear()
    _run("run_f2")
    assert calls["converse"][3:] == ["c1"]                                  # c0 and c2 hit, c1 is live


def test_a_failed_judge_is_not_cached(world):
    calls, _ = world
    calls["fail_judge"].add("c2")
    _run("run_j1")
    calls["fail_judge"].clear()
    _run("run_j2")
    assert calls["judge"][3:] == ["c2"] and calls["converse"][3:] == ["c2"]


def test_a_judge_that_times_out_is_not_cached(world, monkeypatch):
    calls, _ = world
    monkeypatch.setenv("PART_TIMEOUT_S", "0.05")
    release, left = threading.Event(), threading.Event()

    def hung(conv, a, b):
        calls["judge"].append(b.person_id)
        if b.person_id == "c0":
            release.wait(timeout=5)                                         # outlives PART_TIMEOUT_S
            try:
                return ORIG_JUDGE(conv, a, b)
            finally:
                left.set()
        return ORIG_JUDGE(conv, a, b)

    monkeypatch.setattr(matching, "judge", hung)
    first = _run("run_t1")
    assert any(e.type == "error" and e.data["with"] == "c0" and e.data["stage"] == "judge" for e in first)
    release.set()
    assert left.wait(timeout=5)                                             # the late thread is over before we look
    assert store.db.q("SELECT COUNT(*) AS n FROM pair_cache WHERE b_id='c0'")[0]["n"] == 0
    monkeypatch.setenv("PART_TIMEOUT_S", "60")

    def plain(conv, a, b):
        calls["judge"].append(b.person_id)
        return ORIG_JUDGE(conv, a, b)

    monkeypatch.setattr(matching, "judge", plain)
    n = len(calls["converse"])
    _run("run_t2")
    assert calls["converse"][n:] == ["c0"]                                  # c1 and c2 hit, c0 is live


def test_the_public_verdict_filter_still_applies_on_a_hit(world):
    _run("run_v1")
    second = _run("run_v2")
    assert [e for e in second if e.type == "verdict"]
    for e in second:
        if e.type == "verdict":
            assert "evidence" not in e.data and "dealbreaker_hit" not in e.data


def test_pair_cache_survives_in_the_table_and_is_derived(world):
    from app.platform import db
    assert "pair_cache" in db.DERIVED_TABLES
    _run("run_s1")
    assert store.db.q("SELECT COUNT(*) AS n FROM pair_cache")[0]["n"] == 3


def test_a_cancel_during_the_replay_stops_it(world):
    _run("run_x1")
    store.conversations.clear()
    cancel = threading.Event()
    ev = []

    def emit(e):
        ev.append(e)
        if e.type == "turn":
            cancel.set()

    pipeline.run("me", emit=emit, k=3, with_nova=False, cancel=cancel, run_id="run_x2")
    assert not [e for e in ev if e.type in ("verdict", "result")]
    assert len([e for e in ev if e.type == "turn"]) <= 3                    # one turn per candidate at most
    assert len(store.conversations) == 0 and ev[-1].type == "done"


def test_the_run_deadline_cuts_a_slow_replay(world, monkeypatch):
    _run("run_w1")
    store.conversations.clear()
    monkeypatch.setenv("REPLAY_TURN_DELAY_MS", "50000")                     # the wait ends when the run is abandoned
    monkeypatch.setenv("RUN_TIMEOUT_S", "0.3")
    ev = _run("run_w2")
    assert not [e for e in ev if e.type in ("verdict", "result")]
    assert sorted(e.data["with"] for e in ev if e.type == "error") == ["c0", "c1", "c2"]
    assert ev[-1].type == "done" and len(store.conversations) == 0


def test_an_unreadable_row_is_a_miss(world):
    calls, _ = world
    _run("run_u1")
    store.db.x("UPDATE pair_cache SET conversation='not json'")
    ev = _run("run_u2")
    assert len(calls["converse"]) == 6 and ev[-1].type == "done" and ev[-1].data["errors"] == 0
    assert len(_run("run_u3")) and len(calls["converse"]) == 6              # the rewritten rows hit again


def test_a_cache_read_that_raises_goes_live_and_never_fails_the_candidate(world, monkeypatch):
    calls, _ = world

    def boom(key):
        raise RuntimeError("db gone")

    monkeypatch.setattr(cache, "get_pair", boom)
    ev = _run("run_r1")
    assert len(calls["converse"]) == 3 and ev[-1].data["errors"] == 0
    assert len([e for e in ev if e.type == "result"]) == 3


def test_reversed_pair_is_a_different_entry_through_the_pipeline(world):
    calls, _ = world
    _run("run_a1")
    ev = []
    pipeline.run("c0", emit=ev.append, k=3, with_nova=False, run_id="run_a2")
    n = lambda a, b: store.db.q("SELECT COUNT(*) AS n FROM pair_cache WHERE a_id=? AND b_id=?", (a, b))[0]["n"]   # noqa: E731
    assert n("me", "c0") == 1 and n("c0", "me") == 1
    assert "me" in calls["converse"][3:]                                    # the reverse order was not a hit


def test_the_fingerprint_covers_every_file_not_only_code(tmp_path, monkeypatch, world):
    root = tmp_path / "app"
    for d in ("agents", "matching"):
        (root / d).mkdir(parents=True)
        (root / d / "x.py").write_text("X = 1\n")
    (root / "agents" / "prompt.yaml").write_text("role: a\n")
    (root / "contracts.py").write_text("C = 1\n")
    (root / "platform").mkdir()
    (root / "platform" / "fakes.py").write_text("F = 1\n")
    monkeypatch.setattr(cache, "APP_DIR", root)
    _, cards = world
    cache.code_fingerprint.cache_clear()
    try:
        before = cache.pair_key(cards["me"], cards["c0"], 8)
        (root / "agents" / "prompt.yaml").write_text("role: b\n")
        cache.code_fingerprint.cache_clear()
        assert cache.pair_key(cards["me"], cards["c0"], 8) != before
        mid = cache.pair_key(cards["me"], cards["c0"], 8)
        (root / "matching" / "rubric.yaml").write_text("new: 1\n")
        cache.code_fingerprint.cache_clear()
        assert cache.pair_key(cards["me"], cards["c0"], 8) != mid
    finally:
        cache.code_fingerprint.cache_clear()


def test_any_env_var_with_model_in_its_name_changes_the_key(world, monkeypatch):
    _, cards = world
    before = cache.pair_key(cards["me"], cards["c0"], 8)
    monkeypatch.setenv("CLAUDE_JUDGE_MODEL_NAME", "other")
    assert cache.pair_key(cards["me"], cards["c0"], 8) != before


def test_prune_pairs_deletes_old_rows_only(world):
    _run("run_z1")
    store.db.x("UPDATE pair_cache SET created_at='2020-01-01T00:00:00+00:00' WHERE b_id='c0'")
    assert cache.prune_pairs() == 1
    assert store.db.q("SELECT COUNT(*) AS n FROM pair_cache")[0]["n"] == 2


def test_cached_is_true_only_when_every_converse_and_judge_stage_is_cached(world):
    _run("run_y1")
    _run("run_y2")
    assert runlog.summary("run_y2")["cached"] is True
    store.db.x("UPDATE run_stages SET model='fake' WHERE run_id='run_y2' AND stage='judge' AND with_id='c0'")
    assert runlog.summary("run_y2")["cached"] is False


def test_with_nova_flag_reaches_the_run(world, monkeypatch):
    seen = []
    from app.platform.runs import runs
    orig = runs.start
    monkeypatch.setattr(runs, "start", lambda pid, k=5, with_nova=True: seen.append(with_nova) or orig(pid, k=k, with_nova=with_nova))
    r = client.post("/profiles/me/runs?with_nova=0")
    assert r.status_code == 200 and seen == [False]
    client.get(f"/runs/{r.json()['run_id']}/stream")


def test_a_live_profile_pair_is_never_saved(world, monkeypatch):
    monkeypatch.setenv("PAIR_CACHE", "1")
    from app.platform.store import store
    store.db.x("DELETE FROM pair_cache")
    pid = client.post("/profiles", data={"consent": True, "name": "Live", "interests": "cofounder", "cv_text": "PM"}).json()["profile_id"]
    pipeline.run(pid, emit=lambda e: None, k=3, with_nova=False)
    assert store.db.q("SELECT COUNT(*) AS n FROM pair_cache")[0]["n"] == 0


def test_with_nova_false_never_searches_nova(world, monkeypatch):
    from app import people
    from app.platform.store import store

    def boom(*a, **k):
        raise AssertionError("search_nova called with with_nova=0")
    monkeypatch.setattr(people, "search_nova", boom)
    r = client.post("/profiles/me/runs?with_nova=0")
    rid = r.json()["run_id"]
    assert "event: done" in client.get(f"/runs/{rid}/stream").text
    assert store.db.q("SELECT with_nova FROM runs WHERE id=?", (rid,))[0]["with_nova"] == 0


def test_hourly_prune_also_drops_old_pairs(monkeypatch):
    from app.platform import runs as runlog
    from app.platform.store import store
    store.db.x("INSERT OR REPLACE INTO pair_cache(key, a_id, b_id, conversation, verdict, created_at) VALUES('old-88', 'a', 'b', '{}', '{}', '2000-01-01T00:00:00+00:00')")
    monkeypatch.setattr(runlog.RunManager, "_pruned_at", -1e9)
    runlog.runs._maybe_prune()
    assert not store.db.q("SELECT 1 FROM pair_cache WHERE key='old-88'")


def test_pair_key_follows_the_vault_of_both_sides(monkeypatch):
    """Ask #130: vault ask items reach converse outside the stored card, and the judge reads the vault; both count."""
    from app.interview.card import CardItem, InterviewCard
    from app.matching import vault
    monkeypatch.delenv("PART3_STATE", raising=False)
    vault._reset()
    a = AgentCard(person_id="va", summary="a", wants=["x"], offers=["y"])
    b = AgentCard(person_id="vb", summary="b", wants=["x"], offers=["y"])
    k0 = cache.pair_key(a, b, 8)
    vault.put_card(InterviewCard(person_id="vb", items=[CardItem(id="k", tier="ask", category="offer", text="Intro to a CTO")]), "", None)
    k1 = cache.pair_key(a, b, 8)
    vault.put_card(InterviewCard(person_id="va", items=[CardItem(id="s", tier="secret", category="goal", text="Selling my company")]), "", None)
    k2 = cache.pair_key(a, b, 8)
    assert len({k0, k1, k2}) == 3 and cache.pair_key(a, b, 8) == k2
    vault._reset()


def test_an_unreadable_vault_never_replays(monkeypatch):
    from app.matching import vault

    def boom(pid):
        raise RuntimeError("vault down")
    monkeypatch.setattr(vault, "get", boom)
    a = AgentCard(person_id="va", summary="a", wants=["x"], offers=["y"])
    b = AgentCard(person_id="vb", summary="b", wants=["x"], offers=["y"])
    assert cache.pair_key(a, b, 8) != cache.pair_key(a, b, 8)
