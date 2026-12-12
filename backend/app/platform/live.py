"""Part 4. The room screen feed (GET /event/live): anonymous, aggregated activity, open to anyone.
Privacy (#98): the public view shows no matches, conversations, reasons or who fits with whom. So nothing here keeps or
sends a person id, a name, a turn text or a verdict: only counters and fixed sentences. The pipeline hooks hand this module
events that carry ids; they are used for bookkeeping inside the lock (is this conversation new?) and never leave it.
Each subscriber has a small bounded queue; publishing never waits. A slow reader loses its oldest messages, never stalls
a run (stats are state, so the next one makes up for any it lost)."""
from __future__ import annotations

import json
import logging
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
SEED_RETRY_S = 5.0       # a failed seed is tried again at most this often
logger = logging.getLogger(__name__)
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


def _stored_totals() -> tuple[set[str], set[str], set[str]]:
    """(conversation ids, ids with a no, accepted intro ids) of the room, read from the store once. The ids stay in here."""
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
    from app.platform.models import is_double_yes
    yes = {i.id for i in store.intros.values() if is_double_yes(i) and room(i.a_id) and room(i.b_id)}
    return convs, noes, yes


class LiveHub:
    """The totals are monotonic counters: seeded once from the store the first time the hub is touched (before any run of
    this process can have saved a conversation) and at app start, then moved only by events. They never go down: a
    re-written result list or an erased profile does not take a number back, and no event walks the store.
    Each one is a set of ids (conversations, no's, accepted intros) plus a count of events that carried no id. Seeding is a
    union, so two threads seeding at once, or a seed after some events, count every id once.
    Known limit, left as it is: nothing new is saved for the no's. After a restart they are the no's still found in
    `store.results` (which a later run of the same person rewrites), so a restart can show fewer no's than before it.
    The conversations and the double yeses are rebuilt in full from their own tables."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._subs: set[queue.Queue] = set()
        self._reset()

    def _reset(self) -> None:
        self._talking: dict[tuple[str, str], int] = {}      # (run, other side) -> turns so far; ids never leave this dict
        self._seeded = False
        self._retry_at = 0.0
        self._counted: set[str] = set()                     # conversation ids in the total: a repeated result is not a new one
        self._no_ids: set[str] = set()
        self._yes_ids: set[str] = set()                     # accepted intro ids: a repeated accept is not a new double yes
        self._anon = [0, 0, 0]                              # events with no id: done, no, double yes
        self._ticker: deque[dict] = deque(maxlen=TICKER_KEEP)
        self._last_tick: dict[str, float] = {}

    def reset(self) -> None:
        """For tests: forget the counters (they are seeded again from the store), the ticker and every subscriber."""
        with self._lock:
            self._reset()
            self._subs.clear()

    def seed(self) -> bool:
        """Read the store into the counters. Outside the lock: it can be slow. A failure is logged (no data) and retried at
        most every SEED_RETRY_S; the feed keeps working on the counts it has. True when the counters are seeded."""
        if self._seeded:
            return True
        if time.monotonic() < self._retry_at:
            return False
        try:
            convs, noes, yes = _stored_totals()
        except Exception as e:
            self._retry_at = time.monotonic() + SEED_RETRY_S
            logger.warning("room totals could not be read from the store (%s); retrying in %ss", type(e).__name__, SEED_RETRY_S)
            return False
        with self._lock:
            self._counted |= convs
            self._no_ids |= noes
            self._yes_ids |= yes
            self._seeded = True
        return True

    _seed = seed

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
        """Caller holds the lock. `conversations_done` and `talking` never overlap: a conversation is counted only
        once its result came, and a repeated result for the same one is ignored."""
        return {"talking": len(self._talking), "conversations_done": len(self._counted) + self._anon[0],
                "said_no": len(self._no_ids) + self._anon[1], "double_yes": len(self._yes_ids) + self._anon[2]}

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
        self._seed()
        room = self._room_numbers()                            # outside the lock
        with self._lock:                                       # counters read and published in one go: no stale one overtakes
            self._publish("stats", {**room, **self._counters()})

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
                    is_no = type_ == "result" and data.get("is_match") is False
                    if conv:
                        self._counted.add(conv)
                        if is_no:
                            self._no_ids.add(conv)
                    else:
                        self._anon[0] += 1
                        self._anon[1] += is_no
                    if is_no:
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
        try:                                                   # the feed never breaks the request that called it
            with self._lock:
                self._tick("join", "Someone just joined the room")
            self._changed()
        except Exception as e:
            logger.warning("room feed: join not published (%s)", type(e).__name__)

    def double_yes(self, intro_id: str | None = None) -> None:
        """A double yes happened. With the intro id it is counted once however often it is reported, and not again if the
        seed already found it accepted in the store."""
        try:
            self._seed()
            with self._lock:
                if intro_id:
                    if intro_id in self._yes_ids:
                        return
                    self._yes_ids.add(intro_id)
                else:
                    self._anon[2] += 1
                self._tick("double_yes", "A double yes just happened")
            self._changed()
        except Exception as e:
            logger.warning("room feed: double yes not published (%s)", type(e).__name__)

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
