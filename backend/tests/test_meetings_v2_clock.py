"""Part 4. Meetings v2: the clock. tick(now) with fixed times; no network, no Resend, no sleeping."""
from datetime import datetime, timedelta, timezone

import pytest

from app import people
from app.platform import meeting_clock
from app.platform.models import Intro, Meeting
from app.platform.store import store

AT = datetime(2026, 12, 13, 11, 0, tzinfo=timezone.utc)
SENT: list[tuple] = []


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    monkeypatch.setenv("MEETING_CLOCK", "0")
    SENT.clear()
    for name in ("send_reminder", "send_cancelled", "send_spot_offer", "send_contacts"):
        monkeypatch.setattr(people, name, lambda *a, _n=name: SENT.append((_n, *a[1:])) or {}, raising=False)
    before = set(store.intros)
    yield
    for k in set(store.intros) - before:
        store.intros.pop(k, None)


def intro(iid: str = "ck1", status: str = "confirmed", confirmed: datetime | None = None, at: datetime = AT, **m) -> Intro:
    i = Intro(id=iid, match_id="m", a_id="Ka", b_id="Kb", score=80, first_question="q", from_id="Ka", to_id="Kb",
              status="accepted", created_at=at - timedelta(days=3), recruiter_email="rita@karumi.example",
              meeting=Meeting(at=at, place="Mesa 1", proposed_by="Kb", status=status,
                              updated_at=confirmed or at - timedelta(days=2), **m))
    store.intros[iid] = i
    return i


def kinds() -> list[tuple]:
    return [s for s in SENT if s[0] == "send_reminder"]


def test_24h_reminder_in_its_window_once():
    intro()
    meeting_clock.tick(AT - timedelta(hours=25))
    assert SENT == []
    meeting_clock.tick(AT - timedelta(hours=24))
    assert kinds() == [("send_reminder", "24h")]
    meeting_clock.tick(AT - timedelta(hours=23))
    meeting_clock.tick(AT - timedelta(hours=1, minutes=1))
    assert kinds() == [("send_reminder", "24h")]
    assert store.intros["ck1"].meeting.reminders_sent == ["24h"]


def test_1h_reminder_in_its_window_once_and_not_after_the_start():
    intro()
    meeting_clock.tick(AT - timedelta(hours=1))
    meeting_clock.tick(AT - timedelta(minutes=30))
    assert kinds() == [("send_reminder", "1h")]
    meeting_clock.tick(AT)                                              # at the start nothing more
    assert kinds() == [("send_reminder", "1h")]
    assert store.intros["ck1"].meeting.reminders_sent == ["1h"]


def test_both_reminders_when_ticks_cover_both_windows():
    intro()
    for t in (timedelta(hours=24), timedelta(hours=12), timedelta(hours=1), timedelta(minutes=5)):
        meeting_clock.tick(AT - t)
    assert kinds() == [("send_reminder", "24h"), ("send_reminder", "1h")]


def test_no_reminder_for_a_meeting_confirmed_inside_the_window():
    intro(confirmed=AT - timedelta(hours=10))                           # confirmed after at-24h: no 24h reminder
    meeting_clock.tick(AT - timedelta(hours=9))
    assert kinds() == []
    meeting_clock.tick(AT - timedelta(minutes=50))                      # but confirmed before at-1h: the 1h one goes
    assert kinds() == [("send_reminder", "1h")]
    intro("ck2", confirmed=AT - timedelta(minutes=30))
    meeting_clock.tick(AT - timedelta(minutes=10))
    assert kinds() == [("send_reminder", "1h")]                         # ck2: confirmed after at-1h: nothing


def test_no_reminder_for_proposed_or_cancelled_meetings():
    intro("p", status="proposed")
    intro("c", status="cancelled", cancelled_by="Ka")
    for t in (timedelta(hours=24), timedelta(hours=1), timedelta(minutes=5)):
        meeting_clock.tick(AT - t)
    meeting_clock.tick(AT + timedelta(hours=1))
    assert SENT == []


def test_contacts_once_after_15_minutes_and_never_for_cancelled():
    intro()
    intro("c", status="cancelled", cancelled_by="Ka")
    meeting_clock.tick(AT + timedelta(minutes=14, seconds=59))
    assert [s for s in SENT if s[0] == "send_contacts"] == []
    meeting_clock.tick(AT + timedelta(minutes=15))
    meeting_clock.tick(AT + timedelta(hours=3))
    got = [s for s in SENT if s[0] == "send_contacts"]
    assert len(got) == 1
    assert store.intros["ck1"].meeting.contacts_sent is True and store.intros["c"].meeting.contacts_sent is False


def test_the_flag_is_saved_before_the_send_so_a_failing_email_is_never_repeated(monkeypatch):
    intro()
    calls = []

    def boom(*a):
        calls.append(a)
        raise RuntimeError("resend down")

    monkeypatch.setattr(people, "send_reminder", boom, raising=False)
    meeting_clock.tick(AT - timedelta(hours=2))                         # never raises
    meeting_clock.tick(AT - timedelta(hours=2))
    assert len(calls) == 1 and store.intros["ck1"].meeting.reminders_sent == ["24h"]


def test_a_missing_email_function_changes_nothing_else(monkeypatch):
    monkeypatch.delattr(people, "send_reminder", raising=False)
    intro()
    meeting_clock.tick(AT - timedelta(hours=2))
    assert store.intros["ck1"].meeting.reminders_sent == ["24h"]


def test_a_tick_that_raises_inside_never_escapes(monkeypatch):
    intro()

    def broken(now):
        raise ValueError("boom")

    monkeypatch.setattr(meeting_clock, "_reminders", broken)
    monkeypatch.setattr(meeting_clock.waitlist, "expire_due", broken)
    meeting_clock.tick(AT + timedelta(hours=1))                         # the other steps still run
    assert store.intros["ck1"].meeting.contacts_sent is True


def test_tick_without_a_time_uses_the_clock():
    meeting_clock.tick()


def test_the_loop_survives_a_bad_tick(monkeypatch):
    import threading
    stop, runs = threading.Event(), []

    def bad(now=None):
        runs.append(1)
        if len(runs) == 2:
            stop.set()
        raise RuntimeError("boom")

    monkeypatch.setattr(meeting_clock, "tick", bad)
    meeting_clock.run(stop, every=0)
    assert len(runs) == 2


def test_the_clock_is_off_with_meeting_clock_0_and_on_otherwise(monkeypatch):
    assert meeting_clock.enabled() is False and meeting_clock.start() is None
    monkeypatch.setenv("MEETING_CLOCK", "1")
    monkeypatch.setattr(meeting_clock, "run", lambda stop, every=0: stop.wait())
    started = meeting_clock.start()
    assert started is not None
    t, stop = started
    stop.set()
    t.join(2)
    assert not t.is_alive()
