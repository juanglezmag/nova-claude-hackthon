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


def _pos_float(name: str, default: float) -> float:
    """Positive finite float from env; anything else (empty, text, nan, inf, zero, negative) means the default."""
    try:
        v = float(os.getenv(name, "") or default)
    except ValueError:
        return default
    return v if 0 < v < float("inf") else default


def part_timeout_s() -> float:
    """PART_TIMEOUT_S: longest one call to converse, judge or decide may take for one candidate."""
    return _pos_float("PART_TIMEOUT_S", 60.0)


def unowned_answer() -> str:
    """UNOWNED_ANSWER: how an attendee nobody signs in for (seeded, simulated) answers an intro request.
    accept (default): their agent says yes at once. none: the request stays pending."""
    v = os.getenv("UNOWNED_ANSWER", "accept").strip().lower()
    return v if v in ("accept", "none") else "accept"


def nova_share() -> float:
    """NOVA_TIMEOUT_SHARE: share of the run budget the Nova search may use, so event candidates always get time."""
    return min(1.0, _pos_float("NOVA_TIMEOUT_SHARE", 0.25))


def run_timeout_s() -> float:
    """RUN_TIMEOUT_S: longest the whole run waits for its candidates."""
    return _pos_float("RUN_TIMEOUT_S", 150.0)


def heartbeat_s() -> float:
    """SSE_HEARTBEAT_SECONDS: pause between ': ping' comment lines on an idle stream."""
    return _pos_float("SSE_HEARTBEAT_SECONDS", 15.0)


def max_runs() -> int:
    """MAX_RUNS: runs in flight at the same time, all profiles together. More get 429 busy."""
    try:
        v = int(os.getenv("MAX_RUNS", "") or 4)
    except ValueError:
        return 4
    return v if v > 0 else 4


def run_events_ttl_h() -> float:
    """RUN_EVENTS_TTL_H: hours the saved event log (conversation text) is kept."""
    return _pos_float("RUN_EVENTS_TTL_H", 24.0)


def max_turns() -> int:
    """MAX_TURNS: turn limit passed to converse; part of the pair cache key."""
    try:
        v = int(os.getenv("MAX_TURNS", "") or 8)
    except ValueError:
        return 8
    return v if v > 0 else 8


def pair_cache_on() -> bool:
    """PAIR_CACHE=0 (or false, off, no) turns the pair cache off. Anything else leaves it on."""
    return os.getenv("PAIR_CACHE", "").strip().lower() not in ("0", "false", "off", "no")


def replay_turn_delay_s() -> float:
    """REPLAY_TURN_DELAY_MS: pause between turns when a cached conversation is replayed. Default 0 (no pause)."""
    try:
        ms = float(os.getenv("REPLAY_TURN_DELAY_MS", "") or 0)
    except ValueError:
        return 0.0
    return ms / 1000 if 0 < ms < 60_000 else 0.0


def pair_cache_ttl_h() -> float:
    """PAIR_CACHE_TTL_H: hours a saved pair (conversation text) is kept; older ones are deleted at boot."""
    return _pos_float("PAIR_CACHE_TTL_H", 72.0)


def stand_open_hour() -> int:
    """Local hours for staffed stands. Both defaults are in Madrid time."""
    raw = os.getenv("STAND_OPEN_HOUR", "9")
    return int(raw) if raw.isdecimal() and len(raw) <= 2 and int(raw) <= 22 else 9


def stand_close_hour() -> int:
    raw = os.getenv("STAND_CLOSE_HOUR", "19")
    close = int(raw) if raw.isdecimal() and len(raw) <= 2 and int(raw) <= 23 else 19
    return max(stand_open_hour() + 1, close)
