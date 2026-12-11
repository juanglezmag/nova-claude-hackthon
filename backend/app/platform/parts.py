"""Part 4. Feature flag for the other parts. apply_mocks() replaces, in memory, the public functions of every group listed in
MOCK_PARTS with the offline fakes. The pipeline and the API keep calling people.*, agents.*, matching.* and interview.*
as always, so nothing else changes. Their files are never edited. /health reports what is mocked.

  MOCK_PARTS=all                              everything offline (tests, CI, front development; MOCK_LLM=1 is an alias)
  MOCK_PARTS=nova,converse,shortlist,judge    real seed and real cards, the rest offline (integration, step by step)
  MOCK_PARTS=                                 everything real
"""
from __future__ import annotations

import logging

from app import agents, interview, matching, people
from app.platform import fakes, settings

GROUPS = {
    "people": (people, ("parse_cv", "person_from_upload", "load_event_attendees")),
    "nova": (people, ("search_nova",)),
    "cards": (agents, ("build_card",)),
    "converse": (agents, ("converse",)),
    "shortlist": (matching, ("shortlist",)),
    "judge": (matching, ("judge",)),               # decide is plain code and is never mocked
    "interview": (interview, ("intro_from_media",)),
}
logger = logging.getLogger(__name__)
_real: dict[tuple[str, str], object] = {}
_active: set[str] = set()


def active() -> list[str]:
    """Groups mocked right now, sorted."""
    return sorted(_active)


def real(group: str, name: str):
    """The real function saved before mocking (None if apply_mocks has not run)."""
    return _real.get((group, name))


def apply_mocks(groups: set[str] | str | None = None) -> set[str]:
    """Idempotent. Call it before the seed. Groups not listed get their real function back."""
    if groups is None:
        groups = settings.mock_parts()
        unknown = settings.mock_parts_requested() - set(GROUPS) - {"all"}
        if unknown:
            logger.warning("MOCK_PARTS has unknown names, ignored: %s", ", ".join(sorted(unknown)))
    elif isinstance(groups, str):
        groups = set(settings.PART_GROUPS) if groups == "all" else {g.strip() for g in groups.split(",") if g.strip()}
    for group, (module, names) in GROUPS.items():
        for name in names:
            _real.setdefault((group, name), getattr(module, name))
            setattr(module, name, getattr(fakes, name) if group in groups else _real[(group, name)])
    _active.clear()
    _active.update(set(groups) & set(GROUPS))
    if _active:
        logger.warning("MOCKED PARTS (offline fakes in use): %s", ", ".join(active()))
    return set(_active)
