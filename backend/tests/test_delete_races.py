"""D7 round 2: delete my profile while runs are going, runs of others that name me, Part 3's vault, tombstone.
No sleeps: a held `converse` is released by an Event, and runs are awaited on their Condition."""
from __future__ import annotations

import threading

import pytest
from fastapi.testclient import TestClient

from app import agents, people
from app.contracts import AgentCard, Person
from app.main import app
from app.platform import auth, erase, tombstone
from app.platform import runs as runlog
from app.platform.runs import runs
from app.platform.store import store

client = TestClient(app)
ORIG_CONVERSE = agents.converse


@pytest.fixture(autouse=True)
def world(monkeypatch):
    for name in ("people", "cards", "conversations", "results", "intros", "edit_tokens", "connector_tokens"):
        monkeypatch.setattr(store, name, {})
    for t in ("runs", "run_events", "run_stages", "pair_cache"):
        store.db.x(f"DELETE FROM {t}")
    tombstone._reset()
    monkeypatch.setattr(runlog.runs, "_runs", {})
    monkeypatch.setattr(runlog.runs, "_active", {})
    monkeypatch.setattr(runlog.runs, "_cancels", {})
    monkeypatch.setattr(people, "search_nova", lambda query, limit=5: [])
    monkeypatch.setenv("PAIR_CACHE", "1")
    held: list[threading.Event] = []
    yield held
    for h in held:
        h.set()
    for s in list(runs._runs.values()):
        _wait(s)
    for t in threading.enumerate():              # a run that forget() dropped from the registry is not in _runs:
        if t.name.startswith("run_"):            # wait for its thread, or it writes after the tombstones are reset
            t.join(5)
    tombstone._reset()


def _wait(state, timeout: float = 5.0) -> None:
    with state.cond:
        state.cond.wait_for(lambda: state.status != "running", timeout=timeout)


def person(pid, source="live"):
    store.people[pid] = Person(id=pid, source=source, display_name=pid)
    store.cards[pid] = AgentCard(person_id=pid, summary="s", wants=[], offers=[], style="")
    return auth.new_token(pid)


def hold_converse(monkeypatch, held, entered: threading.Event, only: str | None = None):
    """converse waits for `release` when it involves `only` (an id), after the first turn."""
    release = threading.Event()
    held.append(release)

    def f(a, b, max_turns=8, on_turn=None):
        def turn(t):
            if on_turn:
                on_turn(t)
            if only in (a.person_id, b.person_id):
                entered.set()
                release.wait(timeout=5)
        return ORIG_CONVERSE(a, b, max_turns=max_turns, on_turn=turn)
    monkeypatch.setattr(agents, "converse", f)
    return release


def has(text: str, pid: str) -> bool:
    return f'"{pid}"' in text


def table_text(sql: str) -> str:
    return " ".join(str(v) for r in store.db.q(sql) for v in tuple(r))


# ---- 1. Part 3's vault ---------------------------------------------------------------------------------------------

def test_the_vault_entry_goes_with_the_profile(monkeypatch):
    from app.interview.card import CardItem, InterviewCard
    from app.matching import vault
    monkeypatch.delenv("PART3_STATE", raising=False)
    vault._reset()
    token = person("A")
    card = InterviewCard(person_id="A", items=[CardItem(id="s1", text="thinking of leaving my company", tier="secret", category="other")])
    vault.put_card(card, "public")
    assert vault.get("A") is not None
    assert client.delete("/profiles/A", headers={"X-Edit-Token": token}).status_code == 204
    assert vault.get("A") is None
    vault._reset()


def test_a_failing_vault_is_500_keeps_the_token_and_a_retry_finishes(monkeypatch):
    from app.matching import vault
    token = person("A")
    calls = []
    def boom(pid):
        calls.append(pid)
        raise RuntimeError("disk")
    monkeypatch.setattr(vault, "delete", boom)
    assert client.delete("/profiles/A", headers={"X-Edit-Token": token}).status_code == 500
    assert "A" in store.edit_tokens                                   # kept: the owner can retry
    assert not auth.is_owner("A", token)                              # but A is erased for everything else
    monkeypatch.setattr(vault, "delete", lambda pid: calls.append("ok"))
    assert client.delete("/profiles/A", headers={"X-Edit-Token": token}).status_code == 204
    assert "A" not in store.people and "A" not in store.edit_tokens and calls[-1] == "ok"


def test_erase_calls_the_interview_forget_when_part_3_has_it(monkeypatch):
    import types
    seen = []
    fake = types.ModuleType("app.interview.routes")
    fake.forget = seen.append
    monkeypatch.setitem(__import__("sys").modules, "app.interview.routes", fake)
    erase._part3("A")
    assert seen == ["A"]


# ---- 2. runs of others that name the deleted profile ------------------------------------------------------------------

def test_a_run_of_b_with_a_as_candidate_loses_a_everywhere(world, monkeypatch):
    tokenA = person("A")
    person("B")
    person("C")
    state = runs.start("B", with_nova=False)
    _wait(state)
    stream = client.get(f"/runs/{state.id}/stream").text
    assert has(stream, "A") and has(table_text("SELECT data FROM run_events"), "A")     # the run really names A
    store.db.x("INSERT INTO run_stages(run_id, stage, with_id, duration_ms) VALUES(?,?,?,?)", (state.id, "converse", "A", 1))
    assert client.delete("/profiles/A", headers={"X-Edit-Token": tokenA}).status_code == 204
    after = client.get(f"/runs/{state.id}/stream").text
    assert not has(after, "A")
    assert not has(table_text("SELECT data FROM run_events"), "A")
    assert store.db.q("SELECT 1 FROM run_stages WHERE with_id='A'") == []
    assert has(after, "C") and "done" in after                  # the rest of B's run is still there
    shortlist = next(e for e in runs.get(state.id).events if e.type == "shortlist")
    assert [c["person_id"] for c in shortlist.data["candidates"]] == ["C"]


# ---- 3 + 4. no 409, no races -----------------------------------------------------------------------------------------

def test_delete_while_my_own_run_is_going_is_204_and_nothing_of_mine_remains(world, monkeypatch):
    tokenA = person("A")
    person("B")
    entered = threading.Event()
    release = hold_converse(monkeypatch, world, entered, only="A")
    state = runs.start("A", with_nova=False)
    assert entered.wait(5)
    assert client.delete("/profiles/A", headers={"X-Edit-Token": tokenA}).status_code == 204
    release.set()
    _wait(state)
    assert state.status != "running"
    assert "A" not in store.people and "A" not in store.results and "A" not in store.edit_tokens
    assert store.db.q("SELECT 1 FROM runs WHERE person_id='A'") == []
    assert store.db.q("SELECT 1 FROM run_events") == [] or not has(table_text("SELECT data FROM run_events"), "A")
    assert store.db.q("SELECT 1 FROM run_stages WHERE with_id='A'") == []
    assert not any("A" in (c.a_id, c.b_id) for c in store.conversations.values())
    assert store.db.q("SELECT 1 FROM pair_cache WHERE a_id='A' OR b_id='A'") == []


def test_delete_a_while_b_is_running_with_a_as_candidate_leaves_nothing_of_a(world, monkeypatch):
    tokenA = person("A")
    person("B")
    entered = threading.Event()
    release = hold_converse(monkeypatch, world, entered, only="A")
    state = runs.start("B", with_nova=False)
    assert entered.wait(5)
    assert client.delete("/profiles/A", headers={"X-Edit-Token": tokenA}).status_code == 204
    release.set()
    _wait(state)
    assert state.status == "done"                               # B's run was not touched, it just finished
    assert not any("A" in (c.a_id, c.b_id) for c in store.conversations.values())
    assert store.db.q("SELECT 1 FROM pair_cache WHERE a_id='A' OR b_id='A'") == []
    assert not any("A" in (r.a_id, r.b_id) for r in store.results.get("B", []))
    assert not has(client.get(f"/runs/{state.id}/stream").text, "A")
    assert not has(table_text("SELECT data FROM run_events"), "A")
    assert store.db.q("SELECT 1 FROM run_stages WHERE with_id='A'") == []


def test_no_run_can_start_for_a_deleted_profile():
    token = person("A")
    assert client.delete("/profiles/A", headers={"X-Edit-Token": token}).status_code == 204
    assert client.post("/profiles/A/runs").status_code == 404
    assert client.get("/profiles/A/run").status_code == 404
    with pytest.raises(runlog.ProfileGone):                      # even if the card were somehow still there
        runs.start("A")


def test_the_tombstone_survives_a_restart():
    token = person("A")
    client.delete("/profiles/A", headers={"X-Edit-Token": token})
    assert store.db.q("SELECT id FROM erased_ids")[0]["id"] == "A"
    tombstone._ids.clear()
    tombstone.load()
    assert tombstone.is_erased("A")


def test_a_late_begin_does_not_bring_a_deleted_profiles_run_row_back():
    tombstone.mark("A")
    runlog.begin(store.db, "r9", "A", 5, False)
    assert store.db.q("SELECT 1 FROM runs") == []


# ---- each guard on its own (the layers above overlap, so these pin one each) ---------------------------------------

def test_forget_sets_the_cancel_event_of_the_run_in_flight(world, monkeypatch):
    person("A")
    person("B")
    entered = threading.Event()
    hold_converse(monkeypatch, world, entered, only="A")
    state = runs.start("A", with_nova=False)
    assert entered.wait(5)
    cancel = runs._cancels[state.id]
    assert not cancel.is_set()
    runs.forget("A")
    assert cancel.is_set()


def test_emit_drops_events_of_a_deleted_profile_and_events_that_name_one():
    from app.contracts import RunEvent
    person("A")
    person("B")
    mine = runlog.RunState("r_b", "B")
    tombstone.mark("A")
    mine.emit(RunEvent(type="turn", data={"with": "A", "text": "hi"}))
    mine.emit(RunEvent(type="turn", data={"with": "C", "text": "hi"}))
    gone = runlog.RunState("r_a", "A")
    gone.emit(RunEvent(type="turn", data={"with": "C", "text": "hi"}))
    assert [e.data["with"] for e in mine.events] == ["C"] and gone.events == []
    assert [r["run_id"] for r in store.db.q("SELECT run_id FROM run_events")] == ["r_b"]


def _delete_between(monkeypatch, target: str, hook_on: str):
    """Mark `target` as deleted at the exact point where the pipeline has just checked and is about to write."""
    from app.platform import pipeline
    if hook_on == "converse-stage":
        orig = runlog.stage
        monkeypatch.setattr(runlog, "stage", lambda db, rid, name, *a, **k: (tombstone.mark(target) if name == "converse" else None, orig(db, rid, name, *a, **k))[1])
    else:
        monkeypatch.setattr(pipeline, "_fallback_verdict", lambda conv, v: (tombstone.mark(target), False)[1])


def test_a_conversation_is_not_saved_if_the_candidate_is_deleted_right_before(world, monkeypatch):
    person("A")
    person("B")
    _delete_between(monkeypatch, "A", "converse-stage")
    state = runs.start("B", with_nova=False)
    _wait(state)
    assert not any("A" in (c.a_id, c.b_id) for c in store.conversations.values())


def test_a_pair_is_not_cached_if_a_person_is_deleted_right_before(world, monkeypatch):
    person("A", "dataset")                  # live profiles are never cached, so the pair would be cached only for these
    person("B", "dataset")
    _delete_between(monkeypatch, "A", "pair")
    state = runs.start("B", with_nova=False)
    _wait(state)
    assert store.db.q("SELECT 1 FROM pair_cache WHERE a_id='A' OR b_id='A'") == []


# ---- round 3 -----------------------------------------------------------------------------------------------------------

def test_scrub_keeps_every_position_and_a_connected_reader_gets_everything_else(world, monkeypatch):
    tokenA = person("A")
    person("B")
    person("C")
    state = runs.start("B", with_nova=False)
    _wait(state)
    before = [(e.type, "A" in str(e.data)) for e in state.events]
    n = len(state.events)
    got = []
    gen = state.stream(after=0, heartbeat=0.05)
    for chunk in gen:                                    # a reader already connected, half way through the log
        if chunk.startswith(("retry", ":")):
            continue
        got.append(chunk)
        if len(got) == 1:
            break
    assert client.delete("/profiles/A", headers={"X-Edit-Token": tokenA}).status_code == 204
    got += [c for c in gen if not c.startswith((":", "retry"))]
    assert len(got) == n and "event: done" in got[-1]                     # all events and the done
    assert len(runs.get(state.id).events) == n
    rows = store.db.q("SELECT seq, type FROM run_events WHERE run_id=? ORDER BY seq", (state.id,))
    assert [r["seq"] for r in rows] == list(range(1, n + 1))
    redacted_seqs = [r["seq"] for r in rows if r["type"] == "redacted"]
    assert redacted_seqs and all(t not in ("done", "shortlist") for (t, _), r in zip(before, rows) if r["type"] == "redacted")
    assert not has(table_text("SELECT data FROM run_events"), "A")
    assert not has("".join(got), "A") or got[0].count('"A"')          # only what was read before the delete may name A
    resumed = client.get(f"/runs/{state.id}/stream?after={n - 2}").text
    assert f"id: {n - 1}\n" in resumed and f"id: {n}\n" in resumed and f"id: {n - 2}\n" not in resumed
    assert "event: done" in resumed


def test_emit_filters_a_deleted_candidate_out_of_a_shortlist():
    from app.contracts import RunEvent
    tombstone.mark("A")
    st = runlog.RunState("r1", "B")
    st.emit(RunEvent(type="shortlist", data={"candidates": [{"person_id": "A"}, {"person_id": "C"}]}))
    assert st.events[0].data["candidates"] == [{"person_id": "C"}]


def test_is_owner_is_false_for_a_deleted_profile_but_the_delete_still_accepts_the_token():
    token = person("A")
    assert auth.is_owner("A", token)
    tombstone.mark("A")
    assert not auth.is_owner("A", token)
    auth.require_owner_to_erase("A", token)
    with pytest.raises(Exception):
        auth.require_owner("A", token)


def test_delete_during_an_intro_in_flight_does_not_bring_the_person_back(monkeypatch):
    from app import interview
    from app.contracts import IntroResult
    token = person("A")
    store.people["A"] = store.people["A"].model_copy(update={"source": "live"})
    entered, release = threading.Event(), threading.Event()
    def slow(data, ctype):
        entered.set()
        release.wait(5)
        return IntroResult(transcript="hello", style="warm")
    monkeypatch.setattr(interview, "intro_from_media", slow)
    monkeypatch.setattr(agents, "build_card", lambda p: AgentCard(person_id=p.id, summary="new", wants=[], offers=[], style=""))
    out = {}
    t = threading.Thread(target=lambda: out.setdefault("r", client.post(
        "/profiles/A/intro", files={"media": ("a.webm", b"x" * 10, "audio/webm")}, headers={"X-Edit-Token": token})))
    t.start()
    assert entered.wait(5)
    assert client.delete("/profiles/A", headers={"X-Edit-Token": token}).status_code == 204
    release.set()
    t.join(5)
    assert out["r"].status_code == 404
    assert "A" not in store.people and "A" not in store.cards
