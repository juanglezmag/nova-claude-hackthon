"""Voice interview worker: Gemini Live on LiveKit. Run with `python -m app.interview.worker.main dev`.

The worker talks to the API over HTTP only (API_BASE_URL, header X-Worker-Token = WORKER_TOKEN). The pure logic
(instructions, the end_interview decision, the hard cap, transcript posting) is plain Python, tested without LiveKit.
The livekit-agents / livekit-plugins-google names in `run_session`, `prewarm` and `main` were read against the installed
1.9.2 source (C4 voice fix). What only a real LiveKit room and Gemini key can show is still marked [UNVERIFIED].
The worker never calls /finish (owner-only): it sends the data message card_ready and the web client does.
"""
from __future__ import annotations

import asyncio
import json
import logging
import math
import os
import re
import time
from pathlib import Path

import httpx

from app.interview import script, voice

log = logging.getLogger("interview.worker")

VOICE_RULES = Path(__file__).parent / "prompts" / "voice.v1.md"
NOT_YET = "Not yet, continue with the next topic"
CARD_READY = {"type": "card_ready"}
DATA_TOPIC = "interview"
DEFAULT_API_BASE = "http://localhost:8000"
DEFAULT_VOICE = "Puck"  # in the plugin's Voice list and its default (api_proto.py); override with GEMINI_VOICE
# Used when GEMINI_MODEL is unset. In the plugin's LiveAPIModels and KNOWN_GEMINI_API_MODELS (realtime_api.py). Not the
# plugin default (gemini-2.5-flash-native-audio-preview-12-2025): on 2.5 generate_reply sends our instructions as a
# model turn plus a "." user turn, and production got an empty turn back (no greeting). On 3.1 the plugin sends them as
# a user turn instead. [UNVERIFIED: needs a live test] Set GEMINI_MODEL to go back to 2.5.
DEFAULT_MODEL = "gemini-3.1-flash-live-preview"
SILENCE_MS = 2250  # [UNVERIFIED] only with VOICE_CUSTOM_VAD=1: end of turn after ~2.25 s of silence, low sensitivity
GREETING_ATTEMPTS = 2  # one retry when the model answers the greeting with an empty turn (generate_reply times out)
LEAVE_GRACE_SECONDS = 15  # absolute stop for the whole wind-down, even if playout never ends
FLUSH_SECONDS = 5  # how long leave waits for queued turns to be stored
RETRY_BACKOFF_SECONDS = 0.5


class FatalTranscriptError(Exception):
    """The API refused the worker (401 token, 404 interview): nothing this job says will be stored."""


def language_name(language: str) -> str:
    return "Spanish" if language == "es" else "English"


# ---- pure logic (tested without LiveKit) ----

def parse_dispatch_metadata(raw: str | None) -> tuple[str, str]:
    """(interview_id, language) from the dispatch metadata. Raises ValueError when it is unusable."""
    try:
        data = json.loads(raw or "")
        iid = data["interview_id"]
    except (ValueError, KeyError, TypeError):
        raise ValueError("dispatch metadata must be JSON with an interview_id") from None
    if not isinstance(iid, str) or not iid:
        raise ValueError("dispatch metadata must be JSON with an interview_id")
    language = data.get("language")
    return iid, language if language in ("es", "en") else "es"


def dispatch_started_at(raw: str | None, now: float) -> float:
    """The interview's start from the dispatch metadata, so the hard cap matches the API's can_end.
    Falls back to `now` (the person joining) when it is missing or unusable, and never lies in the future."""
    try:
        value = json.loads(raw or "").get("started_at")
    except (ValueError, AttributeError):
        return now
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
        return now
    return min(float(value), now)


def build_instructions(language: str) -> str:
    """Shared interviewer script (voice mode mentions end_interview) plus the voice-only rules."""
    rules = re.sub(r"\A\s*<!--.*?-->[ \t]*\n?", "", VOICE_RULES.read_text(encoding="utf-8"), count=1, flags=re.S)
    return script.script_prompt(language, "voice") + "\n\n" + rules.strip()


def greeting_instructions(language: str) -> str:
    """A realtime model has no separate text-to-speech, so the opening is a paraphrase target, not verbatim."""
    return (f"Greet the person now in {language_name(language)}, in your own words. Say that you are an AI assistant "
            f"and convey: \"{script.OPENING[language]}\" Then ask the first topic.")


def closing_instructions(language: str) -> str:
    return f"Say this closing line now in {language_name(language)}, in your own words: \"{script.CLOSING[language]}\""


def failure_instructions(language: str) -> str:
    return (f"Tell the person in {language_name(language)}, in one short sentence, that something went wrong and "
            "that they should switch to the text interview. Do not ask anything else.")


def hard_cap_due(started_at: float, now: float) -> bool:
    return now - started_at >= script.HARD_CAP_SECONDS


def end_interview_reply(started_at: float, now: float, user_turns: int, language: str = "en") -> tuple[bool, str]:
    """(allowed, text for the model). Not allowed until enough answers arrived, or at the hard cap.
    In voice `user_turns` counts committed speech segments, so it is a proxy for topics, not proof of them."""
    if script.can_end(started_at, now, user_turns):
        return True, f"Interview ended. Say a one-sentence goodbye in {language_name(language)}."
    return False, NOT_YET


def should_leave_on_disconnect(identity: str | None, bound_identity: str | None) -> bool:
    """True when the interviewed participant (and nobody else) disconnected: the session is abandoned."""
    return bool(identity) and identity == bound_identity


def require_worker_token() -> str:
    token = os.getenv("WORKER_TOKEN", "")
    if not token:
        raise SystemExit("WORKER_TOKEN is not set: the worker cannot store transcripts, refusing to start")
    return token


class ApiClient:
    """The worker's only side effect: committed transcript turns to the API. Never logs turn text."""

    def __init__(self, base_url: str | None = None, token: str | None = None,
                 client: httpx.Client | None = None, backoff: float = RETRY_BACKOFF_SECONDS):
        self.base_url = (base_url or os.getenv("API_BASE_URL") or DEFAULT_API_BASE).rstrip("/")
        self.token = require_worker_token() if token is None else token
        if not self.token:
            raise ValueError("WORKER_TOKEN must not be empty")
        self._client = client or httpx.Client(timeout=10)
        self._backoff = backoff

    def close(self) -> None:
        self._client.close()

    def post_turn(self, iid: str, role: str, text: str) -> bool:
        """Store one committed turn. Blank text is skipped. One retry on 5xx or transport errors.
        Raises FatalTranscriptError on 401/404; other failures are logged (status or type only) and return False."""
        if not text.strip():
            return False
        for attempt in (1, 2):
            try:
                r = self._client.post(f"{self.base_url}/interviews/{iid}/transcript",
                                      json={"role": role, "text": text}, headers={"X-Worker-Token": self.token})
                status = r.status_code
            except httpx.HTTPError as exc:
                status, why = 0, type(exc).__name__
            else:
                why = f"HTTP {status}"
            if status == 204:
                return True
            if status in (401, 404):
                log.error("transcript refused (%s), the job cannot continue", why)
                raise FatalTranscriptError(why)
            log.warning("transcript not stored (%s)", why)
            if attempt == 1 and (status == 0 or status >= 500):
                time.sleep(self._backoff)
                continue
            return False
        return False


class InterviewState:
    """Counts the person's answered turns, decides end_interview and remembers a fatal API failure."""

    def __init__(self, iid: str, language: str, api: ApiClient, started_at: float | None = None):
        self.iid, self.language, self.api = iid, language, api
        self.started_at = time.time() if started_at is None else started_at
        self.user_turns = 0
        self.ended = False
        self.failed = False
        self.leaving = False  # leave runs once, so card_ready is sent once

    def record(self, role: str, text: str) -> bool:
        """role is 'user' or 'agent' (the model's 'assistant' is mapped by the caller)."""
        if role == "user" and text.strip():
            self.user_turns += 1
        try:
            return self.api.post_turn(self.iid, role, text)
        except FatalTranscriptError:
            self.failed = True
            return False

    def try_end(self, now: float | None = None) -> str:
        allowed, text = end_interview_reply(
            self.started_at, time.time() if now is None else now, self.user_turns, self.language)
        self.ended = self.ended or allowed
        return text


def custom_vad_enabled() -> bool:
    return os.getenv("VOICE_CUSTOM_VAD", "").strip().lower() in ("1", "true", "yes", "on")


def realtime_model_kwargs() -> dict:
    """kwargs for google.realtime.RealtimeModel. By default only voice and model, so the plugin keeps Gemini's own
    turn detection. VOICE_CUSTOM_VAD=1 adds our slower end-of-turn setting (it may keep a turn open in a noisy room)."""
    kwargs: dict = {"voice": os.getenv("GEMINI_VOICE") or DEFAULT_VOICE,
                    "model": os.getenv("GEMINI_MODEL") or DEFAULT_MODEL}
    if custom_vad_enabled():
        from google.genai import types  # only the worker image has google-genai

        kwargs["realtime_input_config"] = types.RealtimeInputConfig(
            automatic_activity_detection=types.AutomaticActivityDetection(
                end_of_speech_sensitivity=types.EndSensitivity.END_SENSITIVITY_LOW, silence_duration_ms=SILENCE_MS))
    return kwargs


async def greet(session, language: str, attempts: int = GREETING_ATTEMPTS) -> bool:
    """Speak the opening. Called from Interviewer.on_enter (the pattern of livekit's basic_agent example).
    A failed realtime reply does not raise: SpeechHandle.exception() holds it (e.g. RealtimeError when Gemini answers
    with an empty turn), so check it, log it and retry once. Never raises: a missing greeting must not kill the job."""
    for attempt in range(1, attempts + 1):
        try:
            handle = session.generate_reply(instructions=greeting_instructions(language))
            await handle
            error = handle.exception()
        except Exception as exc:
            error = exc
        if error is None:
            log.info("greeting spoken (attempt %d)", attempt)
            return True
        log.warning("greeting failed (%s), attempt %d of %d", type(error).__name__, attempt, attempts)
    log.error("no greeting after %d attempts; waiting for the person to speak", attempts)
    return False


def prewarm(proc) -> None:
    """WorkerOptions.prewarm_fnc: import the heavy modules once per process, before a job arrives. Production logged
    'event loop blocked during import; preload the module in prewarm' (3.9 s) when the job imported them.
    The plugin also must register on the main thread (livekit.agents.plugin.Plugin.register_plugin)."""
    import google.genai.types  # noqa: F401
    import livekit.agents  # noqa: F401
    import livekit.plugins.google  # noqa: F401

    log.info("worker process prewarmed")


# ---- LiveKit glue (thin; names checked against livekit-agents 1.9.2 source unless marked [UNVERIFIED]) ----

async def run_session(ctx) -> None:
    from livekit.agents import Agent, AgentSession, function_tool, room_io
    from livekit.plugins import google

    iid, language = parse_dispatch_metadata(ctx.job.metadata)  # dispatch metadata, never room metadata
    participant = await ctx.wait_for_participant()  # JobContext.wait_for_participant; never greet an empty room
    # the clock counts from the interview's start (the API's can_end uses the same), not from the person joining
    state = InterviewState(iid, language, ApiClient(), started_at=dispatch_started_at(ctx.job.metadata, time.time()))
    queue: asyncio.Queue = asyncio.Queue()  # one consumer keeps turns in order
    background: set[asyncio.Task] = set()  # keep references so tasks are not garbage collected

    def spawn(coro) -> asyncio.Task:
        task = asyncio.create_task(coro)
        background.add(task)
        task.add_done_callback(background.discard)
        return task

    async def sender() -> None:
        while True:
            role, text = await queue.get()
            try:
                if not state.failed:
                    await asyncio.to_thread(state.record, role, text)
                    if state.failed:
                        spawn(leave(card_ready=False, say=failure_instructions(language)))
            except Exception as exc:  # one bad turn must not stop the others
                log.warning("turn not stored (%s)", type(exc).__name__)
            finally:
                queue.task_done()

    sender_task = asyncio.create_task(sender())

    async def wind_down(say: str | None) -> None:
        if say:
            await session.generate_reply(instructions=say)  # awaiting the SpeechHandle waits for playout
        handle = getattr(session, "current_speech", None)  # [UNVERIFIED] behaviour: may cut the goodbye short
        if handle is not None:
            await handle.wait_for_playout()
        try:
            await asyncio.wait_for(queue.join(), timeout=FLUSH_SECONDS)
        except asyncio.TimeoutError:
            log.warning("leaving with unsent turns")

    async def leave(card_ready: bool, say: str | None = None) -> None:
        if state.leaving:
            return
        state.leaving = True
        try:
            await asyncio.wait_for(wind_down(say), timeout=LEAVE_GRACE_SECONDS)
        except Exception as exc:  # includes the grace timeout: stop anyway
            log.warning("wind-down cut short (%s)", type(exc).__name__)
        try:
            if card_ready:
                await ctx.room.local_participant.publish_data(  # rtc.LocalParticipant.publish_data
                    json.dumps(CARD_READY), reliable=True, topic=DATA_TOPIC)
        except Exception as exc:
            log.warning("card_ready not sent (%s)", type(exc).__name__)
        sender_task.cancel()
        state.api.close()
        ctx.shutdown()  # JobContext.shutdown; leaves the room

    async def hard_cap() -> None:
        await asyncio.sleep(max(0.0, state.started_at + script.HARD_CAP_SECONDS - time.time()))
        if hard_cap_due(state.started_at, time.time()):
            await leave(card_ready=True, say=closing_instructions(language))

    class Interviewer(Agent):
        async def on_enter(self) -> None:
            # livekit's documented place for the first reply (examples/voice_agents/basic_agent.py)
            await greet(self.session, language)

        @function_tool
        async def end_interview(self) -> str:
            """Call once every topic is covered and you have said the closing line."""
            reply = state.try_end()
            if state.ended:
                spawn(leave(card_ready=True))  # the model speaks the goodbye from this reply
            return reply

    # input and output transcription are on by default in the plugin (AudioTranscriptionConfig()); instructions live
    # on the Agent. google.realtime is the documented path (google.beta.realtime is the same module re-exported).
    kwargs = realtime_model_kwargs()
    log.info("starting voice session (model=%s, custom_vad=%s)", kwargs["model"], "realtime_input_config" in kwargs)
    session = AgentSession(llm=google.realtime.RealtimeModel(**kwargs))

    @session.on("conversation_item_added")  # fires once per committed turn; the item can be a handoff (no role)
    def _on_item(ev) -> None:
        role = {"user": "user", "assistant": "agent"}.get(getattr(ev.item, "role", ""))
        text = getattr(ev.item, "text_content", "") or ""
        if role and text.strip():
            queue.put_nowait((role, text))

    @ctx.room.on("participant_disconnected")  # rtc.Room event, handler gets the RemoteParticipant
    def _on_disconnect(p) -> None:
        if should_leave_on_disconnect(getattr(p, "identity", None), participant.identity):
            spawn(leave(card_ready=False))  # abandoned: no closing line, stop burning minutes

    # RoomInputOptions is deprecated in 1.9.2 (room_io/types.py); RoomOptions takes participant_identity
    await session.start(room=ctx.room, agent=Interviewer(instructions=build_instructions(language)),
                        room_options=room_io.RoomOptions(participant_identity=participant.identity))
    spawn(hard_cap())


async def entrypoint(ctx) -> None:
    """Module level on purpose: LiveKit starts each job in a subprocess and pickles this function (#173)."""
    await ctx.connect()
    await run_session(ctx)


def main() -> None:
    require_worker_token()  # fail at start, not on the first turn
    from livekit.agents import WorkerOptions, cli

    # WorkerOptions is an alias of ServerOptions in 1.9.2; prewarm is module level so it pickles like entrypoint
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint, prewarm_fnc=prewarm, agent_name=voice.AGENT_NAME))


if __name__ == "__main__":
    main()
