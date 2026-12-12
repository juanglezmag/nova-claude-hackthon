"""Part 4. Run registry: one background thread per run, an append-only event log per run, any number of SSE readers that
replay from any position, and the rows behind GET /runs/{id} and GET /metrics.
A run belongs to the registry, not to the connection that asked for it: closing a stream never cancels it.
What is kept where:
- `runs` and `run_stages`: ids, counts, durations, models and token numbers only. No names, no text, no keys.
- `run_events`: the event log, which DOES contain the text of the conversation turns and the shortlist. It is deleted
  at boot for runs older than RUN_EVENTS_TTL_H hours (default 24, see prune_events). In memory only the last
  MAX_REMEMBERED (50) runs are kept; an older one is read back from `run_events` while it lasts."""
from __future__ import annotations

import json
import logging
import threading
import time
import uuid
from datetime import datetime, timedelta
from typing import Iterator

from app.contracts import RunEvent, now
from app.platform import settings, tombstone
from app.platform.db import DB
from app.platform.live import live as livefeed
from app.platform.store import store

log = logging.getLogger("platform.runs")

MAX_REMEMBERED = 50
GRACE_S = 2.0                      # the watchdog fires this long after RUN_TIMEOUT_S, so the pipeline's own timeout wins
STAGES = ("shortlist", "converse", "judge", "decide")


def sse(seq: int, ev: RunEvent) -> str:
    """`event` first (tests and the front read it first); the id line lets EventSource resume with Last-Event-ID."""
    return f"event: {ev.type}\ndata: {json.dumps(ev.data, default=str)}\nid: {seq}\n\n"


VERDICT_PUBLIC = ("a_id", "b_id", "value_for_a", "value_for_b", "outcome", "reasons", "first_question")


def public_data(type_: str, data: dict) -> dict:
    """Only the public verdict fields leave the server in verdict and result events (Part 3 decision, #47, PR #60)."""
    if type_ == "verdict":
        return {k: v for k, v in data.items() if k in VERDICT_PUBLIC or k == "with"}
    if type_ == "result" and isinstance(data.get("verdict"), dict):
        return {**data, "verdict": {k: v for k, v in data["verdict"].items() if k in VERDICT_PUBLIC}}
    if type_ == "shortlist" and isinstance(data.get("candidates"), list):      # older saved runs carried `why`
        return {**data, "candidates": [{k: v for k, v in c.items() if k != "why"} if isinstance(c, dict) else c
                                       for c in data["candidates"]]}
    return data


REDACTED = "redacted"


def _warm_beer(person_id: str) -> None:
    """BEER (#337): the 🍺 tab's highlights are made after the run, not on the first open. Never breaks a run."""
    try:
        from app.people.highlights import warm
        warm(person_id)
    except Exception:
        log.warning("beer highlights warm-up failed for %s", person_id, exc_info=True)


def redacted(at=None) -> RunEvent:
    """An event emptied by a delete, kept in the same position so every `seq` and every reader's counter stays aligned.
    The type is not in the contracts' Literal (Part 4 may not edit contracts.py), so it is built without validation.
    The front counts it (it has a listener that ignores it); a SSE comment would not reach EventSource and would
    desynchronise the `after` it sends on reconnect, and a real type (turn, error) would be drawn."""
    if isinstance(at, str):                            # model_construct skips validation: a time read back from the db
        at = datetime.fromisoformat(at)                  # is text, and a second delete would fail on .isoformat()
    return RunEvent.model_construct(type=REDACTED, data={}, at=at or now())


def _event(type_: str, data: dict, at) -> RunEvent:
    return redacted(at) if type_ == REDACTED else RunEvent(type=type_, data=data, at=at)


def _without_erased(ev: RunEvent) -> RunEvent:
    """A shortlist never carries a candidate that was deleted."""
    cands = ev.data.get("candidates")
    if ev.type == "shortlist" and isinstance(cands, list):
        keep = [c for c in cands if not (isinstance(c, dict) and tombstone.is_erased(c.get("person_id")))]
        if len(keep) != len(cands):
            return RunEvent(type=ev.type, data={**ev.data, "candidates": keep}, at=ev.at)
    return ev


def _on_screen(pid: str) -> bool:
    from app.platform import events                    # late: events imports store, as this module does
    return events.on_room_screen(pid)


class RunState:
    def __init__(self, run_id: str, person_id: str, status: str = "running", events: list[RunEvent] | None = None,
                 db: DB | None = None) -> None:
        self.id, self.person_id, self.status = run_id, person_id, status
        self.events: list[RunEvent] = events or []
        self.cond = threading.Condition()
        self._db = db

    @property
    def running(self) -> bool:
        """In flight: not marked finished and `done` has not been emitted."""
        return self.status == "running" and not (self.events and self.events[-1].type == "done")

    def emit(self, ev: RunEvent) -> None:
        with self.cond, tombstone.lock:
            if self.events and self.events[-1].type == "done":      # done is the last event, whoever closed the run
                return
            if tombstone.is_erased(self.person_id) or tombstone.is_erased(ev.data.get("with")):
                return                                             # a deleted profile leaves nothing in any run log
            ev = _without_erased(ev)
            self.events.append(ev)
            seq = len(self.events)
            try:
                (self._db or store.db).x("INSERT OR REPLACE INTO run_events(run_id, seq, type, data, at) VALUES(?,?,?,?,?)",
                                         (self.id, seq, ev.type, json.dumps(ev.data, default=str), ev.at.isoformat()))
            except Exception:                                  # the live stream matters more than the saved copy
                log.exception("run %s: could not save event %s", self.id, seq)
            self.cond.notify_all()
        try:
            if _on_screen(self.person_id):
                livefeed.observe(self.id, ev.type, ev.data)      # counters only: the room screen never gets ids or text
        except Exception:
            log.exception("live feed failed")

    def finish(self, status: str) -> None:
        with self.cond:
            if self.status != "running":           # first close wins (watchdog or pipeline), never overwritten
                return
            self.status = status
            self.cond.notify_all()

    def stream(self, after: int = 0, heartbeat: float | None = None) -> Iterator[str]:
        """SSE text. Replays the events after position `after`, then follows the run. A comment line keeps proxies open."""
        hb = heartbeat or settings.heartbeat_s()
        i = max(0, after)
        yield "retry: 3000\n\n"
        while True:
            with self.cond:
                if i >= len(self.events) and self.running:
                    self.cond.wait(timeout=hb)
                batch, running = self.events[i:], self.running
            if batch:
                for ev in batch:
                    i += 1
                    yield sse(i, ev)
            elif running:
                yield ": ping\n\n"
            else:
                return


class RunBusy(Exception):
    """MAX_RUNS runs are already in flight."""


class ProfileGone(Exception):
    """The profile was deleted (tombstone): no run can start for it."""


class RunManager:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._runs: dict[str, RunState] = {}
        self._active: dict[str, str] = {}          # person_id -> run_id of the run in flight
        self._cancels: dict[str, threading.Event] = {}   # run_id -> set to stop the run (profile deleted)

    def _in_flight(self, person_id: str) -> RunState | None:
        rid = self._active.get(person_id)
        if rid and self._runs[rid].running:
            return self._runs[rid]
        return None

    def active_count(self, room_only: bool = False) -> int:
        """Runs in flight. room_only: only those of the room screen's event (the default one)."""
        with self._lock:
            running = [s for s in self._runs.values() if s.running]
        return sum(1 for s in running if _on_screen(s.person_id)) if room_only else len(running)

    def _remember(self, state: RunState) -> None:
        """Keep the last MAX_REMEMBERED runs in memory; never drop one in flight. Caller holds the lock."""
        self._runs[state.id] = state
        for rid in [r for r, s in self._runs.items() if not s.running][:max(0, len(self._runs) - MAX_REMEMBERED)]:
            del self._runs[rid]
            self._cancels.pop(rid, None)
            for pid in [p for p, a in self._active.items() if a == rid]:
                del self._active[pid]

    def start(self, person_id: str, k: int = 5, with_nova: bool = True) -> RunState:
        """Single flight: while a run is in flight for a profile, every caller gets that same run.
        RunBusy when MAX_RUNS runs (any profile) are already in flight."""
        with self._lock:
            if tombstone.is_erased(person_id):
                raise ProfileGone(person_id)
            live = self._in_flight(person_id)
            if live:
                return live
            if sum(1 for s in self._runs.values() if s.running) >= settings.max_runs():
                raise RunBusy()
            db = store.db
            state = RunState("run_" + uuid.uuid4().hex[:12], person_id, db=db)
            self._active[person_id] = state.id
            self._cancels[state.id] = threading.Event()
            self._remember(state)
            try:
                begin(db, state.id, person_id, k, with_nova)
                threading.Thread(target=self._work, args=(state, k, with_nova), daemon=True, name=state.id).start()
            except Exception:                      # no ghost run holding a MAX_RUNS slot forever
                self._runs.pop(state.id, None)
                self._active.pop(person_id, None)
                self._cancels.pop(state.id, None)
                raise
        if _on_screen(person_id):
            livefeed.run_changed()                # outside self._lock: the feed reads the registry under its own lock
        self._maybe_prune()
        return state

    _pruned_at = 0.0

    def _maybe_prune(self) -> None:
        """Long-lived servers: drop old conversation text at most once an hour, not only at boot."""
        if time.monotonic() - RunManager._pruned_at > 3600:
            RunManager._pruned_at = time.monotonic()
            try:
                prune_events()
                from app.platform.cache import prune_pairs
                prune_pairs()
            except Exception:
                log.exception("prune failed")

    def _work(self, state: RunState, k: int, with_nova: bool) -> None:
        from app.platform import pipeline            # late import: pipeline imports this module for the run log
        over = threading.Event()
        threading.Thread(target=self._watchdog, args=(state, over), daemon=True, name=state.id + "-watch").start()
        status = "done"
        try:
            pipeline.run(state.person_id, emit=state.emit, k=k, with_nova=with_nova, run_id=state.id,
                         cancel=self._cancels.get(state.id))
        except Exception:                            # same shape as before: a generic error, then done closes the stream
            log.exception("run %s failed", state.id)
            status = "error"
            self._close(state, "run failed", "run failed, see the server log")
        finally:
            over.set()
            state.finish(status)
            livefeed.run_ended(state.id)
        if status == "done":                         # after done: a warm-up that cannot start never marks the run failed
            try:
                threading.Thread(target=_warm_beer, args=(state.person_id,), daemon=True,
                                 name=state.id + "-beer").start()
            except Exception:
                log.warning("beer highlights warm-up not started for %s", state.id, exc_info=True)

    def _watchdog(self, state: RunState, over: threading.Event) -> None:
        """A run never stays without `done`: if the deadline passes and nobody closed it, close it here."""
        if not over.wait(settings.run_timeout_s() + GRACE_S):
            self._close(state, "run timed out", "run timed out")
            state.finish("error")

    @staticmethod
    def _close(state: RunState, message: str, error: str) -> None:
        with state.cond:
            if state.events and state.events[-1].type == "done":
                return
            try:                                      # the row first, then the event: readers never see done before it
                end(state._db or store.db, state.id, "error", errors=1, error=error)
            except Exception:
                log.exception("run %s: could not close its row", state.id)
            state.emit(RunEvent(type="error", data={"stage": "run", "message": message}))
            state.emit(RunEvent(type="done", data={"matches": 0, "errors": 1}))

    def get(self, run_id: str) -> RunState | None:
        """Runs read back from the DB go through public_data too: rows saved by older versions may hold full verdicts."""
        with self._lock:
            if run_id in self._runs:
                return self._runs[run_id]
        rows = store.db.q("SELECT person_id, status FROM runs WHERE id=?", (run_id,))
        if not rows:
            return None
        evs = [_event(r["type"], public_data(r["type"], json.loads(r["data"])), r["at"])
               for r in store.db.q("SELECT type, data, at FROM run_events WHERE run_id=? ORDER BY seq", (run_id,))]
        state = RunState(run_id, rows[0]["person_id"], status=rows[0]["status"], events=evs, db=store.db)
        with self._lock:
            if run_id not in self._runs:
                self._remember(state)              # loads from the DB count towards MAX_REMEMBERED too
            return self._runs[run_id]

    def latest(self, person_id: str) -> RunState | None:
        """The profile's most recent run, in flight or not."""
        with self._lock:
            live = self._in_flight(person_id)
        if live:
            return live
        rows = store.db.q("SELECT id FROM runs WHERE person_id=? ORDER BY rowid DESC LIMIT 1", (person_id,))
        return self.get(rows[0]["id"]) if rows else None

    def forget(self, person_id: str) -> None:
        """Delete (D7): stop the profile's run in flight (its pipeline sees `cancel` at its next turn) and drop all its
        runs from memory. Call it after the tombstone is set, so the stopped run cannot write anything back."""
        with self._lock:
            for rid in [r for r, s in self._runs.items() if s.person_id == person_id]:
                ev = self._cancels.pop(rid, None)
                if ev:
                    ev.set()
                del self._runs[rid]
            self._active.pop(person_id, None)

    def scrub(self, person_id: str) -> int:
        """Other people's runs that name this profile (shortlist, turn, verdict, result, error): its events are emptied
        in place (same position), so a run in flight and its readers keep going without it. A shortlist loses only
        that candidate. Returns the number of runs changed. Call it before the profile's run_stages rows go."""
        needle = '"' + person_id + '"'
        rids = [r["run_id"] for r in store.db.q(
            "SELECT DISTINCT e.run_id FROM run_events e JOIN runs r ON r.id = e.run_id "
            "WHERE r.person_id <> ? AND instr(e.data, ?) > 0", (person_id, needle))]
        for rid in rids:
            state = self.get(rid)
            if state is None:
                continue
            with state.cond:
                kept: list[RunEvent] = []
                for ev in state.events:                  # same length, same positions: only the content goes
                    if needle not in json.dumps(ev.data, default=str):
                        kept.append(ev)
                    elif ev.type == "shortlist" and isinstance(ev.data.get("candidates"), list):
                        cands = [c for c in ev.data["candidates"] if needle not in json.dumps(c, default=str)]
                        kept.append(RunEvent(type=ev.type, data={**ev.data, "candidates": cands}, at=ev.at))
                    else:
                        kept.append(redacted(ev.at))
                state.events[:] = kept
                db = state._db or store.db
                db.x("DELETE FROM run_events WHERE run_id=?", (rid,))
                for seq, ev in enumerate(kept, 1):
                    db.x("INSERT INTO run_events(run_id, seq, type, data, at) VALUES(?,?,?,?,?)",
                         (rid, seq, ev.type, json.dumps(ev.data, default=str), ev.at.isoformat()))
                state.cond.notify_all()
        return len(rids)

    def attach_or_start(self, person_id: str, k: int = 5) -> RunState:
        """In flight: join it. Otherwise start one."""
        return self.start(person_id, k=k)


runs = RunManager()


# ---- run log: the rows behind GET /runs/{id} and GET /metrics -------------------------------------------------------

def begin(db: DB, run_id: str, person_id: str, k: int, with_nova: bool) -> None:
    db.x("INSERT OR IGNORE INTO runs(id, person_id, status, started_at, k, with_nova) "
         "SELECT ?,?,?,?,?,? WHERE NOT EXISTS (SELECT 1 FROM erased_ids WHERE id=?)",     # never a row for a deleted profile
         (run_id, person_id, "running", now().isoformat(), k, int(with_nova), person_id))


def candidates(db: DB, run_id: str, n: int) -> None:
    db.x("UPDATE runs SET candidates=? WHERE id=?", (n, run_id))


CACHED = "cache"          # value of run_stages.model for a stage answered from the pair cache (no schema change)


def stage(db: DB, run_id: str, name: str, duration_ms: int, with_id: str | None = None, model: str = "",
          input_tokens: int = 0, output_tokens: int = 0, ok: bool = True, error: str | None = None) -> None:
    """One row per call to a part. `error` is the exception class name, never its text."""
    db.x("INSERT INTO run_stages(run_id, stage, with_id, duration_ms, model, input_tokens, output_tokens, ok, error) "
         "SELECT ?,?,?,?,?,?,?,?,? WHERE EXISTS (SELECT 1 FROM runs WHERE id=? AND status='running')"   # none after end()
         " AND NOT EXISTS (SELECT 1 FROM erased_ids WHERE id=?)",                                # nor about a deleted profile
         (run_id, name, with_id, duration_ms, model or "", input_tokens, output_tokens, int(ok), error, run_id, with_id))
    log.info(json.dumps({"run": run_id, "stage": name, "with": with_id, "ms": duration_ms, "model": model,
                         "in": input_tokens, "out": output_tokens, "ok": ok, "error": error}))


def end(db: DB, run_id: str, status: str, conversations: int = 0, errors: int = 0, matches: int = 0,
        error: str | None = None) -> None:
    t = db.q("SELECT COALESCE(SUM(input_tokens),0) AS i, COALESCE(SUM(output_tokens),0) AS o FROM run_stages WHERE run_id=?", (run_id,))[0]
    started = db.q("SELECT started_at FROM runs WHERE id=?", (run_id,))
    stamp = now()
    dur = int((stamp - datetime.fromisoformat(started[0]["started_at"])).total_seconds() * 1000) if started else None
    db.x("UPDATE runs SET status=?, finished_at=?, duration_ms=?, conversations=?, errors=?, matches=?, "
         "input_tokens=?, output_tokens=?, error=? WHERE id=? AND status='running'",
         (status, stamp.isoformat(), dur, conversations, errors, matches, t["i"], t["o"], error, run_id))


def recover() -> int:
    """On boot: runs that were in flight when the process died can never finish. Close them so readers do not hang."""
    rows = store.db.q("SELECT id FROM runs WHERE status='running'")
    for r in rows:
        last = store.db.q("SELECT seq, type FROM run_events WHERE run_id=? ORDER BY seq DESC LIMIT 1", (r["id"],))
        if last and last[0]["type"] == "done":                 # it did finish; only the row was not closed
            store.db.x("UPDATE runs SET status='done', finished_at=COALESCE(finished_at, ?) WHERE id=?",
                       (now().isoformat(), r["id"]))
            continue
        n = last[0]["seq"] if last else 0
        closing = (("error", {"stage": "run", "message": "interrupted by a restart"}), ("done", {"matches": 0, "errors": 1}))
        for i, (type_, data) in enumerate(closing, 1):
            store.db.x("INSERT OR REPLACE INTO run_events(run_id, seq, type, data, at) VALUES(?,?,?,?,?)",
                       (r["id"], n + i, type_, json.dumps(data), now().isoformat()))
        store.db.x("UPDATE runs SET status='error', error='interrupted by a restart', finished_at=? WHERE id=?",
                   (now().isoformat(), r["id"]))
    return len(rows)


def prune_events(ttl_hours: float | None = None) -> int:
    """Delete the event log (it holds conversation text) of runs older than RUN_EVENTS_TTL_H. Returns rows deleted."""
    hours = settings.run_events_ttl_h() if ttl_hours is None else ttl_hours
    cutoff = (now() - timedelta(hours=hours)).isoformat()
    return store.db.x("DELETE FROM run_events WHERE run_id IN (SELECT id FROM runs WHERE COALESCE(finished_at, started_at) < ?) "
                      "OR run_id NOT IN (SELECT id FROM runs)", (cutoff,))


def _stage_summary(rows) -> dict:
    out: dict[str, dict] = {}
    for name in STAGES:
        rs = [r for r in rows if r["stage"] == name]
        if not rs:
            continue
        out[name] = {"calls": len(rs), "errors": sum(1 for r in rs if not r["ok"]),
                     "total_ms": sum(r["duration_ms"] for r in rs), "max_ms": max(r["duration_ms"] for r in rs),
                     "input_tokens": sum(r["input_tokens"] for r in rs), "output_tokens": sum(r["output_tokens"] for r in rs),
                     "cached": sum(1 for r in rs if r["model"] == CACHED),
                     "models": sorted({r["model"] for r in rs if r["model"] and r["model"] != CACHED})}
    return out


def _all_cached(stages) -> bool:
    """True when every converse and judge stage of the run came from the pair cache (and there is at least one)."""
    cj = [s for s in stages if s["stage"] in ("converse", "judge")]
    return bool(cj) and all(s["model"] == CACHED for s in cj)


def summary(run_id: str) -> dict | None:
    """State and numbers of one run. No names, no text, no per-person rows."""
    rows = store.db.q("SELECT * FROM runs WHERE id=?", (run_id,))
    if not rows:
        return None
    r = dict(rows[0])
    dur = r["duration_ms"]
    if dur is None and r["status"] == "running":                 # still going: time so far
        dur = int((now() - datetime.fromisoformat(r["started_at"])).total_seconds() * 1000)
    stages = store.db.q("SELECT stage, duration_ms, model, input_tokens, output_tokens, ok FROM run_stages WHERE run_id=?", (run_id,))
    return {"run_id": r["id"], "status": r["status"], "started_at": r["started_at"],
            "finished_at": r["finished_at"], "duration_ms": dur, "candidates": r["candidates"],
            "conversations": r["conversations"], "matches": r["matches"], "errors": r["errors"],
            "input_tokens": sum(s["input_tokens"] for s in stages), "output_tokens": sum(s["output_tokens"] for s in stages),
            "models": sorted({s["model"] for s in stages if s["model"] and s["model"] != CACHED}),
            "cached": _all_cached(stages),
            "stages": _stage_summary(stages)}


def _pct(xs: list[int], p: float) -> int | None:
    xs = sorted(x for x in xs if x is not None)
    return xs[min(len(xs) - 1, int(round(p * (len(xs) - 1))))] if xs else None


def metrics() -> dict:
    rs = store.db.q("SELECT status, duration_ms, errors FROM runs")
    done = [r["duration_ms"] for r in rs if r["status"] == "done"]
    by_stage: dict[str, dict] = {}
    for s in store.db.q("SELECT stage, duration_ms, ok FROM run_stages"):
        b = by_stage.setdefault(s["stage"], {"count": 0, "errors": 0, "_ms": []})
        b["count"] += 1
        b["errors"] += 0 if s["ok"] else 1
        b["_ms"].append(s["duration_ms"])
    for b in by_stage.values():
        ms = b.pop("_ms")
        b["p50_ms"], b["p95_ms"] = _pct(ms, 0.5), _pct(ms, 0.95)
    tok = store.db.q("SELECT COALESCE(SUM(input_tokens),0) AS i, COALESCE(SUM(output_tokens),0) AS o FROM run_stages")[0]
    return {"runs": {"total": len(rs), **{st: sum(r["status"] == st for r in rs) for st in ("running", "done", "error")}},
            "run_duration_ms": {"p50": _pct(done, 0.5), "p95": _pct(done, 0.95)},
            "errors": sum(r["errors"] or 0 for r in rs),
            "tokens": {"input": tok["i"], "output": tok["o"]}, "by_stage": by_stage}
