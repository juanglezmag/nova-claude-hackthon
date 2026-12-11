"""Part 4. Runs started by POST /profiles/{id}/runs and streamed by GET /runs/{run_id}/stream.

Every event is kept, so a client that connects late (or reconnects) replays the run from the start.
"""
from __future__ import annotations

import threading
import uuid
from collections.abc import Iterator
from typing import Callable

from app.contracts import RunEvent


class Run:
    def __init__(self, person_id: str) -> None:
        self.id = uuid.uuid4().hex
        self.person_id = person_id
        self.events: list[RunEvent] = []
        self.finished = False
        self._cond = threading.Condition()

    def emit(self, ev: RunEvent) -> None:
        with self._cond:
            self.events.append(ev)
            self._cond.notify_all()

    def finish(self) -> None:
        with self._cond:
            self.finished = True
            self._cond.notify_all()

    def follow(self) -> Iterator[RunEvent]:
        """All events so far, then new ones as they arrive, until the run finishes."""
        i = 0
        while True:
            with self._cond:
                self._cond.wait_for(lambda: i < len(self.events) or self.finished)
                batch, done = self.events[i:], self.finished
            yield from batch
            i += len(batch)
            if done and i >= len(self.events):
                return


runs: dict[str, Run] = {}


def start(person_id: str, work: Callable[[Callable[[RunEvent], None]], object]) -> Run:
    """Run work(emit) in a background thread. Errors become an `error` event."""
    run = Run(person_id)
    runs[run.id] = run

    def target() -> None:
        try:
            work(run.emit)
        except Exception as e:  # surface errors to the client
            run.emit(RunEvent(type="error", data={"message": str(e)}))
        finally:
            run.finish()

    threading.Thread(target=target, daemon=True).start()
    return run
