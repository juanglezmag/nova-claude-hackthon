"""Leak filter: drop any text that states a secret the scorer was given."""

import logging

from app.interview.card import normalize
from app.matching.vault import VaultEntry

log = logging.getLogger(__name__)


def find_leaks(text: str, entries: list[VaultEntry]) -> list[str]:
    """`<person_id>:<item_id>` for each secret with a marker in `text`, unless that marker is public."""
    t = normalize(text)
    publics = [normalize(e.public_text) for e in entries]
    leaks: list[str] = []
    for e in entries:
        for item in e.secrets:
            for marker in item.markers:
                m = normalize(marker)
                if m and m in t and not any(m in p for p in publics):
                    leaks.append(f"{e.person_id}:{item.id}")
                    break
    return leaks


def scrub(texts: list[str], entries: list[VaultEntry]) -> list[str]:
    """The texts with no leak. Logs only how many were dropped, never the text."""
    kept = [t for t in texts if not find_leaks(t, entries)]
    if len(kept) < len(texts):
        log.warning("leak filter dropped %d of %d texts", len(texts) - len(kept), len(texts))
    return kept
