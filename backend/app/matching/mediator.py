"""Two-call mediator. The scorer reads secrets and returns numbers; the writer never sees a vault object."""
from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from app.contracts import AgentCard, Conversation
from app.interview.card import normalize
from app.matching import claude_client, vault

log = logging.getLogger(__name__)
PROMPTS = Path(__file__).parent / "prompts"
SCORE_PROMPTS = {"v2": "score.v2.md", "v3": "score.v3.md"}
DEFAULT_SCORE_PROMPT = "v3"  # v3 by default since the decide rule went to 60 / min 2 (#154); v2 with PART3_SCORE_PROMPT
DEFAULT_QUESTION = "What are you focusing on this quarter?"
MAX_ITEMS = 3


def conservative() -> dict:
    """Fresh fields for the verdict returned when the scorer fails."""
    return dict(value_for_a=0, value_for_b=0, dealbreaker_hit=False, outcome="no", evidence=[], first_question="", reasons=[])


def defang(text: str) -> str:
    """Data goes between tags in the prompt: neutralize angle brackets so it cannot close or open a tag."""
    return text.replace("<", "\u2039").replace(">", "\u203a")


class Score(BaseModel):
    value_for_a: int = Field(ge=0, le=5)
    value_for_b: int = Field(ge=0, le=5)
    dealbreaker_hit: bool
    outcome: Literal["yes", "yes_if", "no"]
    has_public_topic: bool


class Words(BaseModel):
    topic: str
    reasons: list[str]
    evidence: list[str]
    first_question: str


def _prompt(name: str) -> str:
    return (PROMPTS / name).read_text(encoding="utf-8")


def _bullets(items: list[str]) -> str:
    return "\n".join(f"- {i}" for i in items) or "- (none)"


def public_card(card: AgentCard, ask: list[str]) -> str:
    """Public fields plus the ask items' text. Never private_goal or dealbreakers."""
    return defang(f"person: {card.person_id}\nsummary: {card.summary}\nwants:\n{_bullets(card.wants)}\n"
                  f"offers:\n{_bullets(card.offers)}\nstyle: {card.style or '(none)'}\nshared when asked:\n{_bullets(ask)}")


def transcript_text(conv: Conversation) -> str:
    lines = [f"[{t.speaker}] {t.text}" for t in conv.turns]
    return defang("\n".join(lines))


def debrief_text(conv: Conversation) -> str:
    """Each agent's post-call answers as `person_id: key=value` lines. Scorer only: it is private to each side."""
    debrief = getattr(conv, "debrief", None)  # Part 2 may add it: person_id -> {key: value}
    if not isinstance(debrief, dict):
        return ""
    lines = []
    for pid, answers in debrief.items():
        if isinstance(answers, dict):
            lines.extend(f"{pid}: {k}={' '.join(str(v).split())}" for k, v in answers.items())
        else:
            lines.append(f"{pid}: {' '.join(str(answers).split())}")
    return defang("\n".join(lines))


def _ask_texts(card: AgentCard, use_vault: bool = True) -> list[str]:
    """The card's own `ask` tier (Part 2, from Person.extra["ask"]) when it has one, else the vault's ask items."""
    if card.ask:
        return list(card.ask)
    entry = vault.get(card.person_id) if use_vault else None
    return [i.text for i in entry.ask] if entry else []


def said_in(texts: list[str], conv: Conversation, speaker: str) -> list[str]:
    """The texts whose normalized form appears, on word boundaries, inside one turn spoken by `speaker`."""
    turns = [f" {normalize(t.text)} " for t in conv.turns if t.speaker == speaker]
    return [t for t in texts if (n := normalize(t)) and any(f" {n} " in turn for turn in turns)]


def writer_input(public_a: str, public_b: str, transcript: str) -> str:
    """Built from public strings only: no vault object can reach the writer."""
    public_a, public_b, transcript = defang(public_a), defang(public_b), defang(transcript)
    return f"<card_a>\n{public_a}\n</card_a>\n<card_b>\n{public_b}\n</card_b>\n<transcript>\n{transcript}\n</transcript>"


def _private_notes(card: AgentCard, entry: "vault.VaultEntry | None") -> str:
    secrets = [i.text for i in entry.secrets] if entry else []
    avoid = list(entry.do_not_tell) if entry else []
    return defang(f"private goal: {card.private_goal or '(none)'}\ndealbreakers:\n{_bullets(card.dealbreakers)}\n"
                  f"secrets:\n{_bullets(secrets)}\ndo not tell:\n{_bullets(avoid)}")


def scorer_input(conv: Conversation, a: AgentCard, b: AgentCard, use_vault: bool = True) -> str:
    ea = vault.get(a.person_id) if use_vault else None
    eb = vault.get(b.person_id) if use_vault else None
    ask_a, ask_b = _ask_texts(a, use_vault), _ask_texts(b, use_vault)
    out = f"<card_a>\n{public_card(a, ask_a)}\n</card_a>\n<card_b>\n{public_card(b, ask_b)}\n</card_b>\n"
    out += f"<private_a>\n{_private_notes(a, ea)}\n</private_a>\n<private_b>\n{_private_notes(b, eb)}\n</private_b>\n"
    out += f"<transcript>\n{transcript_text(conv)}\n</transcript>"
    debrief = debrief_text(conv)
    return out + (f"\n<debrief>\n{debrief}\n</debrief>" if debrief else "")


def score_prompt_version() -> str:
    """PART3_SCORE_PROMPT picks the scorer prompt (v2 or v3, #154). Unknown values fall back to the default."""
    raw = (os.getenv("PART3_SCORE_PROMPT") or DEFAULT_SCORE_PROMPT).strip().lower()
    if raw not in SCORE_PROMPTS:
        log.warning("unknown PART3_SCORE_PROMPT, using %s", DEFAULT_SCORE_PROMPT)
        return DEFAULT_SCORE_PROMPT
    return raw


def score_pair(conv: Conversation, a: AgentCard, b: AgentCard, use_vault: bool = True) -> Score:
    """Sonnet. Reads both cards, private notes and secrets (if use_vault) and the transcript. Numbers only."""
    prompt = _prompt(SCORE_PROMPTS[score_prompt_version()])
    return claude_client.ask(claude_client.SONNET, prompt, scorer_input(conv, a, b, use_vault), Score)


def write_pair(conv: Conversation, a: AgentCard, b: AgentCard) -> Words:
    """Sonnet. Public cards, ask items their owner actually said, and the transcript. Never a vault object,
    secret, private note or an ask item that was not said (the other side never shared it)."""
    ask_a, ask_b = said_in(_ask_texts(a), conv, a.person_id), said_in(_ask_texts(b), conv, b.person_id)
    user = writer_input(public_card(a, ask_a), public_card(b, ask_b), transcript_text(conv))
    return claude_client.ask(claude_client.SONNET, _prompt("write.v1.md"), user, Words)


def quotes_in_transcript(quotes: list[str], conv: Conversation) -> list[str]:
    """Quotes found verbatim (normalized, on word boundaries) in a turn's text."""
    turns = [f" {normalize(t.text)} " for t in conv.turns]
    out = []
    for q in quotes:
        n = normalize(q)
        if n and any(f" {n} " in t for t in turns):
            out.append(q)
    return out
