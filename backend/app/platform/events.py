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

Runs are scoped: a person's candidates come only from their own event (same_event). The room screen (/event/live)
is the default event's: people, joins, conversations and double yeses of other events are not counted there.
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


def _default_record() -> EventRecord:
    return EventRecord(event=DEFAULT_EVENT, kind="default", seeded=True, created_at=now())


def record(slug: str) -> EventRecord | None:
    """The stored record; the default event always answers, even before ensure() or on a fresh store."""
    r = store.events.get(slug)
    if r is None and slug == DEFAULT_EVENT.id:
        r = _default_record()
    return r


def ensure() -> None:
    """Create the default event and the EVENTS ones that are missing. Safe to repeat."""
    old = store.events.get(DEFAULT_EVENT.id)
    if old is None:
        store.events[DEFAULT_EVENT.id] = _default_record()
    elif old.event != DEFAULT_EVENT:                    # the contract's default changed: follow it, keep join_open
        store.events[DEFAULT_EVENT.id] = old.model_copy(update={"event": DEFAULT_EVENT})
    for r in parse_env(os.getenv("EVENTS", "")):
        if r.event.id not in store.events:
            store.events[r.event.id] = r


def get(slug: str) -> EventRecord:
    """The event, or 404 with the same message whatever the slug looks like."""
    r = record(slug) if valid_slug(slug) or slug == DEFAULT_EVENT.id else None
    if r is None:
        raise HTTPException(404, detail={"code": "unknown_event", "message": "No event with that address."})
    return r


def event_of(pid: str) -> str:
    """The slug of the event a person is in. Seeded people answer the default event (they are in every seeded one).
    A live profile whose event no longer exists falls back to the default event instead of vanishing."""
    slug = store.event_of.get(pid, DEFAULT_EVENT.id)
    return slug if record(slug) is not None else DEFAULT_EVENT.id


def in_event(p: Person, rec: EventRecord) -> bool:
    if p.source == "nova":                              # real Nova people are never at an event
        return False
    if p.source == "live":
        return event_of(p.id) == rec.event.id
    return rec.seeded                                   # dataset and simulated: fictional, shared by seeded events


def same_event(me: str, other: str) -> bool:
    """True when `other` is in the event of `me` (where `me`'s run looks for candidates)."""
    rec = record(event_of(me))
    if rec is None:
        return False
    p = store.people.get(other)
    if p is None:                                       # a card with no person record: as before, the default event's
        return rec.event.id == DEFAULT_EVENT.id
    return in_event(p, rec)


def apart(a: str, b: str) -> bool:
    """True only when a and b are known to be in different events. Nova members belong to no event (they never get
    an agent), and unknown ids give no evidence: both answer False, so callers keep their own checks for those."""
    pa, pb = store.people.get(a), store.people.get(b)
    if pa is None or pb is None or "nova" in (pa.source, pb.source):
        return False
    return not (same_event(a, b) and same_event(b, a))


def on_room_screen(pid: str) -> bool:
    """The room screen shows the default event only."""
    return event_of(pid) == DEFAULT_EVENT.id


def members(slug: str) -> list[Person]:
    rec = get(slug)
    return [p for p in store.people.values() if in_event(p, rec)]


def public(rec: EventRecord) -> dict:
    """What anyone may read about an event: the contract fields plus whether it takes sign-ups and how many are in."""
    return {**rec.event.model_dump(), "join_open": rec.join_open, "attendee_count": len(members(rec.event.id))}


def stand_ids(rec: EventRecord) -> list[str]:
    """The people marked as stands in this event. A record with no list (None) suggests the seeded recruiters of the kit
    (the vault's RECRUITERS) that are in the pool of a seeded event; an explicit list, even an empty one, is used as is."""
    if rec.stands is not None:
        return [s for s in rec.stands if s in store.people]
    if not rec.seeded:
        return []
    try:
        from app.matching.vault import RECRUITERS       # read only: which seeded people the vault marks as recruiters
    except Exception:
        logger.warning("stand_ids: could not read RECRUITERS from the vault; no default stands", exc_info=True)
        return []
    return sorted(s for s in RECRUITERS if s in store.people and in_event(store.people[s], rec))
