"""LiveKit server side of the voice interview: room, agent dispatch and the person's token.

Every LiveKit name (all [UNVERIFIED], livekit-api is not installed here) lives in create_voice_session so a fix
after the first real run is local. The package is imported lazily: the app and the tests load without it.
"""
from __future__ import annotations

import asyncio
import json
import logging
import os

log = logging.getLogger(__name__)

AGENT_NAME = "interviewer"  # must match the worker's registration (worker/main.py)
ENV_VARS = ("LIVEKIT_URL", "LIVEKIT_API_KEY", "LIVEKIT_API_SECRET")


class VoiceUnavailable(Exception):
    """Voice cannot start (not configured, package missing or LiveKit failing). The message is safe to show."""


def room_name(iid: str) -> str:
    return f"interview-{iid}"


async def _create(api, url: str, key: str, secret: str, iid: str, language: str, identity: str) -> dict:
    room = room_name(iid)
    lk = api.LiveKitAPI(url, key, secret)
    try:
        await lk.room.create_room(api.CreateRoomRequest(name=room))  # no metadata: every participant can read it
        await lk.agent_dispatch.create_dispatch(api.CreateAgentDispatchRequest(
            agent_name=AGENT_NAME, room=room, metadata=json.dumps({"interview_id": iid, "language": language})))
    finally:
        await lk.aclose()
    token = (api.AccessToken(key, secret).with_identity(identity)
             .with_grants(api.VideoGrants(room_join=True, room=room)).to_jwt())
    return {"url": url, "token": token, "room": room}


def create_voice_session(iid: str, language: str, identity: str) -> dict:
    """Create the room, dispatch the interviewer agent with its config and mint the person's token."""
    missing = [n for n in ENV_VARS if not os.getenv(n)]
    if missing:
        raise VoiceUnavailable("voice is not configured: set " + ", ".join(missing))
    try:
        from livekit import api  # type: ignore[import-not-found]
    except ImportError:
        raise VoiceUnavailable("voice is not available: the livekit-api package is not installed") from None
    url, key, secret = (os.environ[n] for n in ENV_VARS)
    try:
        return asyncio.run(_create(api, url, key, secret, iid, language, identity))
    except Exception as exc:  # LiveKit errors may carry the server URL or key: log the type only
        log.warning("livekit voice session failed (%s)", type(exc).__name__)
        raise VoiceUnavailable("voice session could not be created, try again or use text") from None
