"""C4 voice fix: greeting from on_enter, default model, opt-in custom VAD, prewarm.

LiveKit and google-genai are not installed in CI, so the livekit modules are faked in sys.modules.
"""
import asyncio
import json
import pickle
import sys
import types

import pytest

from app.interview.worker import main as worker


class FakeHandle:
    def __init__(self, error=None):
        self.error = error

    def __await__(self):
        yield from asyncio.sleep(0).__await__()
        return self

    def exception(self):
        return self.error


class FakeSession:
    """Stands in for livekit's AgentSession: records generate_reply calls."""

    def __init__(self, errors=(), llm=None):
        self.calls, self._errors, self.llm, self.handlers = [], list(errors), llm, {}

    def generate_reply(self, *, instructions):
        self.calls.append(instructions)
        error = self._errors.pop(0) if self._errors else None
        if isinstance(error, type) and issubclass(error, BaseException):
            raise error("boom")
        return FakeHandle(error)

    def on(self, name):
        def register(fn):
            self.handlers[name] = fn
            return fn
        return register


@pytest.fixture
def clean_env(monkeypatch):
    for name in ("GEMINI_MODEL", "GEMINI_VOICE", "VOICE_CUSTOM_VAD"):
        monkeypatch.delenv(name, raising=False)


# ---- model kwargs ----

def test_default_model_when_gemini_model_unset(clean_env):
    kwargs = worker.realtime_model_kwargs()
    assert kwargs == {"voice": "Puck", "model": worker.DEFAULT_MODEL}
    assert worker.DEFAULT_MODEL == "gemini-3.1-flash-live-preview"


def test_env_overrides_model_and_voice(clean_env, monkeypatch):
    monkeypatch.setenv("GEMINI_MODEL", "gemini-2.5-flash-native-audio-preview-12-2025")
    monkeypatch.setenv("GEMINI_VOICE", "Kore")
    kwargs = worker.realtime_model_kwargs()
    assert kwargs["model"] == "gemini-2.5-flash-native-audio-preview-12-2025" and kwargs["voice"] == "Kore"


@pytest.mark.parametrize("value", ["", "0", "false", "no"])
def test_custom_vad_off_passes_no_realtime_input_config(clean_env, monkeypatch, value):
    monkeypatch.setenv("VOICE_CUSTOM_VAD", value)
    assert "realtime_input_config" not in worker.realtime_model_kwargs()


def test_custom_vad_on_adds_realtime_input_config(clean_env, monkeypatch):
    pytest.importorskip("google.genai")  # only in the worker image (requirements-voice.txt)
    monkeypatch.setenv("VOICE_CUSTOM_VAD", "1")
    cfg = worker.realtime_model_kwargs()["realtime_input_config"]
    assert cfg.automatic_activity_detection.silence_duration_ms == worker.SILENCE_MS


# ---- greeting ----

def test_greet_speaks_once_when_it_works(caplog):
    session = FakeSession()
    assert asyncio.run(worker.greet(session, "es")) is True
    assert session.calls == [worker.greeting_instructions("es")]


def test_greet_retries_once_after_an_empty_turn_then_gives_up(caplog):
    class RealtimeError(Exception):
        pass

    session = FakeSession(errors=[RealtimeError("timed out"), RealtimeError("timed out")])
    assert asyncio.run(worker.greet(session, "en")) is False  # never raises
    assert len(session.calls) == worker.GREETING_ATTEMPTS == 2
    assert "greeting failed (RealtimeError)" in caplog.text


def test_greet_survives_generate_reply_raising():
    session = FakeSession(errors=[RuntimeError, None])
    assert asyncio.run(worker.greet(session, "es")) is True and len(session.calls) == 2


# ---- run_session wiring, with livekit faked ----

def fake_livekit(monkeypatch, created):
    class Agent:
        def __init__(self, *, instructions):
            self.instructions = instructions
            self.session = None

    class AgentSession(FakeSession):
        def __init__(self, *, llm):
            super().__init__(llm=llm)
            created.append(self)

        async def start(self, *, room, agent, room_options):
            self.room_options = room_options
            agent.session = self
            await agent.on_enter()  # what AgentActivity.start does once the agent is active

    class RoomOptions:
        def __init__(self, **kw):
            self.kw = kw

    class RealtimeModel:
        def __init__(self, **kw):
            self.kw = kw

    agents = types.ModuleType("livekit.agents")
    agents.Agent, agents.AgentSession, agents.function_tool = Agent, AgentSession, lambda f: f
    agents.room_io = types.SimpleNamespace(RoomOptions=RoomOptions)
    google = types.ModuleType("livekit.plugins.google")
    google.realtime = types.SimpleNamespace(RealtimeModel=RealtimeModel)
    plugins = types.ModuleType("livekit.plugins")
    plugins.google = google
    livekit = types.ModuleType("livekit")
    livekit.agents, livekit.plugins = agents, plugins
    for name, mod in {"livekit": livekit, "livekit.agents": agents, "livekit.plugins": plugins,
                      "livekit.plugins.google": google}.items():
        monkeypatch.setitem(sys.modules, name, mod)


class FakeRoom:
    def on(self, name):
        return lambda fn: fn


class FakeCtx:
    def __init__(self):
        self.job = types.SimpleNamespace(metadata=json.dumps({"interview_id": "i1", "language": "es"}))
        self.room = FakeRoom()

    async def wait_for_participant(self):
        return types.SimpleNamespace(identity="person-P1")


def test_run_session_greets_once_from_on_enter_with_default_turn_detection(clean_env, monkeypatch):
    created = []
    fake_livekit(monkeypatch, created)
    monkeypatch.setenv("WORKER_TOKEN", "wtok")

    async def go():
        await worker.run_session(FakeCtx())
        for task in asyncio.all_tasks() - {asyncio.current_task()}:
            task.cancel()  # sender and hard cap

    asyncio.run(go())
    (session,) = created
    assert session.calls == [worker.greeting_instructions("es")]  # once, not again after start
    assert session.llm.kw == {"voice": "Puck", "model": worker.DEFAULT_MODEL}  # no realtime_input_config
    assert session.room_options.kw == {"participant_identity": "person-P1"}


# ---- prewarm ----

def test_main_registers_prewarm(monkeypatch):
    seen = {}
    agents = types.ModuleType("livekit.agents")
    agents.WorkerOptions = lambda **kw: kw
    agents.cli = types.SimpleNamespace(run_app=lambda opts: seen.update(opts))
    monkeypatch.setitem(sys.modules, "livekit", types.ModuleType("livekit"))
    monkeypatch.setitem(sys.modules, "livekit.agents", agents)
    monkeypatch.setenv("WORKER_TOKEN", "wtok")
    worker.main()
    assert seen["prewarm_fnc"] is worker.prewarm and seen["agent_name"] == "interviewer"
    assert pickle.loads(pickle.dumps(worker.prewarm)) is worker.prewarm  # pickled to job processes like entrypoint


def test_prewarm_imports_the_heavy_modules(monkeypatch):
    imported = []
    real_import = __import__

    def spy(name, *args, **kwargs):
        if name.startswith(("livekit", "google")):
            imported.append(name)
            return types.ModuleType(name)
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr("builtins.__import__", spy)
    worker.prewarm(object())
    assert {"google.genai.types", "livekit.agents", "livekit.plugins.google"} <= set(imported)
