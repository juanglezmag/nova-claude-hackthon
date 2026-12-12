"""Part 4. The room screen feed (GET /event/live): anonymous, aggregated activity, open to anyone.
Privacy (#98): the public view shows no matches, conversations, reasons or who fits with whom. So nothing here keeps or
sends a person id, a name, a turn text or a verdict: only counters and fixed sentences. The pipeline hooks hand this module
events that carry ids; they are used for bookkeeping inside the lock (is this conversation new?) and never leave it.
Each subscriber has a small bounded queue; publishing never waits. A slow reader loses its oldest messages, never stalls
a run (stats are state, so the next one makes up for any it lost)."""
from __future__ import annotations

import json
import queue
import threading
import time
from collections import deque
from typing import Iterator

from app.platform import settings

QUEUE_MAX = 64            # messages waiting per subscriber
MAX_SUBSCRIBERS = 12      # screens: each one holds a worker thread while connected
TICKER_KEEP = 8           # sentences sent in the snapshot
TICK_GAP_S = 1.5          # the same kind of sentence at most this often, so a burst of 15 chats reads as one line
ALWAYS = ('join', 'double_yes')   # rare and worth every time


class Busy(Exception):
    """MAX_SUBSCRIBERS screens are already connected."""


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


def _in_room(pid: str) -> bool:
    """On the room screen: a person of the default event. Nova members and people of other events are not."""
    from app.contracts import DEFAULT_EVENT
    from app.platform import events
    from app.platform.store import store
    p = store.people.get(pid)
    if p is None:
        return events.on_room_screen(pid)
    return events.in_event(p, events.get(DEFAULT_EVENT.id))


def _stored_totals() -> tuple[set[str], set[str], int]:
    """(conversation ids, ids with a no, accepted intros) of the room, read from the store once. The ids stay in here."""
    from app.platform.store import store
    memo: dict[str, bool] = {}

    def room(pid: str) -> bool:
        if pid not in memo:
            memo[pid] = _in_room(pid)
        return memo[pid]

    convs = {c.id for c in store.conversations.values() if room(c.a_id) and room(c.b_id)}
    noes: set[str] = set()
    for results in store.results.values():
        for m in results:
            if room(m.a_id) and room(m.b_id):
                convs.add(m.conversation_id)
                if not m.is_match:
                    noes.add(m.conversation_id)
    yes = sum(1 for i in store.intros.values() if i.status == "accepted" and room(i.a_id) and room(i.b_id))
    return convs, noes, yes


class LiveHub:
    """The totals are monotonic counters: seeded once from the store the first time the hub is touched (before any run of
    this process can have saved a conversation), then moved only by events. They never go down: a re-written result list
    or an erased profile does not take a number back, and no event walks the store."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._subs: set[queue.Queue] = set()
        self._reset()

    def _reset(self) -> None:
        self._talking: dict[tuple[str, str], int] = {}      # (run, other side) -> turns so far; ids never leave this dict
        self._seeded = False
        self._counted: set[str] = set()                     # conversation ids already in _done: a repeated result is not a new one
        self._done = 0
        self._said_no = 0
        self._double_yes = 0
        self._ticker: deque[dict] = deque(maxlen=TICKER_KEEP)
        self._last_tick: dict[str, float] = {}

    def reset(self) -> None:
        """For tests: forget the counters (they are seeded again from the store), the ticker and every subscriber."""
        with self._lock:
            self._reset()
            self._subs.clear()

    def _seed(self) -> None:
        """Outside the lock: reading the store can be slow. A race seeds twice with the same numbers; the first one wins."""
        if self._seeded:
            return
        convs, noes, yes = _stored_totals()
        with self._lock:
            if self._seeded:
                return
            self._counted, self._done, self._said_no, self._double_yes = convs, len(convs), len(noes), yes
            self._seeded = True

    # ---- numbers ----------------------------------------------------------------------------------------------------

    def _room_numbers(self) -> dict:
        """People and active runs: the registry and the people table, read with no hub lock held."""
        from app.platform.runs import runs                     # late: runs imports this module
        from app.contracts import DEFAULT_EVENT
        from app.platform import events
        people = events.members(DEFAULT_EVENT.id)              # the room screen shows the default event only
        return {"people": len(people), "people_live": sum(1 for p in people if p.source == "live"),
                "runs_active": runs.active_count(room_only=True)}

    def _counters(self) -> dict:
        """Caller holds the lock. `conversations_done` and `talking` never overlap: a conversation is in _done only
        once its result came, and a repeated result for the same one is ignored."""
        return {"talking": len(self._talking), "conversations_done": self._done, "said_no": self._said_no,
                "double_yes": self._double_yes}

    def _stats(self) -> dict:
        self._seed()
        room = self._room_numbers()
        with self._lock:
            return {**room, **self._counters()}

    def snapshot(self) -> dict:
        s = self._stats()
        with self._lock:
            return {**s, "ticker": list(self._ticker)}

    # ---- subscribers ------------------------------------------------------------------------------------------------

    def subscribe(self) -> queue.Queue:
        first = self._stats()                                  # outside the lock
        with self._lock:
            if len(self._subs) >= MAX_SUBSCRIBERS:
                raise Busy()
            q: queue.Queue = queue.Queue(maxsize=QUEUE_MAX)
            q.put_nowait(("snapshot", {**first, **self._counters(), "ticker": list(self._ticker)}))
            self._subs.add(q)
            return q

    def unsubscribe(self, q: queue.Queue) -> None:
        with self._lock:
            self._subs.discard(q)

    def _publish(self, event: str, data: dict) -> None:
        """Caller holds the lock. Never blocks: a full queue drops its oldest message to make room."""
        for q in self._subs:
            while True:
                try:
                    q.put_nowait((event, data))
                    break
                except queue.Full:
                    try:
                        q.get_nowait()
                    except queue.Empty:
                        pass

    def _tick(self, kind: str, text: str) -> None:
        mono = time.monotonic()
        if kind not in ALWAYS and mono - self._last_tick.get(kind, -1e9) < TICK_GAP_S:
            return
        self._last_tick[kind] = mono
        item = {"kind": kind, "text": text, "at": int(time.time() * 1000)}
        self._ticker.append(item)
        self._publish("tick", item)

    def _changed(self) -> None:
        """Call with no lock held: the numbers are read outside it, then published under it."""
        stats = self._stats()
        with self._lock:
            self._publish("stats", stats)

    # ---- hooks (called by the platform) -----------------------------------------------------------------------------

    def observe(self, run_id: str, type_: str, data: dict) -> None:
        """A run event, as emitted. Only its type and the fact that a conversation exists are used."""
        if type_ not in ("turn", "result", "error"):
            return
        self._seed()                                           # before the first turn: nothing of this process is in the store yet
        with self._lock:
            key = (run_id, str(data.get("with") or ""))
            if not key[1]:
                return
            if type_ == "turn":
                new = key not in self._talking
                self._talking[key] = self._talking.get(key, 0) + 1
                if new:
                    self._tick("talk", "Two agents are talking now")
                changed = new
            else:
                turns = self._talking.pop(key, None)
                if type_ == "error" and turns is None:
                    return
                conv = str(data.get("conversation_id") or "")
                if conv and conv in self._counted:             # already counted (seeded from the store or a repeated result)
                    changed = turns is not None
                else:
                    if conv:
                        self._counted.add(conv)
                    self._done += 1
                    if type_ == "result" and data.get("is_match") is False:
                        self._said_no += 1
                        self._tick("no", "An agent said no for someone")
                    else:
                        n = turns or 0
                        self._tick("done", f"Two agents finished talking · {n} turn{'s' if n != 1 else ''}" if n else "Two agents finished talking")
                    changed = True
        if changed:
            self._changed()

    def run_ended(self, run_id: str) -> None:
        with self._lock:
            gone = [k for k in self._talking if k[0] == run_id]
            for k in gone:
                del self._talking[k]
        self._changed()

    def run_changed(self) -> None:
        self._changed()

    def joined(self) -> None:
        with self._lock:
            self._tick("join", "Someone just joined the room")
        self._changed()

    def double_yes(self) -> None:
        self._seed()
        with self._lock:
            self._double_yes += 1
            self._tick("double_yes", "A double yes just happened")
        self._changed()

    # ---- stream -----------------------------------------------------------------------------------------------------

    def stream(self, heartbeat: float | None = None) -> Iterator[str]:
        hb = heartbeat or min(settings.heartbeat_s(), 5.0)      # short: a gone screen frees its slot within seconds
        q = self.subscribe()
        try:
            yield "retry: 3000\n\n"
            while True:
                try:
                    event, data = q.get(timeout=hb)
                except queue.Empty:
                    yield ": ping\n\n"
                    continue
                yield _sse(event, data)
        finally:
            self.unsubscribe(q)


live = LiveHub()
