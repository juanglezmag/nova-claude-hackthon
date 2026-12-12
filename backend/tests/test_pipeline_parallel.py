"""Part 4. Pruebas del pipeline en paralelo y del SSE de /profiles/{pid}/run.

Los stubs de agents/matching se envuelven (no se sustituyen): el falso llama al stub
original y solo añade fallos, barreras o compuertas. Ninguna prueba depende de tiempos:
la concurrencia se fuerza con threading.Barrier y el latido con un threading.Event que
libera la propia prueba tras leer ": ping". Los timeouts de 5 s son solo red de seguridad.
El store se parchea con monkeypatch, así que ninguna prueba deja datos en el estado global.
"""
from __future__ import annotations

import json
import threading

import pytest
from fastapi.testclient import TestClient

from app import agents, matching, people
from app.contracts import AgentCard
from app.main import app
from app.platform import pipeline
from app.platform.store import store

ORIG_CONVERSE = agents.converse
ORIG_JUDGE = matching.judge
ORIG_DECIDE = matching.decide

client = TestClient(app)


@pytest.fixture
def world(monkeypatch):
    """Una persona ("me") y seis candidatos. Con k=5, el stub de shortlist elige c0..c4."""
    cards = {"me": AgentCard(person_id="me", summary="me", wants=["ai"], offers=["pm"])}
    for i in range(6):
        cards[f"c{i}"] = AgentCard(person_id=f"c{i}", summary=f"c{i}", wants=["x"], offers=["y"])
    monkeypatch.setattr(store, "cards", cards)
    monkeypatch.setattr(store, "people", {})
    monkeypatch.setattr(store, "conversations", {})
    monkeypatch.setattr(store, "results", {})
    monkeypatch.setattr(pipeline, "MAX_PARALLEL", 5)
    monkeypatch.setattr(people, "search_nova", lambda query, limit=5: [])
    return cards


class Probe:
    def __init__(self):
        self.lock = threading.Lock()
        self.active = 0
        self.peak = 0
        self.calls: list[str] = []      # person_id de cada converse, en orden de llegada
        self.barrier: threading.Barrier | None = None
        self.barrier_budget = 0         # cuántas de las primeras llamadas esperan en la barrera
        self.cfg = {
            "fail_converse": set(),
            "fail_judge": set(),
            "fail_decide": set(),
            "on_converse": None,        # callable(person_id), se llama al entrar en converse
            "gate": None,               # threading.Event; converse espera a que se libere
        }


@pytest.fixture
def fakes(monkeypatch):
    """Instala converse, judge y decide falsos. Devuelve un Probe para configurar fallos y sincronía."""
    probe = Probe()
    cfg = probe.cfg

    def fake_converse(a, b, max_turns=8, on_turn=None):
        with probe.lock:
            probe.active += 1
            probe.peak = max(probe.peak, probe.active)
            probe.calls.append(b.person_id)
            index = len(probe.calls)
        try:
            if cfg["on_converse"] is not None:
                cfg["on_converse"](b.person_id)
            if b.person_id in cfg["fail_converse"]:
                raise RuntimeError(f"converse boom {b.person_id}")
            if probe.barrier is not None and index <= probe.barrier_budget:
                probe.barrier.wait()
            if cfg["gate"] is not None:
                cfg["gate"].wait(timeout=5)
            return ORIG_CONVERSE(a, b, max_turns=max_turns, on_turn=on_turn)
        finally:
            with probe.lock:
                probe.active -= 1

    def fake_judge(conv, a, b):
        if b.person_id in cfg["fail_judge"]:
            raise RuntimeError(f"judge boom {b.person_id}")
        return ORIG_JUDGE(conv, a, b)

    def fake_decide(v, conversation_id):
        if v.b_id in cfg["fail_decide"]:
            raise RuntimeError(f"decide boom {v.b_id}")
        return ORIG_DECIDE(v, conversation_id)

    monkeypatch.setattr(agents, "converse", fake_converse)
    monkeypatch.setattr(matching, "judge", fake_judge)
    monkeypatch.setattr(matching, "decide", fake_decide)
    return probe


def _run(events, **kw):
    return pipeline.run("me", emit=events.append, k=5, **kw)


def _of(events, *types, with_id=None):
    return [e for e in events if e.type in types and (with_id is None or e.data.get("with") == with_id)]


def _assert_no_exception_text(events):
    for e in events:
        if e.type == "error":
            assert "boom" not in json.dumps(e.data), e.data


def _assert_done_last(events):
    assert events[-1].type == "done", [e.type for e in events]


def _sse_blocks(text):
    return [b for b in text.split("\n\n") if b.strip()]


# 1. Concurrencia (forzada con barreras, sin tiempos)

def test_five_candidates_run_at_the_same_time(world, fakes, monkeypatch):
    monkeypatch.setattr(pipeline, "MAX_PARALLEL", 5)
    fakes.barrier = threading.Barrier(5, timeout=5)
    fakes.barrier_budget = 5
    events = []
    results = _run(events)

    # Barrier(5) solo se rompe si los cinco convierten a la vez.
    assert _of(events, "error") == []
    assert len(results) == 5
    assert fakes.peak == 5
    _assert_done_last(events)
    assert events[-1].data["errors"] == 0


def test_max_parallel_two_caps_concurrency_at_exactly_two(world, fakes, monkeypatch):
    monkeypatch.setattr(pipeline, "MAX_PARALLEL", 2)
    fakes.barrier = threading.Barrier(2, timeout=5)
    fakes.barrier_budget = 2      # las dos primeras llamadas se esperan: solape forzado
    events = []
    results = _run(events)

    assert _of(events, "error") == []
    assert len(results) == 5
    assert len(fakes.calls) == 5
    assert fakes.peak == 2        # exactamente 2 por la barrera, nunca más
    _assert_done_last(events)


# 2. Fallo en converse, judge y decide para un candidato

def test_converse_failure_stage_with_and_no_verdict(world, fakes):
    fakes.cfg["fail_converse"] = {"c2"}
    events = []
    results = _run(events)

    errs = _of(events, "error")
    assert len(errs) == 1
    assert errs[0].data["stage"] == "converse"
    assert errs[0].data["with"] == "c2"
    assert errs[0].data["message"] == "converse failed"
    _assert_no_exception_text(events)

    # Ningún turno para c2: el fallo ocurre antes de que converse emita nada.
    assert _of(events, "turn", "verdict", "result", with_id="c2") == []
    assert {e.data["with"] for e in _of(events, "result")} == {"c0", "c1", "c3", "c4"}
    assert len(results) == 4
    _assert_done_last(events)
    assert events[-1].data["errors"] == 1


def test_judge_failure_stage_with_and_no_verdict_or_result(world, fakes):
    fakes.cfg["fail_judge"] = {"c1"}
    events = []
    results = _run(events)

    errs = _of(events, "error")
    assert len(errs) == 1
    assert errs[0].data["stage"] == "judge"
    assert errs[0].data["with"] == "c1"
    assert errs[0].data["message"] == "judge failed"
    _assert_no_exception_text(events)

    # Los turnos previos al fallo están permitidos; verdict y result no.
    assert _of(events, "verdict", "result", with_id="c1") == []
    assert all(e.type == "turn" for e in _of(events, "turn", "verdict", "result", with_id="c1"))
    assert len(results) == 4
    _assert_done_last(events)
    assert events[-1].data["errors"] == 1


def test_decide_failure_stage_with_and_no_result(world, fakes):
    fakes.cfg["fail_decide"] = {"c3"}
    events = []
    results = _run(events)

    errs = _of(events, "error")
    assert len(errs) == 1
    assert errs[0].data["stage"] == "decide"
    assert errs[0].data["with"] == "c3"
    assert errs[0].data["message"] == "decide failed"
    _assert_no_exception_text(events)

    # judge ya emitió verdict antes de decide, así que solo se exige la ausencia de result.
    assert _of(events, "result", with_id="c3") == []
    assert len(_of(events, "verdict", with_id="c3")) == 1
    assert len(results) == 4
    _assert_done_last(events)
    assert events[-1].data["errors"] == 1


# 3. Fallos a la vez: nova, converse y judge

def test_nova_converse_and_judge_fail_together(world, fakes, monkeypatch):
    def boom(query, limit=5):
        raise RuntimeError("nova boom")

    monkeypatch.setattr(people, "search_nova", boom)
    fakes.cfg["fail_converse"] = {"c1"}
    fakes.cfg["fail_judge"] = {"c3"}
    events = []
    results = _run(events)

    errs = _of(events, "error")
    assert len(errs) == 3
    stages = sorted((e.data["stage"], e.data.get("with")) for e in errs)
    assert stages == [("converse", "c1"), ("judge", "c3"), ("nova", None)]
    assert all(e.data["message"] == f"{e.data['stage']} failed" for e in errs)
    _assert_no_exception_text(events)

    assert {r.b_id for r in results} == {"c0", "c2", "c4"}
    _assert_done_last(events)
    assert events[-1].data["errors"] == 3
    assert events[-1].data["matches"] == sum(r.is_match for r in results)


# 4. Fallo de shortlist o tarjeta inexistente

def test_shortlist_raising_emits_error_and_returns_empty(world, fakes, monkeypatch):
    def boom(me, pool, k=5):
        raise RuntimeError("shortlist boom")

    monkeypatch.setattr(matching, "shortlist", boom)
    events = []
    results = _run(events)

    assert results == []
    assert store.results["me"] == []
    errs = _of(events, "error")
    assert len(errs) == 1
    assert errs[0].data["stage"] == "shortlist"
    assert "with" not in errs[0].data
    assert errs[0].data["message"] == "shortlist failed"
    _assert_no_exception_text(events)
    assert _of(events, "shortlist") == []
    assert fakes.calls == []
    _assert_done_last(events)
    assert events[-1].data == {"matches": 0, "errors": 1}


def test_missing_card_emits_shortlist_error_and_returns_empty(world, fakes):
    events = []
    results = pipeline.run("ghost", emit=events.append, k=5)

    assert results == []
    assert store.results["ghost"] == []
    errs = _of(events, "error")
    assert len(errs) == 1
    assert errs[0].data["stage"] == "shortlist"
    assert "with" not in errs[0].data
    assert errs[0].data["message"] == "shortlist failed"
    _assert_done_last(events)
    assert events[-1].data == {"matches": 0, "errors": 1}


# 5. Sin wants no se llama a search_nova

@pytest.mark.parametrize("wants", [[], ["   "]])
def test_no_wants_means_search_nova_is_not_called(world, fakes, monkeypatch, wants):
    world["me"] = AgentCard(person_id="me", summary="me", wants=wants, offers=["pm"])
    calls = []
    monkeypatch.setattr(people, "search_nova", lambda query, limit=5: calls.append(query) or [])
    events = []
    _run(events)

    assert calls == []
    _assert_done_last(events)


def test_with_wants_search_nova_is_called_as_control(world, fakes, monkeypatch):
    calls = []
    monkeypatch.setattr(people, "search_nova", lambda query, limit=5: calls.append(query) or [])
    events = []
    _run(events)

    assert calls == ["ai"]


# 6. Cancelaciones

def test_cancel_set_before_run_emits_no_candidate_events(world, fakes):
    cancel = threading.Event()
    cancel.set()
    events = []
    results = _run(events, cancel=cancel)

    assert results == []
    assert fakes.calls == []
    assert _of(events, "turn", "verdict", "result") == []
    assert _of(events, "error") == []
    assert [e.type for e in events] == ["shortlist", "done"]
    assert events[-1].data == {"matches": 0, "errors": 0}


def test_cancel_during_converse_stops_pending_candidates(world, fakes, monkeypatch):
    monkeypatch.setattr(pipeline, "MAX_PARALLEL", 1)   # orden fijo: c0 primero, luego c1..c4
    cancel = threading.Event()
    fakes.cfg["on_converse"] = lambda cid: cancel.set() if cid == "c0" else None
    events = []
    results = _run(events, cancel=cancel)

    # Solo c0 llegó a converse. Su turn y su verdict/result se suprimen tras la cancelación.
    assert fakes.calls == ["c0"]
    assert _of(events, "turn", "verdict", "result") == []
    assert _of(events, "error") == []
    assert results == []
    assert [e.type for e in events] == ["shortlist", "done"]
    assert events[-1].data == {"matches": 0, "errors": 0}


# 7. Orden de eventos por candidato y campo with

def test_per_candidate_order_is_turns_then_verdict_then_result(world, fakes):
    events = []
    _run(events)

    for cid in ["c0", "c1", "c2", "c3", "c4"]:
        seq = [e.type for e in events if e.data.get("with") == cid]
        assert seq[-2:] == ["verdict", "result"], (cid, seq)
        assert seq[:-2] and all(t == "turn" for t in seq[:-2]), (cid, seq)
        for e in events:
            if e.type in ("turn", "verdict", "result") and e.data.get("with") == cid:
                assert e.data["with"] == cid


# 8. SSE: latido, cabeceras y fallos del run

def test_sse_ping_arrives_while_pipeline_is_blocked(world, fakes, monkeypatch):
    monkeypatch.setenv("SSE_HEARTBEAT_SECONDS", "0.01")
    gate = threading.Event()
    fakes.cfg["gate"] = gate          # converse espera aquí hasta que la prueba lee un ping
    lines = []
    with client.stream("GET", "/profiles/me/run") as r:
        assert r.status_code == 200
        assert r.headers["cache-control"] == "no-cache"
        assert r.headers["x-accel-buffering"] == "no"
        for line in r.iter_lines():
            lines.append(line)
            if line == ": ping":
                gate.set()

    assert ": ping" in lines
    blocks = _sse_blocks("\n".join(lines))
    assert blocks[-1].startswith("event: done")
    assert "event: error" not in "\n".join(lines)


def test_sse_run_exception_emits_error_stage_run_then_done(world, fakes, monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("internal detail")

    monkeypatch.setattr(pipeline, "run", boom)
    r = client.get("/profiles/me/run")

    assert r.status_code == 200
    text = r.text
    assert "event: error" in text
    assert '"stage": "run"' in text
    assert "internal detail" not in text
    blocks = _sse_blocks(text)
    assert blocks[-1].startswith("event: done")
    error_idx = next(i for i, b in enumerate(blocks) if b.startswith("event: error"))
    assert error_idx < len(blocks) - 1


def test_sse_normal_run_ends_with_done(world, fakes):
    r = client.get("/profiles/me/run")

    assert r.status_code == 200
    assert r.headers["cache-control"] == "no-cache"
    blocks = _sse_blocks(r.text)
    assert blocks[-1].startswith("event: done")


# 9. Variables de entorno basura

@pytest.mark.parametrize("raw", ["abc", "0", "-2", ""])
def test_int_env_garbage_falls_back_to_default(monkeypatch, raw):
    monkeypatch.setenv("PIPELINE_MAX_PARALLEL", raw)
    assert pipeline._int_env("PIPELINE_MAX_PARALLEL", 5) == 5


def test_int_env_valid_value_is_used(monkeypatch):
    monkeypatch.setenv("PIPELINE_MAX_PARALLEL", "7")
    assert pipeline._int_env("PIPELINE_MAX_PARALLEL", 5) == 7


@pytest.mark.parametrize("raw", ["abc", "nan", "inf", "-1", "0"])
def test_garbage_heartbeat_env_does_not_break_sse(world, fakes, monkeypatch, raw):
    monkeypatch.setenv("SSE_HEARTBEAT_SECONDS", raw)
    r = client.get("/profiles/me/run")

    assert r.status_code == 200
    blocks = _sse_blocks(r.text)
    assert blocks[-1].startswith("event: done")


def test_cancel_stops_the_conversation_at_the_next_turn(world, monkeypatch):
    """Ask #109: a cancelled run raises in on_turn, so converse stops calling Claude instead of running to the end."""
    cancel = threading.Event()
    turns_asked = []

    def converse(a, b, max_turns=8, on_turn=None):
        from app.contracts import Turn
        for n in range(max_turns):
            turns_asked.append((b.person_id, n))              # one model call per turn
            if n == 1:
                cancel.set()
            on_turn(Turn(speaker=a.person_id, text=f"t{n}"))
        raise AssertionError("converse should have been stopped")
    monkeypatch.setattr(pipeline.agents, "converse", converse)
    monkeypatch.setattr(pipeline, "MAX_PARALLEL", 1)
    events = []
    _run(events, cancel=cancel)
    assert len(turns_asked) == 2
    assert _of(events, "error") == [] and events[-1].type == "done"
