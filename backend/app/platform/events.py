"""Part 4. Several events (backend/docs/events-admin-plan.md, PR 1).

An event is an EventRecord in store.events, keyed by its slug (= Event.id). Live profiles belong to the one event they
joined through (store.event_of). Fictional seed attendees (dataset, simulated) belong to every event with seeded=True.
Real Nova people never belong to any event. The default event (DEFAULT_EVENT) always exists, so /event and /profiles
keep working: a live profile with no event_of row is in the default event.

EVENTS creates more events on start, so a redeploy with a fresh database still has them:
    EVENTS=nova-test:test:Nova test room,pitch-demo:demo:Live demo
Each item is slug:kind[:name], kind test or demo. A test event is not seeded; a demo event is. An event that already
exists is left as it is (an organiser may have changed it). Bad items are logged and skipped. Items are split on
commas, so a name cannot contain one. City, dates and theme are copied from the default event for now (the admin form
of PR 3 sets them).

Until runs are scoped per event (PR 2), a live profile from any event can still be shortlisted by anyone, and the room
screen counts everyone: do not set EVENTS in production before PR 2.
"""
from __future__ import annotations

import logging
import os
import re

from fastapi import HTTPException

from app.contracts import DEFAULT_EVENT, Person, now
from app.platform.models import EventRecord
from app.platform.store import store

logger = logging.getLogger(__name__)

SLUG_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{1,38})[a-z0-9]$")      # 3 to 40 characters, a-z 0-9 and inner dashes
KINDS = ("test", "demo")


def valid_slug(slug: str) -> bool:
    return bool(SLUG_RE.fullmatch(slug or ""))


def _record(slug: str, kind: str, name: str) -> EventRecord:
    base = DEFAULT_EVENT
    return EventRecord(event=base.model_copy(update={"id": slug, "name": name or slug}), kind=kind,
                       seeded=kind != "test", created_at=now())


def parse_env(value: str) -> list[EventRecord]:
    """EVENTS as records. Skips (and logs) items with a bad slug or kind, and repeated slugs."""
    out: list[EventRecord] = []
    for item in (value or "").split(","):
        item = item.strip()
        if not item:
            continue
        slug, _, rest = item.partition(":")
        kind, _, name = rest.partition(":")
        slug, kind, name = slug.strip(), (kind.strip() or "demo"), name.strip()[:120]
        if not valid_slug(slug) or kind not in KINDS or slug == DEFAULT_EVENT.id or any(r.event.id == slug for r in out):
            logger.warning("EVENTS: skipping %r (slug a-z0-9-, 3 to 40 chars, kind test or demo, no repeats)", item[:60])
            continue
        out.append(_record(slug, kind, name))
    return out


def ensure() -> None:
    """Create the default event and the EVENTS ones that are missing. Safe to repeat."""
    old = store.events.get(DEFAULT_EVENT.id)
    if old is None:
        store.events[DEFAULT_EVENT.id] = EventRecord(event=DEFAULT_EVENT, kind="default", seeded=True, created_at=now())
    elif old.event != DEFAULT_EVENT:                    # the contract's default changed: follow it, keep join_open
        store.events[DEFAULT_EVENT.id] = old.model_copy(update={"event": DEFAULT_EVENT})
    for r in parse_env(os.getenv("EVENTS", "")):
        if r.event.id not in store.events:
            store.events[r.event.id] = r


def get(slug: str) -> EventRecord:
    """The event, or 404 with the same message whatever the slug looks like."""
    r = store.events.get(slug) if valid_slug(slug) or slug == DEFAULT_EVENT.id else None
    if r is None:
        raise HTTPException(404, detail={"code": "unknown_event", "message": "No event with that address."})
    return r


def event_of(pid: str) -> str:
    """The slug of the event a person is in. Seeded people answer the default event (they are in every seeded one).
    A live profile whose event no longer exists falls back to the default event instead of vanishing."""
    slug = store.event_of.get(pid, DEFAULT_EVENT.id)
    return slug if slug in store.events else DEFAULT_EVENT.id


def in_event(p: Person, rec: EventRecord) -> bool:
    if p.source == "nova":                              # real Nova people are never at an event
        return False
    if p.source == "live":
        return event_of(p.id) == rec.event.id
    return rec.seeded                                   # dataset and simulated: fictional, shared by seeded events


def members(slug: str) -> list[Person]:
    rec = get(slug)
    return [p for p in store.people.values() if in_event(p, rec)]


def public(rec: EventRecord) -> dict:
    """What anyone may read about an event: the contract fields plus whether it takes sign-ups and how many are in."""
    return {**rec.event.model_dump(), "join_open": rec.join_open, "attendee_count": len(members(rec.event.id))}
