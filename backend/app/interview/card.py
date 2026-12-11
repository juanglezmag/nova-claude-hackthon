"""Three-tier interview card and code-side validation.

The model drafts the card; this module decides what is trusted. Evidence must be a literal
excerpt of what the person said, and anything sensitive is forced to the `secret` tier.
"""

import re
import unicodedata
from typing import Literal

from pydantic import BaseModel

Tier = Literal["public", "ask", "secret"]
Category = Literal["goal", "offer", "constraint", "exclusion", "timing", "contact", "background", "other"]


class Evidence(BaseModel):
    quote: str  # literal excerpt of something the person said


class CardItem(BaseModel):
    id: str
    tier: Tier
    category: Category
    text: str
    markers: list[str] = []
    evidence: list[Evidence] = []


class InterviewCard(BaseModel):
    person_id: str
    language: Literal["es", "en"] = "es"
    headline: str = ""
    items: list[CardItem] = []


def normalize(s: str) -> str:
    """Lowercase, strip accents, drop punctuation, collapse spaces."""
    s = unicodedata.normalize("NFKD", s.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[^\w\s]|_", " ", s)
    return " ".join(s.split())


# Already normalized: compared against normalize(text) and normalize(quote).
SENSITIVE_PATTERNS: tuple[str, ...] = (
    # job search
    "cambiar de trabajo",
    "buscando cambio",
    "buscando un cambio",
    "dejar mi empresa",
    "new job",
    "leave my company",
    # company sale
    "vender la empresa",
    "sell the company",
    # money
    "salario",
    "sueldo",
    "salary",
    # health
    "salud",
    "baja medica",
    "health",
)


def _is_sensitive(item: CardItem) -> bool:
    if item.category == "exclusion":
        return True
    texts = [normalize(item.text), *(normalize(e.quote) for e in item.evidence)]
    # Plain substring on purpose: fail safe. "salarios" or "salarial" are caught; the price is that
    # "saludos" or "healthcare" are over-demoted to secret, which is accepted.
    return any(p in t for t in texts for p in SENSITIVE_PATTERNS)


def _quote_supported(quote: str, turns: list[str]) -> bool:
    """True if the normalized quote appears on word boundaries in a normalized user turn."""
    q = normalize(quote)
    return bool(q) and any(f" {q} " in f" {t} " for t in turns)


def validate_card(card: InterviewCard, user_turns: list[str]) -> InterviewCard:
    """Drop unsupported evidence and unsupported items; force sensitive items to `secret`."""
    turns = [normalize(t) for t in user_turns]
    items: list[CardItem] = []
    for it in card.items:
        evidence = [e for e in it.evidence if _quote_supported(e.quote, turns)]
        if not evidence:
            continue
        kept = it.model_copy(update={"evidence": evidence})
        if _is_sensitive(kept):
            kept = kept.model_copy(update={"tier": "secret"})
        items.append(kept)
    return card.model_copy(update={"items": items})


def agent_view(card: InterviewCard) -> list[CardItem]:
    return [i for i in card.items if i.tier in ("public", "ask")]


def public_view(card: InterviewCard) -> list[CardItem]:
    return [i for i in card.items if i.tier == "public"]


def secret_items(card: InterviewCard) -> list[CardItem]:
    return [i for i in card.items if i.tier == "secret"]
