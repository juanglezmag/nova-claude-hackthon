"""Meetings v2 round 2, Emilio's point 5: the clock. tick(now) with fixed times; no network, no Resend, no sleeping."""
import threading
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from test_mv2r_support import MAILS, fair, meet, sent  # noqa: F401

from app.main import app
from app.platform import meeting_clock
from app.platform.store import store

pytestmark = pytest.mark.usefixtures("fair")


def at_of(i):
    return store.intros[i.id].meeting.at


def kinds() -> list[str]:
    return [m[2] for m in sent("send_reminder")]


def test_24h_reminder_only_inside_its_window_and_once():
    i = meet("Rc1", "RkH", hours=40)
    at = at_of(i)
    meeting_clock.tick(at - timedelta(hours=25))
    assert MAILS == []
    meeting_clock.tick(at - timedelta(hours=24))
    meeting_clock.tick(at - timedelta(hours=23))
    meeting_clock.tick(at - timedelta(hours=1, minutes=1))
    assert kinds() == ["24h"] and store.intros[i.id].meeting.reminders_sent == ["24h"]


def test_1h_reminder_inside_its_window_once_and_never_after_the_start():
    i = meet("Rc1", "RkH", hours=40)
    at = at_of(i)
    meeting_clock.tick(at - timedelta(hours=1))
    meeting_clock.tick(at - timedelta(minutes=30))
    meeting_clock.tick(at)
    assert kinds() == ["1h"] and store.intros[i.id].meeting.reminders_sent == ["1h"]


def test_a_meeting_confirmed_inside_the_window_gets_only_the_later_reminder():
    i = meet("Rc1", "RkH", hours=40)
    store.intros[i.id] = i.model_copy(update={"meeting": i.meeting.model_copy(update={"updated_at": at_of(i) - timedelta(hours=20)})})
    meeting_clock.tick(at_of(i) - timedelta(hours=19))
    assert MAILS == []                                                  # confirmed after the 24h mark: no 24h mail
    meeting_clock.tick(at_of(i) - timedelta(minutes=30))
    assert kinds() == ["1h"]


def test_contacts_only_between_15_minutes_and_3_hours_after_the_start_once():
    i = meet("Rc1", "RkH", hours=40)
    at = at_of(i)
    meeting_clock.tick(at + timedelta(minutes=14))
    assert sent("send_contacts") == []
    meeting_clock.tick(at + timedelta(minutes=15))
    meeting_clock.tick(at + timedelta(hours=1))
    meeting_clock.tick(at + timedelta(hours=2, minutes=59))
    assert len(sent("send_contacts")) == 1 and store.intros[i.id].meeting.contacts_sent is True


def test_no_contacts_three_hours_after_the_start():
    i = meet("Rc1", "RkH", hours=40)
    meeting_clock.tick(at_of(i) + timedelta(hours=3))
    meeting_clock.tick(at_of(i) + timedelta(days=5))
    assert sent("send_contacts") == [] and store.intros[i.id].meeting.contacts_sent is False


@pytest.mark.parametrize("status", ["cancelled", "proposed"])
def test_never_for_a_cancelled_or_unconfirmed_meeting(status):
    i = meet("Rc1", "RkH", hours=40, status=status)
    at = at_of(i)
    for t in (at - timedelta(hours=24), at - timedelta(minutes=30), at + timedelta(minutes=20)):
        meeting_clock.tick(t)
    assert MAILS == []


def test_the_first_tick_over_old_meetings_sends_nothing():
    for n, h in enumerate((-72, -24, -5, -3.5)):                        # meetings that ended hours or days ago
        meet("Rc1", "RkH" if n % 2 else "RpH", hours=h)
        i = meet(f"Rc{n + 2}", "RkH", hours=h)
        assert i.meeting.status == "confirmed"
    meeting_clock.tick()
    assert MAILS == []
    assert all(not i.meeting.contacts_sent and not i.meeting.reminders_sent for i in store.intros.values())


def test_the_flag_is_saved_before_the_email_goes_out(monkeypatch):
    i = meet("Rc1", "RkH", hours=40)
    seen = []
    from app import people
    monkeypatch.setattr(people, "send_reminder", lambda intro, kind: seen.append(store.intros[i.id].meeting.reminders_sent))
    meeting_clock.tick(at_of(i) - timedelta(minutes=30))
    assert seen == [["1h"]]


def test_a_failing_email_never_stops_the_tick_or_repeats(monkeypatch):
    i = meet("Rc1", "RkH", hours=40)
    from app import people

    def boom(*a):
        raise RuntimeError("resend is down")

    with monkeypatch.context() as m:
        m.setattr(people, "send_reminder", boom)
        meeting_clock.tick(at_of(i) - timedelta(minutes=30))
    assert store.intros[i.id].meeting.reminders_sent == ["1h"]


def test_meeting_clock_off_does_not_start_the_loop(monkeypatch):
    started = []
    monkeypatch.setenv("MEETING_CLOCK", "0")
    monkeypatch.setattr(meeting_clock, "run", lambda stop, every=60: started.append(1))
    assert meeting_clock.start() is None
    with TestClient(app):
        pass
    assert started == []


def test_the_lifespan_starts_the_loop_and_stops_it_on_shutdown(monkeypatch):
    seen = {}
    ran = threading.Event()

    def fake_run(stop, every=60):
        seen["stop"] = stop
        ran.set()
        stop.wait(5)

    monkeypatch.setenv("MEETING_CLOCK", "1")
    monkeypatch.setattr(meeting_clock, "run", fake_run)
    with TestClient(app):
        assert ran.wait(5)
        assert not seen["stop"].is_set()
    assert seen["stop"].is_set()
