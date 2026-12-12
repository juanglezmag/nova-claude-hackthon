"""Voice interview worker: Gemini Live on LiveKit. Run with `python -m app.interview.worker.main dev`.

The worker talks to the API over HTTP only (API_BASE_URL, header X-Worker-Token = WORKER_TOKEN). The pure logic
(instructions, the end_interview decision, the hard cap, transcript posting) is plain Python, tested without LiveKit.
Every livekit-agents / livekit-plugins-google name is in `run_session` and `main`, marked [UNVERIFIED]: neither package
is installed in this repo, so check them against the installed versions on the first real run.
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
DEFAULT_VOICE = "Puck"  # [UNVERIFIED] a Gemini Live prebuilt voice name; override with GEMINI_VOICE
SILENCE_MS = 2250  # [UNVERIFIED] end of turn after about 2 to 2.5 s of silence, low sensitivity (see run_session)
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


# ---- LiveKit glue (thin; every name here is [UNVERIFIED: check against installed versions]) ----

async def run_session(ctx) -> None:
    from google.genai import types  # [UNVERIFIED] used for the end-of-turn setting
    from livekit.agents import Agent, AgentSession, RoomInputOptions, function_tool  # [UNVERIFIED] livekit-agents 1.x
    from livekit.plugins import google  # [UNVERIFIED] livekit-plugins-google

    iid, language = parse_dispatch_metadata(ctx.job.metadata)  # dispatch metadata, never room metadata
    participant = await ctx.wait_for_participant()  # [UNVERIFIED] never greet an empty room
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
            await session.generate_reply(instructions=say)  # [UNVERIFIED]
        handle = getattr(session, "current_speech", None)  # [UNVERIFIED] may cut the goodbye short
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
                await ctx.room.local_participant.publish_data(  # [UNVERIFIED]
                    json.dumps(CARD_READY), reliable=True, topic=DATA_TOPIC)
        except Exception as exc:
            log.warning("card_ready not sent (%s)", type(exc).__name__)
        sender_task.cancel()
        state.api.close()
        ctx.shutdown()  # [UNVERIFIED] leaves the room

    async def hard_cap() -> None:
        await asyncio.sleep(max(0.0, state.started_at + script.HARD_CAP_SECONDS - time.time()))
        if hard_cap_due(state.started_at, time.time()):
            await leave(card_ready=True, say=closing_instructions(language))

    class Interviewer(Agent):
        @function_tool
        async def end_interview(self) -> str:
            """Call once every topic is covered and you have said the closing line."""
            reply = state.try_end()
            if state.ended:
                spawn(leave(card_ready=True))  # the model speaks the goodbye from this reply
            return reply

    model_kwargs = {"model": os.environ["GEMINI_MODEL"]} if os.getenv("GEMINI_MODEL") else {}
    session = AgentSession(llm=google.beta.realtime.RealtimeModel(  # [UNVERIFIED] class path and kwargs
        voice=os.getenv("GEMINI_VOICE", DEFAULT_VOICE),
        # input transcription: rely on the plugin default [UNVERIFIED that it is on]; instructions live on the Agent
        realtime_input_config=types.RealtimeInputConfig(  # [UNVERIFIED] end of turn: ~2.25 s silence, low sensitivity
            automatic_activity_detection=types.AutomaticActivityDetection(
                end_of_speech_sensitivity=types.EndSensitivity.END_SENSITIVITY_LOW, silence_duration_ms=SILENCE_MS)),
        **model_kwargs,
    ))

    @session.on("conversation_item_added")  # [UNVERIFIED] event name; fires once per committed turn
    def _on_item(ev) -> None:
        role = {"user": "user", "assistant": "agent"}.get(getattr(ev.item, "role", ""))
        text = getattr(ev.item, "text_content", "") or ""
        if role and text.strip():
            queue.put_nowait((role, text))

    @ctx.room.on("participant_disconnected")  # [UNVERIFIED] event name and handler signature (rtc.Room)
    def _on_disconnect(p) -> None:
        if should_leave_on_disconnect(getattr(p, "identity", None), participant.identity):
            spawn(leave(card_ready=False))  # abandoned: no closing line, stop burning minutes

    await session.start(room=ctx.room, agent=Interviewer(instructions=build_instructions(language)),
                        room_input_options=RoomInputOptions(participant_identity=participant.identity))  # [UNVERIFIED]
    spawn(hard_cap())
    await session.generate_reply(instructions=greeting_instructions(language))  # [UNVERIFIED]


async def entrypoint(ctx) -> None:
    """Module level on purpose: LiveKit starts each job in a subprocess and pickles this function (#173)."""
    await ctx.connect()
    await run_session(ctx)


def main() -> None:
    require_worker_token()  # fail at start, not on the first turn
    from livekit.agents import WorkerOptions, cli  # [UNVERIFIED]

    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint, agent_name=voice.AGENT_NAME))  # reads `dev` from argv


if __name__ == "__main__":
    main()
