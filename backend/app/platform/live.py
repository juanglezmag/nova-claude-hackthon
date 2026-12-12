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


class LiveHub:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._subs: set[queue.Queue] = set()
        self._reset()

    def _reset(self) -> None:
        self._talking: dict[tuple[str, str], int] = {}      # (run, other side) -> turns so far; ids never leave this dict
        self._ticker: deque[dict] = deque(maxlen=TICKER_KEEP)
        self._last_tick: dict[str, float] = {}

    def reset(self) -> None:
        """For tests: forget the counters, the ticker and every subscriber."""
        with self._lock:
            self._reset()
            self._subs.clear()

    # ---- numbers ----------------------------------------------------------------------------------------------------

    def _stats(self) -> dict:
        from app.platform.runs import runs                     # late: runs imports this module
        from app.contracts import DEFAULT_EVENT
        from app.platform import events
        from app.platform.store import store
        people = events.members(DEFAULT_EVENT.id)              # the room screen shows the default event only
        # The totals come from the persistent store (conversations, saved verdicts, accepted intros), not from memory:
        # a deploy or restart must not zero them, and they are the whole event, not a window of the feed.
        room = events.on_room_screen
        convs = {c.id for c in store.conversations.values() if room(c.a_id) and room(c.b_id)}
        noes: set[str] = set()
        for results in store.results.values():
            for m in results:
                if room(m.a_id) and room(m.b_id):
                    convs.add(m.conversation_id)
                    if not m.is_match:
                        noes.add(m.conversation_id)
        yes = sum(1 for i in store.intros.values() if i.status == "accepted" and room(i.a_id) and room(i.b_id))
        return {"people": len(people), "people_live": sum(1 for p in people if p.source == "live"),
                "runs_active": runs.active_count(room_only=True), "talking": len(self._talking), "conversations_done": len(convs),
                "said_no": len(noes), "double_yes": yes}

    def snapshot(self) -> dict:
        with self._lock:
            return {**self._stats(), "ticker": list(self._ticker)}

    # ---- subscribers ------------------------------------------------------------------------------------------------

    def subscribe(self) -> queue.Queue:
        with self._lock:
            if len(self._subs) >= MAX_SUBSCRIBERS:
                raise Busy()
            q: queue.Queue = queue.Queue(maxsize=QUEUE_MAX)
            q.put_nowait(("snapshot", {**self._stats(), "ticker": list(self._ticker)}))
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
        self._publish("stats", self._stats())

    # ---- hooks (called by the platform) -----------------------------------------------------------------------------

    def observe(self, run_id: str, type_: str, data: dict) -> None:
        """A run event, as emitted. Only its type and the fact that a conversation exists are used."""
        if type_ not in ("turn", "result", "error"):
            return
        with self._lock:
            key = (run_id, str(data.get("with") or ""))
            if not key[1]:
                return
            if type_ == "turn":
                new = key not in self._talking
                self._talking[key] = self._talking.get(key, 0) + 1
                if new:
                    self._tick("talk", "Two agents are talking now")
                    self._changed()
                return
            turns = self._talking.pop(key, None)
            if type_ == "error" and turns is None:
                return
            if type_ == "result" and data.get("is_match") is False:
                self._tick("no", "An agent said no for someone")
            else:
                n = turns or 0
                self._tick("done", f"Two agents finished talking · {n} turn{'s' if n != 1 else ''}" if n else "Two agents finished talking")
            self._changed()

    def run_ended(self, run_id: str) -> None:
        with self._lock:
            gone = [k for k in self._talking if k[0] == run_id]
            for k in gone:
                del self._talking[k]
            self._changed()

    def run_changed(self) -> None:
        with self._lock:
            self._changed()

    def joined(self) -> None:
        with self._lock:
            self._tick("join", "Someone just joined the room")
            self._changed()

    def double_yes(self) -> None:
        with self._lock:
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
