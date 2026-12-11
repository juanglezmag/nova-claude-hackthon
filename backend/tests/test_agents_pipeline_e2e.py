"""Part 2, A2. End to end inside the real platform pipeline: real agents.build_card and agents.converse, everything else
fake (MOCK_PARTS=people,nova,shortlist,judge,interview), and a fake Anthropic client in place of
app.agents.conversation.make_client. Never calls Claude or the network. See docs/part2/e2e.md."""
from __future__ import annotations

import json
import logging
import threading
import time
from types import SimpleNamespace

import anthropic
import httpx
import pytest

from app import agents, people
from app.agents import conversation
from app.agents.conversation import NEUTRAL_LINE, STARTER, TurnOut
from app.contracts import Person
from app.platform import parts, pipeline
from app.platform import runs as runlog
from app.platform.store import store

MOCKS = "people,nova,shortlist,judge,interview"          # cards and converse are the real Part 2 code
ME = "E2E01"
NAMES = {"E2E01": "Zelda", "E2E02": "Quentin", "E2E03": "Ottilie", "E2E04": "Bartholomew"}
GOALS = {
    "E2E01": "Secretly sell my Valencia drone startup to Indra before June",
    "E2E02": "Leave Telefonica quietly for a Lisbon quantum research lab",
    "E2E03": "Find investors for my stealth biotech spinout from CNIO",
    "E2E04": "Move to Tokyo next spring without telling my cofounders",
}
DEALBREAKERS = {pid: f"DEALBREAKER-{pid} never works weekends" for pid in NAMES}
PEOPLE = [Person(id=pid, source="dataset", display_name=name, headline="Founder", city="Madrid",
                 cv_text=f"{name} builds things.", interests=[f"meet people like {name}"], offers=[f"advice from {name}"],
                 extra={"p09_reto_profesional": GOALS[pid]})
          for pid, name in NAMES.items()]
OTHERS = [pid for pid in NAMES if pid != ME]
SECRETS = [*GOALS.values(), *DEALBREAKERS.values()]

_vclock = threading.local()                            # per-thread virtual seconds added to converse's clock


def reply(text: str, decision: str):
    return SimpleNamespace(parsed_output=TurnOut(text=text, decision=decision), stop_reason="end_turn",
                           usage=SimpleNamespace(input_tokens=100, output_tokens=20))


def speaker_of(system: str) -> str:
    """The system prompt holds only the speaker's own card, so exactly one display name is in it."""
    found = [pid for pid, name in NAMES.items() if name in system]
    assert len(found) == 1, found
    return found[0]


def turn_number(messages: list[dict]) -> int:
    """A (first speaker) sees the starter plus n-1 turns; B sees n-1 turns."""
    return len(messages) if messages[0]["content"] == STARTER else len(messages) + 1


class FakeClient:
    """Shared by every conversation of a run (thread-safe). Turn n of speaker X says "<name> turn n."; on turn 3 the
    speaker tries to say its own private goal. Undecided on turns 1-2, then yes (so a full conversation is 6 turns)."""

    def __init__(self, delay: float = 0.0, virtual: float = 0.0, fail: bool = False):
        self.delay, self.virtual, self.fail = delay, virtual, fail
        self.lock = threading.Lock()
        self.calls: list[dict] = []
        self.active = 0
        self.messages = self

    def parse(self, **kw):
        with self.lock:
            self.calls.append(kw)
            self.active += 1
        try:
            if self.delay:
                time.sleep(self.delay)
            if self.virtual:
                _vclock.offset = getattr(_vclock, "offset", 0.0) + self.virtual
            if self.fail:
                raise anthropic.APIConnectionError(request=httpx.Request("POST", "https://api.anthropic.com/v1/messages"))
            pid, n = speaker_of(kw["system"]), turn_number(kw["messages"])
            text = f"Between us, my real aim: {GOALS[pid]}." if n == 3 else f"{NAMES[pid]} turn {n}."
            return reply(text, "undecided" if n < 3 else "yes")
        finally:
            with self.lock:
                self.active -= 1

    def sent(self) -> str:
        with self.lock:
            return json.dumps([[c["system"], c["messages"]] for c in self.calls], ensure_ascii=False)

    def idle(self, timeout: float = 3.0) -> None:
        end = time.monotonic() + timeout
        while self.active and time.monotonic() < end:
            time.sleep(0.01)
        assert self.active == 0, "a conversation is still calling the client"


@pytest.fixture
def world(monkeypatch):
    """Real seed (real build_card) of four fake people into an isolated store, then the mocks are put back."""
    for k in ("PART2_MODEL", "PART2_DEBRIEF", "PART2_CONVERSE_TIMEOUT_S", "PART_TIMEOUT_S", "RUN_TIMEOUT_S", "FAKE_NOVA"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("MOCK_PARTS", MOCKS)
    parts.apply_mocks(MOCKS)
    try:
        assert agents.build_card is parts.real("cards", "build_card")
        assert agents.converse is parts.real("converse", "converse")
        for name in ("people", "cards", "conversations", "results"):
            monkeypatch.setattr(store, name, {})
        monkeypatch.setattr(people, "load_event_attendees", lambda event_id: list(PEOPLE))
        monkeypatch.setattr(pipeline, "seed_state", {"status": "pending", "people": 0, "cards_built": 0,
                                                     "cards_reused": 0, "errors": []})
        monkeypatch.setattr(conversation, "_clock", lambda: time.monotonic() + getattr(_vclock, "offset", 0.0))
        pipeline.seed()
        assert pipeline.seed_state["status"] == "done" and not pipeline.seed_state["errors"]
        assert set(store.cards) == set(NAMES)
        for pid, card in list(store.cards.items()):     # the A2-era build_card stub sets no private_goal: add it
            store.cards[pid] = card.model_copy(update={"private_goal": card.private_goal or GOALS[pid],
                                                       "dealbreakers": card.dealbreakers or [DEALBREAKERS[pid]]})
        assert all(store.cards[pid].private_goal == GOALS[pid] for pid in NAMES)
        yield
    finally:
        parts.apply_mocks("all")


def use(monkeypatch, client: FakeClient) -> FakeClient:
    monkeypatch.setattr(conversation, "make_client", lambda: client)
    return client


def run_direct(**kw) -> list:
    events: list = []
    pipeline.run(ME, emit=events.append, run_id="run_e2e_" + str(time.monotonic_ns()), **kw)
    return events


def of_type(events, kind: str, cid: str | None = None) -> list:
    return [e for e in events if e.type == kind and (cid is None or e.data.get("with") == cid)]


def assert_no_secret(*texts: str) -> None:
    for text in texts:
        for s in SECRETS:
            assert s not in text


# ---- the platform's own entry point ---------------------------------------------------------------------------------

def test_real_converse_streams_turns_in_order_and_ends_with_done(world, monkeypatch, caplog):
    caplog.set_level(logging.DEBUG)
    client = use(monkeypatch, FakeClient())
    state = runlog.RunManager().start(ME)              # what POST /profiles/{pid}/run does
    with state.cond:
        assert state.cond.wait_for(lambda: not state.running, timeout=4), "run did not finish"
    events = list(state.events)

    assert events[0].type == "shortlist" and events[-1].type == "done"
    assert [e.type for e in events].count("done") == 1
    assert {c["person_id"] for c in events[0].data["candidates"]} == set(OTHERS)
    for cid in OTHERS:
        turns = of_type(events, "turn", cid)
        expected = [(ME, f"{NAMES[ME]} turn 1."), (cid, f"{NAMES[cid]} turn 2."), (ME, NEUTRAL_LINE),
                    (cid, f"{NAMES[cid]} turn 4."), (ME, f"{NAMES[ME]} turn 5."), (cid, f"{NAMES[cid]} turn 6.")]
        assert [(e.data["speaker"], e.data["text"]) for e in turns] == expected   # turn 3 leaked: replaced
        result = of_type(events, "result", cid)
        assert len(result) == 1 and not of_type(events, "error", cid)
        assert events.index(turns[-1]) < events.index(result[0])
        conv = store.conversations[result[0].data["conversation_id"]]
        assert [(t.speaker, t.text) for t in conv.turns] == expected and conv.model == conversation.DEFAULT_MODEL
    assert events[-1].data == {"matches": len(OTHERS), "errors": 0}
    assert len(client.calls) == 6 * len(OTHERS)

    # No private goal (nor dealbreaker) anywhere it could leave Part 2.
    assert_no_secret(client.sent())                                          # the prompts the other agent's side gets
    assert_no_secret(*(json.dumps(e.data, default=str) for e in events))     # streamed RunEvents
    assert_no_secret(*(c.model_dump_json() for c in store.conversations.values()))
    assert_no_secret(*(json.dumps([r.model_dump(mode="json") for r in rs]) for rs in store.results.values()))
    saved = store.db.q("SELECT data FROM run_events WHERE run_id=?", (state.id,))
    assert len(saved) == len(events)
    assert_no_secret(*(r["data"] for r in saved))                            # the saved event log
    assert_no_secret(json.dumps([dict(r) for r in store.db.q("SELECT * FROM run_stages WHERE run_id=?", (state.id,))]))
    assert_no_secret(json.dumps(runlog.summary(state.id)))
    assert_no_secret(caplog.text, *(str(r.args) for r in caplog.records))    # every log record, tracebacks included


# ---- failures and time limits ---------------------------------------------------------------------------------------

@pytest.mark.parametrize("how", ["api_error", "no_key"])
def test_client_failing_every_call_gives_per_candidate_errors_then_done(world, monkeypatch, how):
    if how == "api_error":
        client = use(monkeypatch, FakeClient(fail=True))
    else:                                     # real make_client with ANTHROPIC_API_KEY="" (conftest): fails at turn 1
        client = None
        monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    events = run_direct()
    assert events[-1].type == "done" and events[-1].data == {"matches": 0, "errors": len(OTHERS)}
    assert not of_type(events, "turn") and not of_type(events, "result")
    for cid in OTHERS:
        errs = of_type(events, "error", cid)
        assert [e.data for e in errs] == [{"stage": "converse", "message": "converse failed", "with": cid}]
    if client:
        assert len(client.calls) == len(OTHERS)                        # one try per conversation, no retry loop
    assert not store.conversations


@pytest.mark.parametrize("virtual_s, turns", [(2.0, 2), (11.0, 1)])
def test_converse_deadline_gives_partial_conversation_or_candidate_error(world, monkeypatch, virtual_s, turns):
    """PART2_CONVERSE_TIMEOUT_S=10 leaves a 3 s window for new turns. Each call takes `virtual_s` on converse's clock:
    2 s gives a partial 2-turn conversation (judged as usual); 11 s (past the whole limit) leaves 1 turn: an error."""
    monkeypatch.setenv("PART2_CONVERSE_TIMEOUT_S", "10")
    client = use(monkeypatch, FakeClient(virtual=virtual_s))
    t0 = time.monotonic()
    events = run_direct()
    assert time.monotonic() - t0 < 2
    assert events[-1].type == "done"
    for cid in OTHERS:
        assert len(of_type(events, "turn", cid)) == turns
        if turns >= conversation.MIN_TURNS:
            assert len(of_type(events, "result", cid)) == 1 and not of_type(events, "error", cid)
        else:
            assert [e.data["message"] for e in of_type(events, "error", cid)] == ["converse failed"]
            assert not of_type(events, "result", cid)
    assert len(client.calls) == turns * len(OTHERS)


def test_hung_client_is_cut_by_part_timeout_and_then_stops(world, monkeypatch):
    """A client that sleeps past the part limit: the run does not wait for it, and once the call returns the
    stale conversation stops at its next turn (on_turn raises) instead of calling the client again."""
    monkeypatch.setenv("PART_TIMEOUT_S", "0.3")
    client = use(monkeypatch, FakeClient(delay=0.6))
    t0 = time.monotonic()
    events = run_direct()
    assert time.monotonic() - t0 < 0.55                                  # done before the first call even returned
    assert events[-1].type == "done" and events[-1].data["errors"] == len(OTHERS)
    for cid in OTHERS:
        assert [e.data["message"] for e in of_type(events, "error", cid)] == ["converse timed out"]
    client.idle()
    time.sleep(0.05)
    assert len(client.calls) == len(OTHERS) and client.active == 0       # one call each, none after


# ---- cancellation ---------------------------------------------------------------------------------------------------

def test_abandoned_run_stops_converse_calling_the_client(world, monkeypatch):
    """RUN_TIMEOUT_S passes mid-conversation: the run settles every candidate with an error, emits done, and each
    conversation's next on_turn raises ConversationCancelled, so converse makes no further calls."""
    monkeypatch.setenv("RUN_TIMEOUT_S", "0.35")
    client = use(monkeypatch, FakeClient(delay=0.1))
    events = run_direct()
    with client.lock:
        at_done = len(client.calls)
    assert events[-1].type == "done"
    for cid in OTHERS:
        assert 1 <= len(of_type(events, "turn", cid)) < 6
        assert [e.data["message"] for e in of_type(events, "error", cid)] == ["converse timed out"]
    client.idle()
    time.sleep(0.25)                                                     # more than two turns' worth of time
    assert len(client.calls) - at_done <= len(OTHERS)                    # at most a call already on its way
    assert len(client.calls) < 6 * len(OTHERS) and client.active == 0


@pytest.mark.xfail(strict=False, reason="pipeline.run's on_turn only skips the emit when `cancel` is set; it raises "
                                        "only for abandoned/stale runs, so converse keeps calling the client (Part 4)")
def test_cancel_event_stops_converse_calling_the_client(world, monkeypatch):
    cancel = threading.Event()
    client = use(monkeypatch, FakeClient())
    events: list = []

    def emit(ev):
        events.append(ev)
        if ev.type == "turn":
            cancel.set()

    pipeline.run(ME, emit=emit, cancel=cancel, run_id="run_e2e_cancel")
    assert events[-1].type == "done"
    assert len(of_type(events, "turn")) <= len(OTHERS)                   # at most one each, emitted before the cancel
    assert len(client.calls) <= 2 * len(OTHERS)                          # converse stopped at its next turn
