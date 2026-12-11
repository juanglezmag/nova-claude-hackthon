"""The non-LLM rule the eval compares against, and the "no private fit" test the hard negatives use.

Input rows are kit `respuestas.json` rows (dicts). Words are normalized (lowercase, no accents, no punctuation)
and short or very common words are ignored, so "de", "para" or "con" never count as a shared topic.
"""
from __future__ import annotations

from app.interview.card import normalize

MIN_WORD = 4
STOPWORDS = frozenset(
    "para como pero porque sobre entre desde hasta cuando donde quien mucho mucha muchos muchas todo toda todos todas "
    "esta este estos estas esto algo alguien algun alguna algunos algunas otro otra otros otras tambien solo sin "
    "mas muy ser hacer tener poder tiene quiero busco necesito gente personas persona que con por una uno unos unas "
    "los las del the and for with from that this".split()
)


def words(text: str) -> set[str]:
    return {w for w in normalize(text or "").split() if len(w) >= MIN_WORD and w not in STOPWORDS}


def _wants(row: dict) -> set[str]:
    return words(row.get("p11_conexiones_que_buscas", ""))


def _gives(row: dict) -> set[str]:
    return words(row.get("p22_puede_ayudar", "")) | words(row.get("p22_tema_mentoria", ""))


def private_fit(a: dict, b: dict) -> bool:
    """One side's p11 (who they look for) shares a word with the other side's p22 (what they can help with)."""
    return bool(_wants(a) & _gives(b)) or bool(_wants(b) & _gives(a))


def attribute_match(a: dict, b: dict) -> bool:
    """The attribute baseline: same `area`, or a private fit."""
    return bool(a.get("area")) and a.get("area") == b.get("area") or private_fit(a, b)
