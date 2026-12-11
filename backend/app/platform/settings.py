"""Part 4. Runtime knobs, read from env at call time so tests and Railway can flip them without new code."""
from __future__ import annotations

import os

PART_GROUPS = ("people", "nova", "cards", "converse", "shortlist", "judge", "interview")


def mock_parts() -> set[str]:
    """MOCK_PARTS=all or a comma list of PART_GROUPS. MOCK_LLM=1 is an alias for all (the name used in docs/build-plan.md)."""
    if os.getenv("MOCK_LLM", "").strip().lower() in ("1", "true", "yes"):
        return set(PART_GROUPS)
    raw = mock_parts_requested()
    return set(PART_GROUPS) if "all" in raw else raw & set(PART_GROUPS)


def mock_parts_requested() -> set[str]:
    """Names in MOCK_PARTS as written, valid or not."""
    return {x.strip() for x in os.getenv("MOCK_PARTS", "").split(",") if x.strip()}


def fake_turn_delay_s() -> float:
    """FAKE_TURN_DELAY_MS: pause of the fake converse between turns. Bad or negative values mean no delay."""
    try:
        ms = float(os.getenv("FAKE_TURN_DELAY_MS", "") or 0)
    except ValueError:
        return 0.0
    return ms / 1000 if 0 < ms < 60_000 else 0.0
