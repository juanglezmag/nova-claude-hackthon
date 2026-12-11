"""Part 4. Token accounting without touching the contract. Parts 2 and 3 may call usage.record(...) right after each
Claude call (one line). The pipeline opens a stage around every part call and reads what was recorded in that thread."""
from __future__ import annotations

import contextvars
from contextlib import contextmanager
from dataclasses import dataclass


@dataclass
class Tally:
    model: str = ""
    input_tokens: int = 0
    output_tokens: int = 0
    calls: int = 0


_current: contextvars.ContextVar[Tally | None] = contextvars.ContextVar("usage_tally", default=None)


def record(model: str, input_tokens: int, output_tokens: int) -> None:
    """Safe to call anywhere, any time: does nothing outside a pipeline stage and never raises."""
    try:
        t = _current.get()
        if t is not None:
            t.model, t.calls = model or t.model, t.calls + 1
            t.input_tokens += int(input_tokens or 0)
            t.output_tokens += int(output_tokens or 0)
    except Exception:
        pass


@contextmanager
def stage():
    t = Tally()
    token = _current.set(t)
    try:
        yield t
    finally:
        _current.reset(token)
