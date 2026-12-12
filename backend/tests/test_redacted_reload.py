"""Part 4. A redacted run event read back from the db keeps a real time, so a second delete can rewrite the run.
Production 12-dic: deleting a profile failed with 500 ('str' object has no attribute 'isoformat') in runs.scrub."""
from datetime import datetime

from app.platform import runs


def test_a_redacted_event_loaded_from_text_has_a_datetime():
    ev = runs._event(runs.REDACTED, {}, "2026-12-12T10:00:00+00:00")
    assert isinstance(ev.at, datetime) and ev.at.isoformat() == "2026-12-12T10:00:00+00:00"


def test_a_redacted_event_with_a_datetime_is_unchanged():
    t = datetime.fromisoformat("2026-12-12T10:00:00+00:00")
    assert runs.redacted(t).at is t
