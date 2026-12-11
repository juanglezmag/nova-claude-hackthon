"""Voice interview worker: Gemini Live on LiveKit. Run with `python -m app.interview.worker.main dev`.

The worker talks to the API over HTTP only (API_BASE_URL, header X-Worker-Token = WORKER_TOKEN). The pure logic
(instructions, the end_interview decision, transcript posting) is plain Python, tested without LiveKit. Every
livekit-agents / livekit-plugins-google name is in `run_session` and `main`, marked [UNVERIFIED]: neither package is
installed in this repo, so check them against the installed versions on the first real run.
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import time
from pathlib import Path

import httpx

from app.interview import script, voice

log = logging.getLogger("interview.worker")

VOICE_RULES = Path(__file__).parent / "prompts" / "voice.v1.md"
NOT_YET = "Not yet, continue with the next topic"
CARD_READY = {"type": "card_ready"}
DEFAULT_API_BASE = "http://localhost:8000"
DEFAULT_VOICE = "Puck"  # [UNVERIFIED] a Gemini Live prebuilt voice name; override with GEMINI_VOICE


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
    language = data.get("language") if isinstance(data, dict) else None
    return iid, language if language in ("es", "en") else "es"


def build_instructions(language: str) -> str:
    """Shared interviewer script (voice mode mentions end_interview) plus the voice-only rules."""
    return script.script_prompt(language, "voice") + "\n\n" + VOICE_RULES.read_text(encoding="utf-8").split("-->", 1)[-1].strip()


def greeting_instructions(language: str) -> str:
    """A realtime model has no separate text-to-speech, so the opening is a paraphrase target, not verbatim."""
    lang = "Spanish" if language == "es" else "English"
    return (f"Greet the person now in {lang}, in your own words, conveying: \"{script.OPENING[language]}\" "
            "Then ask the first topic.")


def end_interview_reply(started_at: float, now: float, user_turns: int) -> tuple[bool, str]:
    """(allowed, text for the model). Not allowed until every topic had an answer, or at the hard cap."""
    if script.can_end(started_at, now, user_turns):
        return True, script.CLOSING["en"]
    return False, NOT_YET


class ApiClient:
    """The worker's only side effect: committed transcript turns to the API. Never logs turn text."""

    def __init__(self, base_url: str | None = None, token: str | None = None,
                 client: httpx.Client | None = None):
        self.base_url = (base_url or os.getenv("API_BASE_URL") or DEFAULT_API_BASE).rstrip("/")
        self.token = token if token is not None else os.getenv("WORKER_TOKEN", "")
        self._client = client or httpx.Client(timeout=10)

    def post_turn(self, iid: str, role: str, text: str) -> bool:
        """Store one committed turn. Blank text is skipped; failures are logged by status or type and return False."""
        if not text.strip():
            return False
        try:
            r = self._client.post(f"{self.base_url}/interviews/{iid}/transcript",
                                  json={"role": role, "text": text}, headers={"X-Worker-Token": self.token})
        except httpx.HTTPError as exc:
            log.warning("transcript not stored (%s)", type(exc).__name__)
            return False
        if r.status_code != 204:
            log.warning("transcript not stored (HTTP %s)", r.status_code)
            return False
        return True


class InterviewState:
    """Counts the person's answered turns and decides end_interview."""

    def __init__(self, iid: str, language: str, api: ApiClient, started_at: float | None = None):
        self.iid, self.language, self.api = iid, language, api
        self.started_at = time.time() if started_at is None else started_at
        self.user_turns = 0
        self.ended = False

    def record(self, role: str, text: str) -> bool:
        """role is 'user' or 'agent' (the model's 'assistant' is mapped by the caller)."""
        if role == "user" and text.strip():
            self.user_turns += 1
        return self.api.post_turn(self.iid, role, text)

    def try_end(self, now: float | None = None) -> str:
        allowed, text = end_interview_reply(self.started_at, time.time() if now is None else now, self.user_turns)
        self.ended = self.ended or allowed
        return text


# ---- LiveKit glue (thin; every name here is [UNVERIFIED: check against installed versions]) ----

async def run_session(ctx) -> None:
    from livekit.agents import Agent, AgentSession, function_tool  # [UNVERIFIED] livekit-agents 1.x
    from livekit.plugins import google  # [UNVERIFIED] livekit-plugins-google

    iid, language = parse_dispatch_metadata(ctx.job.metadata)  # dispatch metadata, never room metadata
    state = InterviewState(iid, language, ApiClient())
    queue: asyncio.Queue = asyncio.Queue()  # one consumer keeps turns in order

    async def sender() -> None:
        while True:
            role, text = await queue.get()
            try:
                await asyncio.to_thread(state.record, role, text)
            finally:
                queue.task_done()

    sender_task = asyncio.create_task(sender())

    class Interviewer(Agent):
        @function_tool
        async def end_interview(self) -> str:
            """Call once every topic is covered and you have said the closing line."""
            reply = state.try_end()
            if state.ended:
                asyncio.create_task(leave())
            return reply

    async def leave() -> None:
        handle = getattr(session, "current_speech", None)  # [UNVERIFIED] let the closing line finish playing
        if handle is not None:
            await handle.wait_for_playout()
        await queue.join()
        await ctx.room.local_participant.publish_data(json.dumps(CARD_READY), reliable=True)  # [UNVERIFIED]
        sender_task.cancel()
        ctx.shutdown()  # [UNVERIFIED] leaves the room

    session = AgentSession(llm=google.beta.realtime.RealtimeModel(  # [UNVERIFIED] class path and kwargs
        voice=os.getenv("GEMINI_VOICE", DEFAULT_VOICE),
        instructions=build_instructions(language),
        input_audio_transcription=google.types.AudioTranscriptionConfig(),
    ))

    @session.on("conversation_item_added")  # [UNVERIFIED] event name; fires once per committed turn
    def _on_item(ev) -> None:
        role = {"user": "user", "assistant": "agent"}.get(getattr(ev.item, "role", ""))
        text = getattr(ev.item, "text_content", "") or ""
        if role and text.strip():
            queue.put_nowait((role, text))

    await session.start(room=ctx.room, agent=Interviewer(instructions=build_instructions(language)))
    await session.generate_reply(instructions=greeting_instructions(language))  # [UNVERIFIED]


def main() -> None:
    from livekit.agents import WorkerOptions, cli  # [UNVERIFIED]

    async def entrypoint(ctx) -> None:
        await ctx.connect()
        await run_session(ctx)

    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint, agent_name=voice.AGENT_NAME))  # reads `dev` from argv


if __name__ == "__main__":
    main()
