"""Card writer: Sonnet drafts the card from the stored turns, then code validates it."""
from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from app.interview.card import InterviewCard, validate_card
from app.matching.claude_client import SONNET, ask

WRITER_TIMEOUT = 60.0  # [SPECULATION] not measured: a long transcript on Sonnet may need more

PROMPT = (Path(__file__).parent / "prompts" / "card_writer.v1.md")


class Interview(BaseModel):
    id: str
    person_id: str
    language: Literal["es", "en"]
    started_at: float
    turns: list[tuple[Literal["agent", "user"], str]] = []


def user_turns(iv: Interview) -> list[str]:
    return [t for role, t in iv.turns if role == "user"]


def render(iv: Interview) -> str:
    return "\n".join(f"{'INTERVIEWER' if r == 'agent' else 'PERSON'}: {t}" for r, t in iv.turns)


def write_card(iv: Interview) -> InterviewCard:
    system = PROMPT.read_text(encoding="utf-8")
    user = f"person_id: {iv.person_id}\nlanguage: {iv.language}\n\nTranscript:\n{render(iv)}"
    card = ask(SONNET, system, user, InterviewCard, timeout=WRITER_TIMEOUT)
    card = card.model_copy(update={"person_id": iv.person_id, "language": iv.language})
    return validate_card(card, user_turns(iv))
