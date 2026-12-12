"""Leak filter: drop any text that states a secret the scorer was given."""

import logging

from app.interview.card import normalize
from app.matching.vault import VaultEntry

log = logging.getLogger(__name__)


def find_leaks(text: str, entries: list[VaultEntry], own_public: dict[str, str] | None = None) -> list[str]:
    """`<person_id>:<item_id>` for each secret with a marker in `text`, unless that marker is public: in either
    entry's public_text, or in the owner's own public card text (`own_public`: person_id -> text, #267 F4). What a
    person made public themselves is not a secret, so it must not drop a reason ("headhunter" in their own summary)."""
    t = normalize(text)
    publics = [normalize(e.public_text) for e in entries]
    own = {pid: normalize(txt) for pid, txt in (own_public or {}).items()}
    leaks: list[str] = []
    for e in entries:
        for item in e.secrets:
            for marker in item.markers:
                m = normalize(marker)
                if m and m in t and not any(m in p for p in publics) and m not in own.get(e.person_id, ""):
                    leaks.append(f"{e.person_id}:{item.id}")
                    break
    return leaks


def scrub(texts: list[str], entries: list[VaultEntry], own_public: dict[str, str] | None = None) -> list[str]:
    """The texts with no leak. Logs only how many were dropped, never the text."""
    kept = [t for t in texts if not find_leaks(t, entries, own_public)]
    if len(kept) < len(texts):
        log.warning("leak filter dropped %d of %d texts", len(texts) - len(kept), len(texts))
    return kept
