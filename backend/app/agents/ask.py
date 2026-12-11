"""Part 2. The `ask` tier: things a person's own agent may say when asked, from `Person.extra["ask"]`.

These go on `AgentCard.ask` (contract PR #78) and into the own agent's prompt only, never into the public card.
Any item that repeats the card's `private_goal` is dropped here, so the private goal cannot travel through this tier.
"""
from __future__ import annotations

import re
import unicodedata

from app.contracts import Person

MAX_ITEMS = 6
MAX_CHARS = 200


def normalize(text: str) -> str:
    """Lowercase, accents stripped, punctuation removed, whitespace collapsed. Used for dedupe and the private_goal check."""
    text = unicodedata.normalize("NFKD", text.casefold())
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = re.sub(r"[^\w\s]|_", " ", text)
    return " ".join(text.split())


def _text(item: object) -> str | None:
    """A plain string, a dict with a "text" key, or an object with a `text` attribute (CardItem-like). Else None."""
    if isinstance(item, str):
        return item
    if isinstance(item, dict):
        value = item.get("text")
    else:
        value = getattr(item, "text", None)
    return value if isinstance(value, str) else None


def clean_items(items: object, private_goal: str = "") -> list[str]:
    """Strings only, stripped, empty dropped, each cut to 200 chars, deduplicated case- and accent-insensitively,
    items equal to or containing private_goal dropped, at most 6."""
    if isinstance(items, (str, dict)) or not isinstance(items, (list, tuple)):
        items = [items]
    goal = normalize(private_goal or "")
    out: list[str] = []
    seen: set[str] = set()
    for item in items:
        text = _text(item)
        if text is None:
            continue
        text = " ".join(text.split())[:MAX_CHARS].strip()
        key = normalize(text)
        if not key or key in seen or (goal and goal in key):
            continue
        seen.add(key)
        out.append(text)
        if len(out) == MAX_ITEMS:
            break
    return out


def ask_items(person: Person, private_goal: str = "") -> list[str]:
    """Clean `person.extra.get("ask")`: a list of strings (or text items), or a single string. Anything else gives []."""
    raw = (person.extra or {}).get("ask")
    if raw is None:
        return []
    return clean_items(raw, private_goal)
