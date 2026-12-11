"""Part 4. Topes de tiempo, registro de ejecuciones, reconexion con Last-Event-ID, /runs/{id}, /metrics y poda.
Sin sleeps: la sincronia se fuerza con threading.Event y Condition.wait_for con timeout de red de seguridad.
Cada parte simulada que se retiene (Hold) se libera y se espera a que termine en el teardown, asi ningun hilo
de prueba escribe despues de acabar el test."""
from __future__ import annotations

import importlib
import threading
import uuid
from datetime import timedelta
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app import agents, matching, people
from app import main as main_mod
from app.contracts import AgentCard, Person, now
from app.main import app
from app.platform import pipeline, usage
from app.platform import runs as runlog
from app.platform.runs import runs
from app.platform.store import store

ORIG_CONVERSE = agents.converse
ORIG_JUDGE = matching.judge
ORIG_DECIDE = matching.decide
ORIG_SHORTLIST = matching.shortlist
ORIG_BUILD = agents.build_card

client = TestClient(app)


class Hold:
    """Parte retenida por una prueba. Se aparca en `with hold:` hasta que la prueba la libera.
    `entered` marca que la llamada empezo; `left` que ha vuelto del todo (tras sus propios emit)."""

    def __init__(self) -> None:
        self.release = threading.Event()
        self.entered = threading.Event()
        self.left = threading.Event()

    def __enter__(self) -> "Hold":
        self.entered.set()
        self.release.wait(timeout=5)
        return self

    def __exit__(self, *exc) -> bool:
        self.left.set()
        return False


@pytest.fixture
def world(monkeypatch):
    cards = {"me": AgentCard(person_id="me", summary="me", wants=["ai"], offers=["pm"])}
    for i in range(3):
        cards[f"c{i}"] = AgentCard(person_id=f"c{i}", summary=f"c{i}", wants=["x"], offers=["y"])
    held: list[Hold] = []
    monkeypatch.setattr(store, "cards", cards)
    monkeypatch.setattr(store, "people", {})
    monkeypatch.setattr(store, "conversations", {})
    monkeypatch.setattr(store, "results", {})
    monkeypatch.setattr(people, "search_nova", lambda query, limit=5: [])
    runs._active.clear()

    def hold() -> Hold:
        h = Hold()
        held.append(h)
        return h

    yield SimpleNamespace(cards=cards, hold=hold)

    for h in held:                                   # liberar y esperar: ningun hilo escribe tras el test
        h.release.set()
    for h in held:
        if h.entered.is_set():
            assert h.left.wait(timeout=5), "a held part never returned"
    leaked = [s.id for s in list(runs._runs.values()) if s.status == "running" and not _finished(s)]
    assert not leaked, f"runs still writing after the test: {leaked}"


def _finished(state, timeout: float = 5.0) -> bool:
    with state.cond:
        return state.cond.wait_for(lambda: state.status != "running", timeout=timeout)


def _blocks(text):
    return [b for b in text.split("\n\n") if b.strip() and not b.startswith(("retry", ":"))]


def _ids(text):
    return [int(line[4:]) for b in _blocks(text) for line in b.splitlines() if line.startswith("id: ")]


def _of(events, *types):
    return [e for e in events if e.type in types]


def _count(sql, args=()):
    return store.db.q(sql, args)[0]["n"]


def _slow_converse(hold: Hold, only: str | None = None):
    def f(a, b, max_turns=8, on_turn=None):
        if only is None or b.person_id == only:
            with hold:
                return ORIG_CONVERSE(a, b, max_turns=max_turns, on_turn=on_turn)
        return ORIG_CONVERSE(a, b, max_turns=max_turns, on_turn=on_turn)
    return f


# 1. Topes de tiempo

def test_part_timeout_on_converse_emits_error_with_stage_and_with_then_done(world, monkeypatch):
    monkeypatch.setenv("PART_TIMEOUT_S", "0.2")
    hold = world.hold()
    monkeypatch.setattr(agents, "converse", _slow_converse(hold, only="c0"))
    events = []
    results = pipeline.run("me", emit=events.append, k=3, with_nova=False)
    hold.release.set()
    assert hold.left.wait(timeout=5)
    assert events[-1].type == "done"
    assert events[-1].data == {"matches": 2, "errors": 1}
    assert [e.data for e in _of(events, "error")] == [{"stage": "converse", "message": "converse timed out", "with": "c0"}]
    assert len(results) == 2
    assert not [e for e in events if e.data.get("with") == "c0" and e.type != "error"]


def test_part_timeout_on_judge_and_decide(world, monkeypatch):
    monkeypatch.setenv("PART_TIMEOUT_S", "0.2")
    hold = world.hold()

    def slow_judge(conv, a, b):
        if b.person_id == "c1":
            with hold:
                return ORIG_JUDGE(conv, a, b)
        return ORIG_JUDGE(conv, a, b)

    monkeypatch.setattr(matching, "judge", slow_judge)
    events = []
    pipeline.run("me", emit=events.append, k=3, with_nova=False)
    hold.release.set()
    assert hold.left.wait(timeout=5)
    assert [(e.data["stage"], e.data["with"]) for e in _of(events, "error")] == [("judge", "c1")]
    assert events[-1].type == "done"

    hold2 = world.hold()

    def slow_decide(v, cid):
        if v.b_id == "c2":
            with hold2:
                return ORIG_DECIDE(v, cid)
        return ORIG_DECIDE(v, cid)

    monkeypatch.setattr(matching, "judge", ORIG_JUDGE)
    monkeypatch.setattr(matching, "decide", slow_decide)
    events = []
    pipeline.run("me", emit=events.append, k=3, with_nova=False)
    hold2.release.set()
    assert hold2.left.wait(timeout=5)
    assert [(e.data["stage"], e.data["with"]) for e in _of(events, "error")] == [("decide", "c2")]
    assert events[-1].type == "done"


@pytest.mark.parametrize("point", ["search_nova", "build_card", "shortlist", "converse"])
def test_run_timeout_covers_every_step_and_ends_with_a_run_error_then_done(world, monkeypatch, point):
    """RUN_TIMEOUT_S is one budget for search_nova, the Nova card, the shortlist and the candidates."""
    monkeypatch.setenv("RUN_TIMEOUT_S", "0.2")
    monkeypatch.setenv("PART_TIMEOUT_S", "30")         # el plazo de la ejecucion salta antes
    hold = world.hold()
    if point == "search_nova":
        def search(query, limit=5):
            with hold:
                return []
        monkeypatch.setattr(people, "search_nova", search)
    elif point == "build_card":
        n1 = Person(id="n1", source="nova", display_name="Nova Uno")
        monkeypatch.setattr(people, "search_nova", lambda query, limit=5: [n1])

        def build(p):
            if p.id == "n1":
                with hold:
                    return ORIG_BUILD(p)
            return ORIG_BUILD(p)
        monkeypatch.setattr(agents, "build_card", build)
    elif point == "shortlist":
        def shortlist(me, pool, k=5):
            with hold:
                return ORIG_SHORTLIST(me, pool, k=k)
        monkeypatch.setattr(matching, "shortlist", shortlist)
    else:
        monkeypatch.setattr(agents, "converse", _slow_converse(hold, only="c1"))

    events = []
    pipeline.run("me", emit=events.append, k=3, with_nova=True)
    assert hold.entered.is_set(), "the test never reached the step it holds"
    before = len(events)
    hold.release.set()
    assert hold.left.wait(timeout=5)
    assert len(events) == before                       # lo que vuelve despues no se emite
    assert events[-1].type == "done"
    assert [e.type for e in events].count("done") == 1
    errors = _of(events, "error")                      # one error, named after the step that ran out of time
    assert len(errors) == 1 and errors[0].data["stage"] in {"nova", "shortlist", "converse", "run"}
    assert "timed out" in errors[0].data["message"]
    assert events[-1].data["errors"] >= 1


def test_a_timed_out_candidate_gets_an_error_and_never_a_result_later(world, monkeypatch):
    monkeypatch.setenv("PART_TIMEOUT_S", "0.2")
    hold = world.hold()

    def slow_judge(conv, a, b):
        if b.person_id == "c1":
            with hold:
                return ORIG_JUDGE(conv, a, b)
        return ORIG_JUDGE(conv, a, b)

    monkeypatch.setattr(matching, "judge", slow_judge)
    events = []
    pipeline.run("me", emit=events.append, k=3, with_nova=False)
    before = len(events)
    hold.release.set()
    assert hold.left.wait(timeout=5)
    assert len(events) == before
    mine = [e for e in events if e.data.get("with") == "c1"]
    assert [e.type for e in mine if e.type in ("result", "error")] == ["error"]
    assert [e.data["stage"] for e in mine if e.type == "error"] == ["judge"]


def test_a_decided_candidate_whose_decide_timed_out_gets_no_result(world, monkeypatch):
    monkeypatch.setenv("PART_TIMEOUT_S", "0.2")
    hold = world.hold()

    def slow_decide(v, cid):
        if v.b_id == "c2":
            with hold:
                return ORIG_DECIDE(v, cid)
        return ORIG_DECIDE(v, cid)

    monkeypatch.setattr(matching, "decide", slow_decide)
    events = []
    pipeline.run("me", emit=events.append, k=3, with_nova=False)
    before = len(events)
    hold.release.set()
    assert hold.left.wait(timeout=5)
    assert len(events) == before
    mine = [e for e in events if e.data.get("with") == "c2"]
    assert "result" not in [e.type for e in mine]
    assert [e.data["stage"] for e in mine if e.type == "error"] == ["decide"]


def test_a_part_that_returns_after_the_run_ended_writes_no_stage_and_changes_no_status(world, monkeypatch):
    monkeypatch.setenv("PART_TIMEOUT_S", "0.2")
    hold = world.hold()

    def slow_judge(conv, a, b):
        if b.person_id == "c1":
            with hold:
                return ORIG_JUDGE(conv, a, b)
        return ORIG_JUDGE(conv, a, b)

    monkeypatch.setattr(matching, "judge", slow_judge)
    rid = "run_late_" + uuid.uuid4().hex[:8]
    events = []
    pipeline.run("me", emit=events.append, k=3, with_nova=False, run_id=rid)
    assert events[-1].type == "done"
    rows_before = _count("SELECT COUNT(*) AS n FROM run_stages WHERE run_id=?", (rid,))
    status_before = [dict(r) for r in store.db.q("SELECT status, finished_at, matches, errors FROM runs WHERE id=?", (rid,))]
    hold.release.set()
    assert hold.left.wait(timeout=5)
    assert _count("SELECT COUNT(*) AS n FROM run_stages WHERE run_id=?", (rid,)) == rows_before
    assert [dict(r) for r in store.db.q("SELECT status, finished_at, matches, errors FROM runs WHERE id=?", (rid,))] == status_before


def test_a_timed_out_run_never_overwrites_the_results_of_a_newer_run(world, monkeypatch):
    monkeypatch.setenv("RUN_TIMEOUT_S", "0.5")
    monkeypatch.setenv("PART_TIMEOUT_S", "30")
    hold = world.hold()
    hanging = {"on": True}

    def conv(a, b, max_turns=8, on_turn=None):
        if hanging["on"] and b.person_id == "c1":
            with hold:
                return ORIG_CONVERSE(a, b, max_turns=max_turns, on_turn=on_turn)
        return ORIG_CONVERSE(a, b, max_turns=max_turns, on_turn=on_turn)

    monkeypatch.setattr(agents, "converse", conv)
    old = []
    pipeline.run("me", emit=old.append, k=3, with_nova=False, run_id="run_old_" + uuid.uuid4().hex[:6])
    assert old[-1].type == "done" and old[-1].data["errors"] == 1
    assert hold.entered.is_set()
    hanging["on"] = False
    pipeline.run("me", emit=lambda e: None, k=3, with_nova=False, run_id="run_new_" + uuid.uuid4().hex[:6])
    fresh = [r.model_dump() for r in store.results["me"]]
    assert len(fresh) == 3
    hold.release.set()
    assert hold.left.wait(timeout=5)
    assert [r.model_dump() for r in store.results["me"]] == fresh


# 2. Registro de ejecuciones

def test_two_posts_return_the_same_run_while_it_is_in_flight(world, monkeypatch):
    hold = world.hold()
    monkeypatch.setattr(agents, "converse", _slow_converse(hold))
    a = client.post("/profiles/me/runs").json()
    b = client.post("/profiles/me/runs").json()
    assert a["run_id"] == b["run_id"]
    assert a["status"] == "running" and a["stream"] == f"/runs/{a['run_id']}/stream"
    hold.release.set()
    text = client.get(a["stream"]).text
    assert _blocks(text)[-1].startswith("event: done")
    c = client.post("/profiles/me/runs").json()           # ya terminada: una nueva
    assert c["run_id"] != a["run_id"]
    client.get(c["stream"])


def test_a_new_run_beyond_max_runs_gets_429_and_frees_up_after_they_end(world, monkeypatch):
    hold = world.hold()
    monkeypatch.setattr(agents, "converse", _slow_converse(hold))
    assert sum(s.status == "running" for s in runs._runs.values()) == 0, "runs from earlier tests still in flight"
    started = [client.post(f"/profiles/{p}/runs") for p in ("me", "c0", "c1", "c2")]
    assert all(r.status_code == 200 for r in started)
    assert len({r.json()["run_id"] for r in started}) == 4
    for r in started:                                     # cada pool ya fijado (shortlist) antes del quinto perfil
        st = runs.get(r.json()["run_id"])
        with st.cond:
            assert st.cond.wait_for(lambda: any(e.type == "shortlist" for e in st.events), timeout=5)
    world.cards["c3"] = AgentCard(person_id="c3", summary="c3", wants=["x"], offers=["y"])
    assert client.post("/profiles/c3/runs").status_code == 429
    again = client.post("/profiles/me/runs")               # la de un perfil en vuelo sigue siendo la misma
    assert again.status_code == 200 and again.json()["run_id"] == started[0].json()["run_id"]
    hold.release.set()
    for r in started:
        assert _finished(runs.get(r.json()["run_id"]))
    ok = client.post("/profiles/c3/runs")
    assert ok.status_code == 200
    assert _finished(runs.get(ok.json()["run_id"]))


def test_post_unknown_profile_is_404(world):
    assert client.post("/profiles/nobody/runs").status_code == 404
    assert client.get("/runs/run_nope/stream").status_code == 404
    assert client.get("/runs/run_nope").status_code == 404


def test_every_event_has_an_id_and_reconnect_does_not_repeat(world):
    rid = client.post("/profiles/me/runs").json()["run_id"]
    full = client.get(f"/runs/{rid}/stream")
    assert full.headers["x-run-id"] == rid
    assert full.headers["cache-control"] == "no-cache"
    ids = _ids(full.text)
    assert ids == list(range(1, len(ids) + 1)) and len(ids) >= 3
    mid = ids[len(ids) // 2]
    rest = client.get(f"/runs/{rid}/stream", headers={"Last-Event-ID": str(mid)})
    assert _ids(rest.text) == [i for i in ids if i > mid]
    assert _blocks(rest.text)[-1].startswith("event: done")
    assert client.get(f"/runs/{rid}/stream", headers={"Last-Event-ID": str(ids[-1])}).status_code == 204


def test_legacy_run_endpoint_reconnect_follows_latest_run_and_never_starts_one(world):
    first = client.get("/profiles/me/run")
    ids = _ids(first.text)
    n_runs = len(runs._runs)
    rest = client.get("/profiles/me/run", headers={"Last-Event-ID": str(ids[1])})
    assert _ids(rest.text) == ids[2:]
    assert client.get("/profiles/me/run", headers={"Last-Event-ID": str(ids[-1])}).status_code == 204
    assert len(runs._runs) == n_runs


def test_legacy_reconnect_for_a_profile_without_runs_is_204_and_starts_nothing(world):
    world.cards["c4"] = AgentCard(person_id="c4", summary="c4", wants=["x"], offers=["y"])
    before_rows = _count("SELECT COUNT(*) AS n FROM runs")
    before_mem = len(runs._runs)
    r = client.get("/profiles/c4/run", headers={"Last-Event-ID": "3"})
    assert r.status_code == 204
    assert _count("SELECT COUNT(*) AS n FROM runs") == before_rows
    assert len(runs._runs) == before_mem
    assert runs.latest("c4") is None


def test_disconnecting_does_not_cancel_the_run(world, monkeypatch):
    """TestClient buffers the whole body, so the disconnect is simulated on the stream generator itself."""
    hold = world.hold()
    monkeypatch.setattr(agents, "converse", _slow_converse(hold))
    state = runs.start("me")
    gen = state.stream(after=0, heartbeat=0.01)
    try:
        for block in gen:
            if block.startswith("event: shortlist"):      # dos bloques leidos: retry y el primer evento
                break
    finally:
        gen.close()                                       # el cliente se va con la ejecucion a medias
    assert state.status == "running"
    hold.release.set()
    assert _finished(state)
    assert state.status == "done"
    assert state.events[-1].type == "done"
    assert len([e for e in state.events if e.type == "result"]) == 3
    assert len(store.results["me"]) == 3


def test_status_is_done_before_the_client_sees_the_done_event(world):
    state = runs.start("me")
    gen = state.stream(after=0, heartbeat=0.01)
    seen = None
    try:
        for block in gen:
            if block.startswith("event: done"):
                seen = client.get(f"/runs/{state.id}").json()
                break
    finally:
        gen.close()
    assert seen is not None
    assert seen["status"] == "done" and seen["finished_at"]


def test_run_exception_closes_the_registered_run(world, monkeypatch):
    def boom(*a, **kw):
        raise RuntimeError("internal detail")

    monkeypatch.setattr(pipeline, "run", boom)
    rid = client.post("/profiles/me/runs").json()["run_id"]
    text = client.get(f"/runs/{rid}/stream").text
    assert "internal detail" not in text and '"stage": "run"' in text
    assert _blocks(text)[-1].startswith("event: done")
    assert client.get(f"/runs/{rid}").json()["status"] == "error"


def test_recover_adds_nothing_to_a_run_that_already_has_done(world):
    rids = ("run_rec_done_" + uuid.uuid4().hex[:6], "run_rec_running_" + uuid.uuid4().hex[:6])
    for rid in rids:
        runlog.begin(store.db, rid, "me", 5, False)
        if rid == rids[0]:
            store.db.x("UPDATE runs SET status='done', finished_at=? WHERE id=?", (now().isoformat(), rid))
        store.db.x("INSERT INTO run_events(run_id, seq, type, data, at) VALUES(?,?,?,?,?)",
                   (rid, 1, "done", '{"matches": 0, "errors": 0}', now().isoformat()))
    def events_of(rid):
        return _count("SELECT COUNT(*) AS n FROM run_events WHERE run_id=?", (rid,))
    before = {rid: events_of(rid) for rid in rids}
    runlog.recover()
    assert {rid: events_of(rid) for rid in rids} == before


def test_recover_closes_runs_left_in_flight(world):
    runlog.begin(store.db, "run_orphan", "me", 5, False)
    assert runlog.recover() >= 1
    text = client.get("/runs/run_orphan/stream").text
    assert _blocks(text)[-1].startswith("event: done")
    assert client.get("/runs/run_orphan").json()["status"] == "error"


def test_run_events_older_than_the_ttl_are_pruned_at_boot(world, monkeypatch):
    monkeypatch.setenv("RUN_EVENTS_TTL_H", "1")
    old, fresh = "run_ttl_old_" + uuid.uuid4().hex[:6], "run_ttl_fresh_" + uuid.uuid4().hex[:6]
    for rid, at in ((old, (now() - timedelta(hours=48)).isoformat()), (fresh, now().isoformat())):
        runlog.begin(store.db, rid, "me", 5, False)
        store.db.x("UPDATE runs SET status='done', finished_at=? WHERE id=?", (at, rid))
        store.db.x("INSERT INTO run_events(run_id, seq, type, data, at) VALUES(?,?,?,?,?)",
                   (rid, 1, "done", '{"matches": 0, "errors": 0}', at))
    importlib.reload(main_mod)                            # el arranque de la API es el que poda
    assert _count("SELECT COUNT(*) AS n FROM run_events WHERE run_id=?", (old,)) == 0
    assert _count("SELECT COUNT(*) AS n FROM run_events WHERE run_id=?", (fresh,)) == 1


def test_memory_keeps_only_the_last_50_runs_and_old_ones_stay_readable(world):
    first = None
    for _ in range(55):
        st = runs.start("me")
        first = first or st.id
        assert _finished(st)
    assert len(runs._runs) <= 50
    assert client.get(f"/runs/{first}").json()["status"] == "done"
    assert _blocks(client.get(f"/runs/{first}/stream").text)[-1].startswith("event: done")


# 3. /runs/{id} y /metrics

def test_run_summary_has_latencies_and_tokens_and_no_private_data(world, monkeypatch):
    def converse(a, b, max_turns=8, on_turn=None):
        conv = ORIG_CONVERSE(a, b, max_turns=max_turns, on_turn=on_turn)
        return conv.model_copy(update={"model": "fake-m", "input_tokens": 100, "output_tokens": 30})

    def judge(conv, a, b):
        usage.record("judge-m", 7, 3)
        return ORIG_JUDGE(conv, a, b)

    monkeypatch.setattr(agents, "converse", converse)
    monkeypatch.setattr(matching, "judge", judge)
    rid = client.post("/profiles/me/runs").json()["run_id"]
    client.get(f"/runs/{rid}/stream")
    s = client.get(f"/runs/{rid}").json()

    assert s["status"] == "done" and s["run_id"] == rid
    assert s["started_at"] and s["finished_at"] and s["duration_ms"] >= 0
    assert s["candidates"] == 3 and s["errors"] == 0
    assert set(s["stages"]) == {"shortlist", "converse", "judge", "decide"}
    for st in ("converse", "judge", "decide"):
        assert s["stages"][st]["calls"] == 3
        assert s["stages"][st]["max_ms"] <= s["stages"][st]["total_ms"]
    assert s["stages"]["converse"]["input_tokens"] == 300 and s["stages"]["converse"]["output_tokens"] == 90
    assert s["stages"]["converse"]["models"] == ["fake-m"]
    assert s["stages"]["judge"]["input_tokens"] == 21 and s["stages"]["judge"]["models"] == ["judge-m"]
    assert s["input_tokens"] == 321 and s["output_tokens"] == 99


def test_run_summary_with_the_default_fake_reports_its_tokens(world):
    rid = client.post("/profiles/me/runs").json()["run_id"]
    client.get(f"/runs/{rid}/stream")
    s = client.get(f"/runs/{rid}").json()
    assert s["stages"]["converse"]["input_tokens"] == 3 * 160 and s["stages"]["converse"]["models"] == ["fake"]


def test_run_summary_and_metrics_carry_no_person_id_name_or_turn_text(world):
    store.people["me"] = Person(id="me", source="live", display_name="Nombre Secreto Uno")
    rid = client.post("/profiles/me/runs").json()["run_id"]
    client.get(f"/runs/{rid}/stream")
    turns = [t.text for c in store.conversations.values() if "me" in (c.a_id, c.b_id) for t in c.turns]
    assert turns and all(turns)
    bodies = [client.get(f"/runs/{rid}").text, client.get("/metrics").text]
    for body in bodies:
        assert '"person_id"' not in body
        assert "Nombre Secreto Uno" not in body
        for pid in ("me", "c0", "c1", "c2"):
            assert f'"{pid}"' not in body
        for text in turns:
            assert text not in body


def test_timed_out_part_shows_as_a_stage_error(world, monkeypatch):
    monkeypatch.setenv("PART_TIMEOUT_S", "0.2")
    hold = world.hold()
    monkeypatch.setattr(agents, "converse", _slow_converse(hold))
    rid = client.post("/profiles/me/runs").json()["run_id"]
    client.get(f"/runs/{rid}/stream")
    hold.release.set()
    assert hold.left.wait(timeout=5)
    s = client.get(f"/runs/{rid}").json()
    assert s["errors"] == 3 and s["stages"]["converse"]["errors"] == 3


def test_timeout_message_never_carries_exception_text(world, monkeypatch):
    monkeypatch.setenv("PART_TIMEOUT_S", "0.2")
    hold = world.hold()
    monkeypatch.setattr(agents, "converse", lambda a, b, max_turns=8, on_turn=None: _park(hold))
    events = []
    pipeline.run("me", emit=events.append, k=3, with_nova=False)
    hold.release.set()
    assert hold.left.wait(timeout=5)
    assert len(_of(events, "error")) == 3
    assert all(e.data["message"] == "converse timed out" for e in _of(events, "error"))
    assert events[-1].data == {"matches": 0, "errors": 3}


def _park(hold: Hold):
    with hold:
        return None


def test_metrics_counts_runs_and_percentiles(world):
    rid = client.post("/profiles/me/runs").json()["run_id"]
    client.get(f"/runs/{rid}/stream")
    m = client.get("/metrics").json()
    assert m["runs"]["total"] >= 1 and m["runs"]["done"] >= 1
    assert m["run_duration_ms"]["p50"] is not None and m["run_duration_ms"]["p95"] >= m["run_duration_ms"]["p50"]
    assert m["by_stage"]["converse"]["count"] >= 3 and m["tokens"]["input"] > 0


# Second review round

def test_a_failing_begin_leaves_no_ghost_run(world, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("db locked")
    monkeypatch.setattr(runlog, "begin", boom)
    with pytest.raises(RuntimeError):
        runs.start("me")
    assert runs._in_flight("me") is None
    assert not any(s.running for s in runs._runs.values())


def test_a_finished_run_with_no_saved_events_answers_204():
    rid = "run_empty_" + uuid.uuid4().hex[:6]
    runlog.begin(store.db, rid, "me", 5, False)
    store.db.x("UPDATE runs SET status='done', finished_at=? WHERE id=?", (now().isoformat(), rid))
    assert client.get(f"/runs/{rid}/stream").status_code == 204


@pytest.mark.parametrize("value", ["abc", "-1", "9" * 40, ""])
def test_odd_last_event_ids_never_give_500(world, value):
    st = runs.start("me")
    assert _finished(st)
    assert client.get(f"/runs/{st.id}/stream", headers={"Last-Event-ID": value}).status_code in (200, 204)


@pytest.mark.parametrize("value", ["²", "³", "١٢", "abc", "-1", "9" * 40, "", None, " 7 "])
def test_last_event_id_parser_only_takes_short_ascii_numbers(value):
    """Starlette decodes headers as latin-1, so '²' can arrive; str.isdigit() accepts it and int() then raises."""
    assert main_mod._event_pos(value) == (7 if value == " 7 " else 0)


def test_the_first_close_wins():
    st = runlog.RunState("run_close_" + uuid.uuid4().hex[:6], "me", db=store.db)
    st.finish("error")                 # watchdog closed it
    st.finish("done")                  # pipeline thread comes back later
    assert st.status == "error"
