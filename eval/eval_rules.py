"""The non-LLM rule the eval compares against, and the "no private fit" test the hard negatives use.

A profile is a dict {"row": kit respuestas row, "entry": vault entry or None, "employers": [current employer names]}.
Words are normalized (lowercase, no accents, no punctuation); short or very common words are ignored, so "de",
"para" or "con" never count as a shared topic.
"""
from __future__ import annotations

from app.interview.card import normalize
from app.matching import vault

MIN_WORD = 4
STEM = 6  # private_fit only: compare the first 6 letters, so "mentora" and "mentoria" match (over-matching is the safe side)
TARGET_PREFIX = "would like contacts at:"  # the vault's target_companies ask item, built in vault._build_entry
STOPWORDS = frozenset(
    "para como pero porque sobre entre desde hasta cuando donde quien mucho mucha muchos muchas todo toda todos todas "
    "esta este estos estas esto algo alguien algun alguna algunos algunas otro otra otros otras tambien solo sin "
    "mas muy ser hacer tener poder tiene quiero busco necesito gente personas persona que con por una uno unos unas "
    "los las del the and for with from that this".split()
)


def seed_vault(ids: list[str]) -> None:
    """Seed the vault from the kit for `ids`. vault.get() first so the lazy default seeding has run and cannot overwrite."""
    vault.get(ids[0] if ids else "")
    vault.seed_from_kit(sorted(set(ids)))


def words(text: str, stem: bool = False) -> set[str]:
    """Normalized whole words (stem=True: first STEM letters only, used for hard-negative selection)."""
    return {w[:STEM] if stem else w for w in normalize(text or "").split() if len(w) >= MIN_WORD and w not in STOPWORDS}


def _wants(row: dict, stem: bool = False) -> set[str]:
    return words(row.get("p11_conexiones_que_buscas", ""), stem)


def _gives(row: dict, stem: bool = False) -> set[str]:
    return words(row.get("p22_puede_ayudar", ""), stem) | words(row.get("p22_tema_mentoria", ""), stem)


def _has(entry, item_id: str) -> bool:
    return bool(entry) and any(i.id == item_id for i in [*entry.secrets, *entry.ask])


def _targets(entry) -> set[str]:
    out: set[str] = set()
    for i in (entry.ask if entry else []):
        if i.id == "target_companies":
            out |= {normalize(n) for n in i.text.removeprefix(TARGET_PREFIX).split(",") if normalize(n)}
    return out


def _directed_fit(a: dict, b: dict) -> bool:
    if _wants(a["row"], True) & _gives(b["row"], True):  # what A looks for, B can help with
        return True
    if _has(a["entry"], "job_change") and _has(b["entry"], "hiring"):  # quietly open to a move, the other is hiring
        return True
    employers = {normalize(n) for n in b["employers"]}
    return bool(_targets(a["entry"]) & employers)  # A wants contacts at B's current employer


def private_fit(a: dict, b: dict) -> bool:
    """A private reason for the pair to match: a p11/p22 word overlap, a job change facing a hiring side, or a target company
    that is the other's current employer. Both sides hiring is not a fit."""
    return _directed_fit(a, b) or _directed_fit(b, a)


def attribute_match(a: dict, b: dict) -> bool:
    """The attribute baseline, exactly as briefed: same `area`, or one side's p11 shares a normalized whole word with the
    other's p22. No stemming and no vault signals (those are only for picking hard negatives, see private_fit)."""
    if a["row"].get("area") and a["row"].get("area") == b["row"].get("area"):
        return True
    return bool(_wants(a["row"]) & _gives(b["row"])) or bool(_wants(b["row"]) & _gives(a["row"]))
