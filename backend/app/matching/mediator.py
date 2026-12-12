"""Two-call mediator. The scorer reads secrets and returns numbers; the writer never sees a vault object."""
from __future__ import annotations

import logging
import os
import re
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
WRITE_PROMPTS = {"v1": "write.v1.md", "v2": "write.v2.md"}
DEFAULT_WRITE_PROMPT = "v2"  # v2 since #203: first names instead of A/B, and a reason also for "no"; v1 with PART3_WRITE_PROMPT
# The opening question when the writer gives none, in the conversation's language (#267 F4).
DEFAULT_QUESTIONS = {"es": "¿En qué te estás centrando este trimestre?",
                     "en": "What are you focusing on this quarter?"}
DEFAULT_QUESTION = DEFAULT_QUESTIONS["es"]
# A "no" with nothing public to say (#203), in the conversation's language.
NEUTRAL_NO_REASONS = {"es": "No hay un tema claro que os convenga tratar ahora",
                      "en": "There is no clear topic for you two to discuss right now"}
NEUTRAL_NO_REASON = NEUTRAL_NO_REASONS["es"]
_ES_WORDS = frozenset("que de el la los las y en un una es por con para pero mi tu su yo estoy busco tengo ya muy más también".split())
_EN_WORDS = frozenset("the and of to a in is for with but my your i am im looking have already very more also you".split())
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


def _identity(card: AgentCard) -> tuple[str, str]:
    """(first name, surname initial) from the platform store; ("", "") if unknown."""
    from app.platform.store import store

    p = store.people.get(card.person_id)
    words = (p.display_name or "").split() if p is not None else []
    if not words:
        return "", ""
    return words[0], (words[1][0] + "." if len(words) > 1 else "")


def display_label(card: AgentCard) -> str:
    """How the writer names a person: the first name from the platform store, else the public headline, else the id."""
    from app.platform.store import store

    first, _ = _identity(card)
    if first:
        return first
    p = store.people.get(card.person_id)
    if p is not None and (p.headline or "").strip():
        return p.headline.strip()
    return card.person_id


def pair_labels(a: AgentCard, b: AgentCard) -> tuple[str, str]:
    """Both names for one pair. Same first name: add each surname initial ("Ana G." and "Ana R.") when there is one."""
    la, lb = display_label(a), display_label(b)
    if la.casefold() != lb.casefold():
        return la, lb
    (_, ia), (_, ib) = _identity(a), _identity(b)
    return (f"{la} {ia}" if ia else la), (f"{lb} {ib}" if ib else lb)


_PERSON_LABEL = re.compile(r"\b(?:[Pp]ersona|[Pp]erson)\s+([AB])\b")


def name_labels(text: str, name_a: str, name_b: str) -> str:
    """Replace "Persona A" / "Person B" with the two names (#203). Bare letters stay: "A Lucía le interesa", "plan B" and
    "Serie A" are ordinary words, and write.v2 already asks for names."""
    names = {"A": name_a, "B": name_b}
    return _PERSON_LABEL.sub(lambda m: names[m[1]], text)


# Person ids that can reach the writer's text: kit R###, simulated S###, hackathon H###, job fair JS##, QR/LinkedIn
# sign-ups "L" + 8 hex (main.py). An id is only replaced when the store knows the person.
_PERSON_ID = re.compile(r"\b(?:[RSH]\d{3}|JS\d{2}|L(?=[0-9a-f]*\d)[0-9a-f]{6,})\b")


def _label_for_id(pid: str) -> str:
    """display_label for a bare id; the id itself when the store does not know it."""
    return display_label(AgentCard(person_id=pid, summary="", wants=[], offers=[]))


def name_ids(text: str, names: dict[str, str]) -> str:
    """Replace raw person ids with names (#267 F4: "Ld5c2191a solo contrata..."). The pair's own ids use `names`
    (id -> name); any other known id gets its display label."""
    for pid, name in names.items():
        if pid and name:
            text = re.sub(rf"(?<![\w-]){re.escape(pid)}(?![\w-])", lambda _: name, text)
    return _PERSON_ID.sub(lambda m: _label_for_id(m[0]), text)


def conversation_language(conv: Conversation) -> str:
    """"es" or "en", from common words in the transcript; Spanish on a tie (the event is in Madrid)."""
    words = re.findall(r"[a-záéíóúñü]+", " ".join(t.text for t in conv.turns).lower())
    es = sum(w in _ES_WORDS for w in words) + sum(ch in "ñ¿¡áéíóú" for w in words for ch in w)
    en = sum(w in _EN_WORDS for w in words)
    return "en" if en > es else "es"


def neutral_no_reason(conv: Conversation) -> str:
    return NEUTRAL_NO_REASONS[conversation_language(conv)]


def default_question(conv: Conversation) -> str:
    return DEFAULT_QUESTIONS[conversation_language(conv)]


def card_public_text(card: AgentCard) -> str:
    """What the person's own card shows to everyone: a secret marker found here is not a secret any more (#267 F4)."""
    return " ".join([card.summary, *card.wants, *card.offers, card.style or ""])


def public_card(card: AgentCard, ask: list[str], name: str = "") -> str:
    """Public fields plus the ask items' text. Never private_goal or dealbreakers. `name` only for the writer."""
    first = f"name: {name}\n" if name else ""
    return defang(f"person: {card.person_id}\n{first}summary: {card.summary}\nwants:\n{_bullets(card.wants)}\n"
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


def writer_input(public_a: str, public_b: str, transcript: str, outcome: str = "") -> str:
    """Built from public strings only: no vault object can reach the writer. `outcome` is only "no" or empty: the
    scorer's verdict, never its reasons."""
    public_a, public_b, transcript = defang(public_a), defang(public_b), defang(transcript)
    out = f"<card_a>\n{public_a}\n</card_a>\n<card_b>\n{public_b}\n</card_b>\n<transcript>\n{transcript}\n</transcript>"
    return out + ("\n<outcome>no</outcome>" if outcome == "no" else "")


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


def write_prompt_version() -> str:
    """PART3_WRITE_PROMPT picks the writer prompt (v1 or v2, #203). Unknown values fall back to the default."""
    raw = (os.getenv("PART3_WRITE_PROMPT") or DEFAULT_WRITE_PROMPT).strip().lower()
    if raw not in WRITE_PROMPTS:
        log.warning("unknown PART3_WRITE_PROMPT, using %s", DEFAULT_WRITE_PROMPT)
        return DEFAULT_WRITE_PROMPT
    return raw


def write_pair(conv: Conversation, a: AgentCard, b: AgentCard, outcome: str = "") -> Words:
    """Sonnet. Public cards with first names, ask items their owner actually said, and the transcript. Never a vault
    object, secret, private note or an ask item that was not said (the other side never shared it).
    outcome="no" asks for the public reasons not to meet now, on Haiku: one or two short lines need no Sonnet."""
    ask_a, ask_b = said_in(_ask_texts(a), conv, a.person_id), said_in(_ask_texts(b), conv, b.person_id)
    name_a, name_b = pair_labels(a, b)
    user = writer_input(public_card(a, ask_a, name_a), public_card(b, ask_b, name_b),
                        transcript_text(conv), outcome)
    model = claude_client.HAIKU if outcome == "no" else claude_client.SONNET
    return claude_client.ask(model, _prompt(WRITE_PROMPTS[write_prompt_version()]), user, Words)


def quotes_in_transcript(quotes: list[str], conv: Conversation) -> list[str]:
    """Quotes found verbatim (normalized, on word boundaries) in a turn's text."""
    turns = [f" {normalize(t.text)} " for t in conv.turns]
    out = []
    for q in quotes:
        n = normalize(q)
        if n and any(f" {n} " in t for t in turns):
            out.append(q)
    return out
