"""Part 4. Ids of deleted profiles (DELETE /profiles/{pid}). A tombstone is set BEFORE anything is deleted, and the
places that write data about a person (run events, conversations, results, pair cache) check it under `lock`, so a run
that was already going can never write a deleted person back. It lives in memory and in the `erased_ids` table, so it
survives a restart. Ids are random and never reused, so a tombstone never has to expire."""
from __future__ import annotations

import logging
import threading
from typing import Callable, Iterable

from app.contracts import now
from app.platform.store import store

log = logging.getLogger("platform.tombstone")

lock = threading.RLock()
_ids: set[str] = set()


def load() -> None:
    with lock:
        _ids.clear()
        _ids.update(r["id"] for r in store.db.q("SELECT id FROM erased_ids"))


def mark(pid: str) -> None:
    with lock:                                    # waits for any write in progress; later writes see the tombstone
        store.db.x("INSERT OR IGNORE INTO erased_ids(id, at) VALUES(?,?)", (pid, now().isoformat()))
        _ids.add(pid)


def is_erased(pid: str | None) -> bool:
    return pid is not None and pid in _ids


def write_unless_erased(ids: Iterable[str | None], write: Callable[[], None]) -> bool:
    """Run `write` only if none of `ids` is erased, atomically with respect to mark(). False when it was skipped."""
    with lock:
        if any(is_erased(i) for i in ids):
            return False
        write()
        return True


def _reset() -> None:
    """Test hook."""
    with lock:
        _ids.clear()
        store.db.x("DELETE FROM erased_ids")


load()
