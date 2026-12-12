"""LiveKit server side of the voice interview: room, agent dispatch and the person's token.

Every LiveKit name (all [UNVERIFIED], livekit-api is not installed here) lives in create_voice_session so a fix
after the first real run is local. The package is imported lazily: the app and the tests load without it.
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
from datetime import timedelta

log = logging.getLogger(__name__)

AGENT_NAME = "interviewer"  # must match the worker's registration (worker/main.py)
TOKEN_TTL_MINUTES = 15
ENV_VARS = ("LIVEKIT_URL", "LIVEKIT_API_KEY", "LIVEKIT_API_SECRET")


GENERIC = "voice unavailable, use text"


class VoiceUnavailable(Exception):
    """Voice cannot start (not configured, package missing or LiveKit failing). The message is safe to show."""


def room_name(iid: str) -> str:
    return f"interview-{iid}"


def dispatch_metadata(iid: str, language: str, started_at: float | None) -> dict:
    """What the worker reads from the dispatch. started_at is the interview's start, so the worker's hard cap
    counts from the same moment as the API's can_end, not from when the person joined the room."""
    data: dict = {"interview_id": iid, "language": language}
    if started_at is not None:
        data["started_at"] = started_at
    return data


async def _create(api, url: str, key: str, secret: str, iid: str, language: str, identity: str,
                  dispatch: bool, started_at: float | None = None) -> dict:
    room = room_name(iid)
    if dispatch:
        lk = api.LiveKitAPI(url, key, secret)  # [UNVERIFIED] may want https:// instead of wss://
        try:
            await lk.room.create_room(api.CreateRoomRequest(name=room))  # no metadata: every participant can read it
            await lk.agent_dispatch.create_dispatch(api.CreateAgentDispatchRequest(
                agent_name=AGENT_NAME, room=room, metadata=json.dumps(dispatch_metadata(iid, language, started_at))))
        finally:
            await lk.aclose()
    token = (api.AccessToken(key, secret).with_identity(identity)
             .with_ttl(timedelta(minutes=TOKEN_TTL_MINUTES))  # [UNVERIFIED]
             .with_grants(api.VideoGrants(room_join=True, room=room)).to_jwt())
    return {"url": url, "token": token, "room": room}


def create_voice_session(iid: str, language: str, identity: str, dispatch: bool = True,
                         started_at: float | None = None) -> dict:
    """Create the room, dispatch the interviewer agent with its config and mint the person's token.
    dispatch=False only mints a fresh token for a room that was already dispatched."""
    missing = [n for n in ENV_VARS if not os.getenv(n)]
    if missing:
        log.warning("voice not configured, missing: %s", ", ".join(missing))
        raise VoiceUnavailable(GENERIC)
    try:
        from livekit import api  # type: ignore[import-not-found]
    except ImportError:
        log.warning("voice unavailable: the livekit-api package is not installed")
        raise VoiceUnavailable(GENERIC) from None
    url, key, secret = (os.environ[n] for n in ENV_VARS)
    try:
        return asyncio.run(_create(api, url, key, secret, iid, language, identity, dispatch, started_at))
    except Exception as exc:  # LiveKit errors may carry the server URL or key: log the type only
        log.warning("livekit voice session failed (%s)", type(exc).__name__)
        raise VoiceUnavailable(GENERIC) from None
