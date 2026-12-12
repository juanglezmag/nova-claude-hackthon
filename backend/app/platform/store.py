"""Part 4. Store. Dict-like attributes written through to SQLite (DB_PATH, default :memory:).
Reads come from memory; every assignment or delete is also written. Always assign whole values:
store.results[pid] = new_list (store.results[pid].append(x) would not be persisted)."""
from __future__ import annotations

import logging
import threading
from collections.abc import MutableMapping
from typing import Any

from pydantic import TypeAdapter

from app.contracts import AgentCard, Conversation, MatchResult, Person, now
from app.platform.db import DB, db_path
from app.platform.models import EventRecord, Highlight, Intro, RecruiterCode, RecruiterSession, SlotOffer


logger = logging.getLogger(__name__)


class Table(MutableMapping):
    def __init__(self, db: DB, name: str, type_: Any) -> None:
        self._db, self._name, self._ta = db, name, TypeAdapter(type_)
        self._lock = threading.RLock()
        self._mem: dict[str, Any] = {}
        for r in db.q(f"SELECT id, json FROM {name} ORDER BY rowid"):
            try:
                self._mem[r["id"]] = self._ta.validate_json(r["json"])
            except Exception:                                  # unreadable row: drop it, never block the boot
                logger.warning("store: dropping unreadable row %s[%s]", name, r["id"])
                db.x(f"DELETE FROM {name} WHERE id=?", (r["id"],))

    def __getitem__(self, key: str): return self._mem[key]
    def __contains__(self, key: object) -> bool: return key in self._mem
    def __len__(self) -> int: return len(self._mem)
    def __iter__(self): return iter(list(self._mem))   # snapshot: safe while another thread writes
    def keys(self): return list(self._mem)
    def values(self): return list(self._mem.values())
    def items(self): return list(self._mem.items())
    def get(self, key, default=None): return self._mem.get(key, default)

    def __setitem__(self, key: str, value) -> None:
        with self._lock:
            self._db.x(f"INSERT INTO {self._name}(id, json, updated_at) VALUES(?,?,?) "
                       "ON CONFLICT(id) DO UPDATE SET json=excluded.json, updated_at=excluded.updated_at",
                       (key, self._ta.dump_json(value).decode(), now().isoformat()))
            self._mem[key] = value

    def __delitem__(self, key: str) -> None:
        with self._lock:
            if key not in self._mem:
                raise KeyError(key)
            self._db.x(f"DELETE FROM {self._name} WHERE id=?", (key,))
            del self._mem[key]


class Store:
    def __init__(self, path: str | None = None) -> None:
        self.db = DB(path or db_path())
        self.people: MutableMapping[str, Person] = Table(self.db, "people", Person)
        self.cards: MutableMapping[str, AgentCard] = Table(self.db, "cards", AgentCard)
        self.conversations: MutableMapping[str, Conversation] = Table(self.db, "conversations", Conversation)
        self.results: MutableMapping[str, list[MatchResult]] = Table(self.db, "results", list[MatchResult])
        self.intros: MutableMapping[str, Intro] = Table(self.db, "intros", Intro)  # key: intro.id
        self.edit_tokens: MutableMapping[str, str] = Table(self.db, "edit_tokens", str)  # profile id to its owner's secret
        self.connector_tokens: MutableMapping[str, str] = Table(self.db, "connector_tokens", str)  # sha256 of a connector token to its profile id
        self.events: MutableMapping[str, EventRecord] = Table(self.db, "events", EventRecord)  # slug to event
        self.event_of: MutableMapping[str, str] = Table(self.db, "event_of", str)  # live profile id to the slug it joined
        self.recruiter_codes: MutableMapping[str, RecruiterCode] = Table(self.db, "recruiter_codes", RecruiterCode)  # sha256 of a company code
        self.recruiter_sessions: MutableMapping[str, RecruiterSession] = Table(self.db, "recruiter_sessions", RecruiterSession)  # sha256 of a sign-in token
        self.slot_offers: MutableMapping[str, SlotOffer] = Table(self.db, "slot_offers", SlotOffer)  # freed meeting spots offered to a waitlist
        self.highlights: MutableMapping[str, list[Highlight]] = Table(self.db, "highlights", list[Highlight])  # BEER1: conversation id to its highlights


store = Store()
