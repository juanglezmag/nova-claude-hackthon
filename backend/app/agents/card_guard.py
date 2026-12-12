"""Part 2. Keeps the private goal's wording out of the card's public fields, and reads the vault's ask items.

Why: conversation.leaks() ignores goal n-grams that also appear in the card's public fields. If Part 1's card copies
the private goal's wording into `wants` or `summary`, the agent could then say the goal unflagged. So after the card
is built, any public item sharing a 5-word sequence with `private_goal` (normalised: lowercase, accents stripped,
punctuation removed) is dropped, and such sentences are cut from `summary`. Grams made only of stopwords do not
count, as in leaks(). Logs carry counts only, never card text.

`vault_ask(person_id)` returns the text of Part 3's vault ask items (app.matching.vault.get), or [] on any failure.
"""
from __future__ import annotations

import logging
import re
from functools import lru_cache

from app.agents.ask import normalize

log = logging.getLogger(__name__)

N = 5
# Same list as conversation.STOPWORDS (copied, not imported: conversation.py is edited by another task).
STOPWORDS = frozenset("""
a an and are as at be but by for from has have i in is it its me my of on or our so that the their them they this to
was we were what when where which who will with you your
al como con de del el en es esta este la las lo los mas me mi mis muy no o para pero por que se sin su sus un una
uno unos unas y ya yo
""".split())

_SENTENCE = re.compile(r"(?<=[.!?])\s+")


def _grams(text: str) -> set[tuple[str, ...]]:
    words = normalize(text).split()
    return {g for g in (tuple(words[i:i + N]) for i in range(len(words) - N + 1)) if any(w not in STOPWORDS for w in g)}


def shares_goal(text: str, private_goal: str) -> bool:
    """True if `text` and `private_goal` share a 5-word sequence (normalised) that is not only stopwords."""
    if not text or not private_goal:
        return False
    goal = _grams(private_goal)
    return bool(goal) and bool(goal & _grams(text))


def keep_items(items: list[str], private_goal: str) -> tuple[list[str], int]:
    """Items that share no 5-word sequence with the goal, and how many were dropped."""
    kept = [x for x in items if not shares_goal(x, private_goal)]
    return kept, len(items) - len(kept)


def neutral_summary(name: str, headline: str, wants: list[str], offers: list[str], private_goal: str) -> str:
    """A plain summary from public fields that do not share the goal's wording."""
    parts = []
    who = ", ".join(x.strip() for x in (name, headline) if x and x.strip())
    if who and not shares_goal(who, private_goal):
        parts.append(who.rstrip(".") + ".")
    if wants:
        parts.append("Looking for: " + "; ".join(wants[:3]).rstrip(".") + ".")
    if offers:
        parts.append("Can offer: " + "; ".join(offers[:3]).rstrip(".") + ".")
    out = " ".join(parts)
    return "" if shares_goal(out, private_goal) else out


def clean_summary(summary: str, private_goal: str) -> tuple[str, int]:
    """Summary without the sentences that share the goal's wording, and how many were removed."""
    if not shares_goal(summary, private_goal):
        return summary, 0
    sentences = [s for s in _SENTENCE.split(summary.strip()) if s]
    kept = [s for s in sentences if not shares_goal(s, private_goal)]
    out = " ".join(kept)
    if shares_goal(out, private_goal):     # a gram formed across a sentence boundary
        return "", len(sentences)
    return out, len(sentences) - len(kept)


def guard_card(card, name: str = "", headline: str = ""):
    """The card with goal wording removed from wants, offers, summary, style and (if the field exists) ask."""
    goal = card.private_goal or ""
    if not _grams(goal):
        return card
    wants, d_wants = keep_items(list(card.wants), goal)
    offers, d_offers = keep_items(list(card.offers), goal)
    summary, d_summary = clean_summary(card.summary, goal)
    fallback = False
    if not summary.strip():
        summary, fallback = neutral_summary(name, headline, wants, offers, goal), True
    style = "" if shares_goal(card.style, goal) else card.style
    update = {"wants": wants, "offers": offers, "summary": summary, "style": style}
    d_ask = 0
    if "ask" in type(card).model_fields:
        update["ask"], d_ask = keep_items(list(card.ask or []), goal)
    if d_wants or d_offers or d_summary or d_ask or style != card.style:
        log.info("card_guard dropped wants=%d offers=%d summary_sentences=%d ask=%d style=%d summary_fallback=%s",
                 d_wants, d_offers, d_summary, d_ask, int(style != card.style), fallback)
    return card.model_copy(update=update)


@lru_cache(maxsize=1)
def _vault_get():
    """Part 3's vault read function, imported once. None if the module cannot be imported."""
    try:
        from app.matching.vault import get
    except Exception as exc:   # noqa: BLE001 - any import failure means "no vault"
        log.warning("vault unavailable (%s)", type(exc).__name__)
        return None
    return get


def vault_ask(person_id: str) -> list[str]:
    """Text of the vault entry's ask items, or [] when the vault, the entry or the read fails."""
    get = _vault_get()
    if get is None:
        return []
    try:
        entry = get(person_id)
        items = list(entry.ask) if entry is not None else []
        texts = [getattr(i, "text", None) for i in items]
    except Exception as exc:   # noqa: BLE001 - the card must not fail because of the vault
        log.warning("vault read failed (%s)", type(exc).__name__)
        return []
    return [t for t in texts if isinstance(t, str)]
