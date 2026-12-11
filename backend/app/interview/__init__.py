"""Part 3 (interview). Video or audio intro that gives the agent personality. Replace the stub, keep the signature."""
from __future__ import annotations

from app.contracts import IntroResult


def intro_from_media(media: bytes, mime: str) -> IntroResult:
    """Video or audio bytes to transcript and speaking style. STUB: empty result.
    Budget from the product notes: about 5 EUR per interview for the demo."""
    return IntroResult(transcript="", style="")

from app.interview.routes import router  # noqa: E402,F401  (import stays light: no livekit)
