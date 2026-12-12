"""Part 4. Meetings v2: the clock. `tick(now)` is idempotent and never raises: reminders 24 h and 1 h before a confirmed
meeting, the contacts email after it, and waitlist offers that ran out. `run()` calls it every TICK_SECONDS in a daemon
thread started by the app's lifespan; MEETING_CLOCK=0 turns that off (tests call tick directly).

A flag is saved under the intros lock BEFORE the email is sent, so each email goes at most once even if the send fails.
Each email only inside its window, so the first tick after a deploy never mails an old meeting:
reminder 24h in [at-24h, at-1h), reminder 1h in [at-1h, at), contacts in [at+15min, at+3h). Never for a cancelled one."""
from __future__ import annotations

import logging
import os
import threading
from datetime import datetime, timedelta, timezone

from app.platform import intros, waitlist
from app.platform.models import Intro
from app.platform.store import store

logger = logging.getLogger(__name__)

TICK_SECONDS = 60
DAY, HOUR = timedelta(hours=24), timedelta(hours=1)
CONTACTS_FROM, CONTACTS_UNTIL = timedelta(minutes=15), timedelta(hours=3)


def enabled() -> bool:
    return os.getenv("MEETING_CLOCK", "1").strip().lower() not in ("0", "false", "no", "off")


def _due_reminder(i: Intro, now: datetime) -> str | None:
    m = i.meeting
    if i.status != "accepted" or m is None or m.status != "confirmed":
        return None
    if m.at - DAY <= now < m.at - HOUR and m.updated_at < m.at - DAY:
        kind = "24h"
    elif m.at - HOUR <= now < m.at and m.updated_at < m.at - HOUR:
        kind = "1h"
    else:
        return None
    return None if kind in m.reminders_sent else kind


def _due_contacts(i: Intro, now: datetime) -> bool:
    m = i.meeting
    return (i.status == "accepted" and m is not None and m.status == "confirmed" and not m.contacts_sent
            and m.at + CONTACTS_FROM <= now < m.at + CONTACTS_UNTIL)


def _claim(iid: str, now: datetime, what: str) -> tuple[Intro, str] | None:
    """Mark the flag under the lock if it is still due; returns the saved intro and the reminder kind ("" for contacts)."""
    with intros._lock:
        i = store.intros.get(iid)
        if i is None or i.meeting is None:
            return None
        if what == "reminder":
            kind = _due_reminder(i, now)
            if kind is None:
                return None
            upd = {"reminders_sent": [*i.meeting.reminders_sent, kind]}
        else:
            kind = ""
            if not _due_contacts(i, now):
                return None
            upd = {"contacts_sent": True}
        i = i.model_copy(update={"meeting": i.meeting.model_copy(update=upd)})
        store.intros[iid] = i
        return i, kind


def tick(now: datetime | None = None) -> None:
    now = now or datetime.now(timezone.utc)
    for step in (_reminders, _contacts, waitlist.expire_due):
        try:
            step(now)
        except Exception:
            logger.warning("meeting clock: %s failed", getattr(step, "__name__", "step"), exc_info=True)


def _reminders(now: datetime) -> None:
    for iid in [i.id for i in list(store.intros.values()) if _due_reminder(i, now)]:
        if got := _claim(iid, now, "reminder"):
            intros.send_later("send_reminder", got[0], got[1])


def _contacts(now: datetime) -> None:
    for iid in [i.id for i in list(store.intros.values()) if _due_contacts(i, now)]:
        if got := _claim(iid, now, "contacts"):
            intros.send_later("send_contacts", got[0])


def run(stop: threading.Event, every: float = TICK_SECONDS) -> None:
    """Blocks until `stop` is set; a bad tick is logged and the next one still runs."""
    while not stop.wait(every):
        try:
            tick()
        except Exception:
            logger.warning("meeting clock tick failed", exc_info=True)


def start() -> tuple[threading.Thread, threading.Event] | None:
    """Start the loop thread, or None when MEETING_CLOCK=0. Never raises."""
    if not enabled():
        return None
    try:
        stop = threading.Event()
        t = threading.Thread(target=run, args=(stop,), name="meeting-clock", daemon=True)
        t.start()
        return t, stop
    except Exception:
        logger.warning("meeting clock did not start", exc_info=True)
        return None
