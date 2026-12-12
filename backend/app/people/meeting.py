"""Part 1. C9 (#170): a default meeting point after a double yes, for Part 4's meetings (#179) to propose.

    suggest_meeting(intro_id, now, taken, spots=DEFAULT_SPOTS, slot_min=15) -> {"at": iso, "place": str}
    taken_from_intros(intros) -> {intro_id: {"at", "place"}}     the meetings already set, to pass as `taken`
    spots_for(event) -> list[str]

Pure and deterministic: no store, no clock, no network. The caller passes `now` and what is already taken.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from app.contracts import Event

EVENT_TZ = ZoneInfo("Europe/Madrid")
PLACE_MAX = 120                      # same cap as Part 4's MEETING_PLACE_MAX
MARGIN = timedelta(minutes=5)        # time to finish what you are doing and walk there
MAX_SLOTS = 24 * 4                   # look a day ahead at most

# Generic spots of the demo venue: nothing here claims a fact about the building that we do not know.
DEFAULT_SPOTS: list[str] = [
    "Mesa 1, zona central",
    "Mesa 2, zona central",
    "Mesa 3, junto al escenario",
    "Mesa 4, junto al escenario",
    "Barra del café",
    "Zona de sofás, junto a la entrada",
    "Terraza",
]


def spots_for(event: Event | None = None) -> list[str]:
    """The meeting spots of `event`. Today every event uses DEFAULT_SPOTS; when event creation exists (Part 4,
    events admin) this reads the spots the organiser set for that event and falls back to DEFAULT_SPOTS."""
    return list(DEFAULT_SPOTS)


def _get(obj, key: str):
    return obj.get(key) if isinstance(obj, Mapping) else getattr(obj, key, None)


def _as_dt(at) -> datetime | None:
    if isinstance(at, str):
        try:
            at = datetime.fromisoformat(at)
        except ValueError:
            return None
    if not isinstance(at, datetime) or at.tzinfo is None:
        return None
    return at


def _slot_key(place, at) -> tuple[str, datetime] | None:
    dt = _as_dt(at)
    return (" ".join(str(place or "").split()), dt) if dt and place else None


def _normalise(taken) -> tuple[dict[str, dict], set[tuple[str, datetime]]]:
    """`taken` as (by intro id, set of (place, at)). Accepts {intro_id: meeting}, or an iterable of meetings
    ({"at", "place"} dicts, objects with .at and .place) or (place, at) pairs."""
    by_id: dict[str, dict] = {}
    items = []
    if isinstance(taken, Mapping):
        for iid, m in taken.items():
            by_id[str(iid)] = m
            items.append(m)
    else:
        items = list(taken or ())
    used = set()
    for m in items:
        key = _slot_key(*m) if isinstance(m, tuple) else _slot_key(_get(m, "place"), _get(m, "at"))
        if key:
            used.add(key)
    return by_id, used


def _first_slot(now: datetime, slot_min: int) -> datetime:
    """now + MARGIN rounded up to the next slot_min boundary, in the event's time zone."""
    base = (now + MARGIN).astimezone(EVENT_TZ)
    floor = base.replace(minute=base.minute - base.minute % slot_min, second=0, microsecond=0)
    return floor if floor == base else floor + timedelta(minutes=slot_min)


def suggest_meeting(intro_id: str, now: datetime, taken=(), spots: Iterable[str] = DEFAULT_SPOTS,
                    slot_min: int = 15) -> dict[str, str]:
    """Where and when the two people of `intro_id` meet: the first free spot in the first slot from now on.

    - at: ISO 8601 in the event's time zone, on a slot_min boundary, at least MARGIN after `now`.
    - place: one of `spots`, at most PLACE_MAX characters.
    - Never a (place, at) already in `taken`. If `taken` maps `intro_id` to a meeting, that one comes back
      unchanged (idempotent); otherwise the same inputs always give the same answer.
    ValueError if `now` has no time zone, there are no spots or no free slot within a day.
    """
    if now.tzinfo is None:
        raise ValueError("now needs a time zone")
    if not 0 < slot_min <= 60:
        raise ValueError("slot_min must be 1 to 60 minutes")
    places = [p for p in (" ".join(str(s).split())[:PLACE_MAX] for s in spots) if p]
    if not places:
        raise ValueError("no meeting spots")
    by_id, used = _normalise(taken)
    mine = by_id.get(intro_id)
    if mine is not None and (key := _slot_key(_get(mine, "place"), _get(mine, "at"))):
        return {"at": key[1].astimezone(EVENT_TZ).isoformat(), "place": key[0]}
    at = _first_slot(now, slot_min)
    for _ in range(MAX_SLOTS):
        for place in places:
            if (place, at) not in used:
                return {"at": at.isoformat(), "place": place}
        at += timedelta(minutes=slot_min)
    raise ValueError("no free meeting slot in the next day")


def taken_from_intros(intros: Iterable) -> dict[str, dict]:
    """{intro_id: {"at", "place"}} for the intros that already have a meeting (Part 4's Intro.meeting, proposed
    or confirmed). Intros without one are skipped. Works with Intro objects or their dicts."""
    out: dict[str, dict] = {}
    for i in intros or ():
        m = _get(i, "meeting")
        if m is not None and _get(i, "id"):
            out[str(_get(i, "id"))] = {"at": _get(m, "at"), "place": _get(m, "place")}
    return out
