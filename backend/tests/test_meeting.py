"""Part 1. C9 (#170): suggest_meeting is pure: no store, no clock, no network."""
from datetime import datetime, timedelta, timezone

import pytest

from app.people.meeting import DEFAULT_SPOTS, PLACE_MAX, spots_for, suggest_meeting, taken_from_intros

NOW = datetime(2026, 12, 12, 17, 21, 30, tzinfo=timezone.utc)      # 18:21:30 in Madrid


def dt(s: str) -> datetime:
    return datetime.fromisoformat(s)


def test_first_slot_is_rounded_up_with_margin_in_event_time():
    m = suggest_meeting("i1", NOW, {})
    assert m == {"at": "2026-12-12T18:30:00+01:00", "place": DEFAULT_SPOTS[0]}
    # exactly on a boundary after the margin: that slot, not the next one
    assert suggest_meeting("i1", dt("2026-12-12T18:25:00+01:00"), {})["at"] == "2026-12-12T18:30:00+01:00"
    # one second later: the next slot
    assert suggest_meeting("i1", dt("2026-12-12T18:25:01+01:00"), {})["at"] == "2026-12-12T18:45:00+01:00"
    for minute in range(60):
        now = dt("2026-12-12T18:00:00+01:00") + timedelta(minutes=minute, seconds=7)
        at = dt(suggest_meeting("x", now, {})["at"])
        assert at.minute % 15 == 0 and at.second == 0 and timedelta(minutes=5) <= at - now < timedelta(minutes=20)


def test_never_repeats_a_taken_place_and_time():
    taken: dict = {}
    for n in range(len(DEFAULT_SPOTS) * 2 + 1):
        m = suggest_meeting(f"i{n}", NOW, taken)
        assert (m["place"], dt(m["at"])) not in {(t["place"], dt(t["at"])) for t in taken.values()}
        taken[f"i{n}"] = m
    ats = sorted({t["at"] for t in taken.values()})
    assert ats == ["2026-12-12T18:30:00+01:00", "2026-12-12T18:45:00+01:00", "2026-12-12T19:00:00+01:00"]


def test_taken_in_utc_or_as_pairs_still_counts():
    utc = {"place": DEFAULT_SPOTS[0], "at": datetime(2026, 12, 12, 17, 30, tzinfo=timezone.utc)}   # 18:30 Madrid
    assert suggest_meeting("new", NOW, {"other": utc})["place"] == DEFAULT_SPOTS[1]
    assert suggest_meeting("new", NOW, [(DEFAULT_SPOTS[0], "2026-12-12T18:30:00+01:00")])["place"] == DEFAULT_SPOTS[1]


def test_idempotent():
    taken = {"a": suggest_meeting("a", NOW, {})}
    first = suggest_meeting("b", NOW, taken)
    assert suggest_meeting("b", NOW, taken) == first
    taken["b"] = first
    # an intro that already has its meeting gets it back, even later
    assert suggest_meeting("b", NOW + timedelta(hours=2), taken) == first


def test_place_fits_part4_and_bad_inputs_raise():
    m = suggest_meeting("i", NOW, {}, spots=["  Mesa   larga " + "x" * 300])
    assert len(m["place"]) <= PLACE_MAX and m["place"].startswith("Mesa larga")
    with pytest.raises(ValueError):
        suggest_meeting("i", NOW.replace(tzinfo=None), {})
    with pytest.raises(ValueError):
        suggest_meeting("i", NOW, {}, spots=[])


def test_spots_for_event_and_taken_from_intros():
    assert spots_for(None) == DEFAULT_SPOTS and 6 <= len(DEFAULT_SPOTS) <= 8
    intros = [{"id": "i1", "meeting": {"at": "2026-12-12T18:30:00+01:00", "place": "Terraza"}},
              {"id": "i2", "meeting": None}]
    assert taken_from_intros(intros) == {"i1": {"at": "2026-12-12T18:30:00+01:00", "place": "Terraza"}}
