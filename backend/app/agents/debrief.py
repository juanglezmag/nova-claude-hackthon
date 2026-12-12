"""Part 2. Post-call debrief: after a conversation, each agent tells its own human, honestly, what the call was worth.

`debrief(conv, card)` is one Claude call (structured output) for one side. It reads only the transcript and that side's
public card fields plus its `ask` tier; never `private_goal`, never `dealbreakers`. Card and transcript go in as JSON
inside <my_card> and <transcript> tags and the prompt treats them as data; the card first goes through
card_guard.as_data.

`run_for(conv, a, b)` runs both sides in parallel with a total cap, behind env PART2_DEBRIEF (off unless "1"). A side
that fails or times out is skipped. The result is also kept in a small in-process store (`for_conversation`,
`last_usage`) as a fallback until `Conversation.debrief` (PR #78) is in main. It is not stored when a side is erased
(tombstone) or the tombstone cannot be read; `run_for` still returns it.

Logs carry model, tokens, seconds and counts only; never card or transcript text.
"""
from __future__ import annotations

import json
import logging
import os
import re
import threading
import time
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor, wait
from pathlib import Path

from pydantic import BaseModel, Field, ValidationError

from app.agents.card_guard import as_data
from app.contracts import AgentCard, Conversation

log = logging.getLogger(__name__)

DEFAULT_MODEL = "claude-haiku-5-5"
MAX_TOKENS = 2048
TIMEOUT_S = 10.0            # total cap for both sides in run_for
STORE_MAX = 500             # conversations kept in the fallback store
TEXT_MAX = 500              # chars kept per free-text answer
EVIDENCE_MAX = 5
PROMPT_PATH = Path(__file__).parent / "prompts" / "debrief.v1.md"


class Debrief(BaseModel):
    """One agent's post-call assessment for its own human."""
    interest: int = Field(ge=1, le=5)
    what_my_human_gets: str
    concern: str
    would_meet: bool
    evidence_turns: list[int] = []      # 0-based indexes into conv.turns


# What the model fills. No bounds here: constrained decoding drops them, so _to_debrief applies them in code.
# The docstring below is sent to the model as the schema description.
class _Draft(BaseModel):
    """My honest private debrief for my own human: interest 1 to 5, what they get, main concern, meet or not, evidence turn indexes."""
    interest: int
    what_my_human_gets: str
    concern: str
    would_meet: bool
    evidence_turns: list[int]


class DebriefError(RuntimeError):
    """The model gave no usable debrief (API error, refusal, max_tokens, invalid output)."""


# ---- store (fallback until Conversation.debrief is in main) -----------------------------------

_lock = threading.Lock()
_store: OrderedDict[str, dict[str, dict]] = OrderedDict()
_usage: OrderedDict[str, tuple[int, int]] = OrderedDict()
_sides: OrderedDict[str, tuple[str, str]] = OrderedDict()   # conv_id -> (a_id, b_id), so forget() finds both sides


def _remember(conv_id: str, debriefs: dict[str, dict], usage: tuple[int, int], sides: tuple[str, str]) -> bool:
    """Store unless a side was deleted while the debrief ran (D7). True when stored. Never raises.

    The tombstone check and the write happen under `tombstone.lock` (write_unless_erased), so a delete that marks the
    tombstone and then calls forget() cannot slip in between them. Lock order: tombstone.lock, then _lock; nothing in
    this module takes them the other way round. If the tombstone cannot be read (import or DB error), nothing is
    stored: fail closed."""
    def write() -> None:
        with _lock:
            for d, value in ((_store, debriefs), (_usage, usage), (_sides, sides)):
                d[conv_id] = value
                d.move_to_end(conv_id)
                while len(d) > STORE_MAX:
                    d.popitem(last=False)

    try:
        from app.platform import tombstone  # its first import opens DB_PATH, which can fail outside the server
        return tombstone.write_unless_erased(sides, write)
    except Exception as exc:
        log.warning("debrief not stored: tombstone unavailable (%s)", type(exc).__name__)
        return False


def for_conversation(conv_id: str) -> dict:
    """{person_id: Debrief dict} for a conversation run through run_for, or {}."""
    with _lock:
        return {pid: dict(d) for pid, d in _store.get(conv_id, {}).items()}


def last_usage(conv_id: str) -> tuple[int, int]:
    """(input_tokens, output_tokens) summed over both debrief calls of that conversation, or (0, 0)."""
    with _lock:
        return _usage.get(conv_id, (0, 0))


def forget(pid: str) -> int:
    """Delete my profile (D7): drop every stored debrief of a conversation `pid` took part in, both sides, since the
    other side's debrief is about them. Returns how many conversations were dropped. Safe to repeat."""
    with _lock:
        gone = [cid for cid, sides in _sides.items() if pid in sides]
        gone += [cid for cid, d in _store.items() if pid in d and cid not in gone]
        for cid in gone:
            for d in (_store, _usage, _sides):
                d.pop(cid, None)
    return len(gone)


def clear() -> None:
    with _lock:
        _store.clear()
        _usage.clear()
        _sides.clear()


# ---- prompt ------------------------------------------------------------------------------------

def _model() -> str:
    return os.getenv("PART2_DEBRIEF_MODEL") or DEFAULT_MODEL


def _enabled() -> bool:
    return os.getenv("PART2_DEBRIEF", "") == "1"


def _safe_json(data) -> str:
    """JSON that cannot open or close a <my_card> or <transcript> tag: "<" there becomes the JSON escape \\u003c."""
    blob = json.dumps(data, ensure_ascii=False, indent=1)
    return re.sub(r"<(/?)(my_card|transcript)", r"\\u003c\1\2", blob, flags=re.IGNORECASE)


def _card_fields(card: AgentCard) -> dict:
    """Allowlist: public fields plus the ask tier. Never private_goal, never dealbreakers."""
    return {
        "summary": card.summary,
        "wants": list(card.wants),
        "offers": list(card.offers),
        "style": card.style,
        "ask": [str(x) for x in (getattr(card, "ask", None) or [])],
    }


def _transcript(conv: Conversation, me: str) -> list[dict]:
    return [{"turn": i, "speaker": "me" if t.speaker == me else "them", "text": t.text} for i, t in enumerate(conv.turns)]


def system_prompt() -> str:
    return PROMPT_PATH.read_text(encoding="utf-8")


def user_message(conv: Conversation, card: AgentCard) -> str:
    return (f"<my_card>\n{_safe_json(_card_fields(as_data(card)))}\n</my_card>\n\n"
            f"<transcript>\n{_safe_json(_transcript(conv, card.person_id))}\n</transcript>\n\n"
            "Write your honest debrief for your human.")


# ---- one side ----------------------------------------------------------------------------------

def _client():
    import anthropic
    return anthropic.Anthropic(timeout=20.0, max_retries=1)


def _clean(text: str) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= TEXT_MAX else text[:TEXT_MAX].rsplit(" ", 1)[0] + "..."


def _to_debrief(draft: _Draft, n_turns: int) -> Debrief:
    evidence: list[int] = []
    for i in draft.evidence_turns:
        if 0 <= i < n_turns and i not in evidence:
            evidence.append(i)
    return Debrief(interest=min(5, max(1, draft.interest)), what_my_human_gets=_clean(draft.what_my_human_gets),
                   concern=_clean(draft.concern), would_meet=draft.would_meet, evidence_turns=evidence[:EVIDENCE_MAX])


def _call(conv: Conversation, card: AgentCard, client) -> tuple[Debrief, int, int]:
    import anthropic

    if not conv.turns:
        raise DebriefError("no turns to debrief")
    client = client or _client()
    model = _model()
    started = time.monotonic()
    try:
        response = client.messages.parse(
            model=model,
            max_tokens=MAX_TOKENS,
            system=system_prompt(),
            messages=[{"role": "user", "content": user_message(conv, card)}],
            output_format=_Draft,
            output_config={"effort": "low"},
        )
    except (anthropic.AnthropicError, ValidationError) as exc:
        log.warning("debrief call failed model=%s error=%s seconds=%.2f", model, type(exc).__name__, time.monotonic() - started)
        raise DebriefError(type(exc).__name__) from exc
    usage = getattr(response, "usage", None)
    tin, tout = (getattr(usage, "input_tokens", 0) or 0), (getattr(usage, "output_tokens", 0) or 0)
    draft = response.parsed_output
    log.info("debrief model=%s stop_reason=%s input_tokens=%d output_tokens=%d seconds=%.2f",
             model, response.stop_reason, tin, tout, time.monotonic() - started)
    if response.stop_reason != "end_turn" or draft is None:
        raise DebriefError(f"no debrief (stop_reason={response.stop_reason})")
    if not isinstance(draft, _Draft):
        try:
            draft = _Draft.model_validate(draft if isinstance(draft, dict) else draft.model_dump())
        except (ValidationError, AttributeError) as exc:
            raise DebriefError("invalid debrief") from exc
    return _to_debrief(draft, len(conv.turns)), tin, tout


def debrief(conv: Conversation, card: AgentCard, client=None) -> Debrief:
    """One side's honest debrief of `conv`, from its own `card`. Raises DebriefError when the model gives none."""
    return _call(conv, card, client)[0]


# ---- both sides --------------------------------------------------------------------------------

def run_for(conv: Conversation, a: AgentCard, b: AgentCard, client=None) -> dict[str, dict]:
    """{person_id: Debrief.model_dump()} for both sides, in parallel, at most TIMEOUT_S in total.

    Off unless env PART2_DEBRIEF == "1" (returns {}). A side that fails or times out is left out. Never raises.
    """
    if not _enabled():
        return {}
    started = time.monotonic()
    if client is None:
        try:
            client = _client()
        except Exception as exc:  # no SDK or no auth: skip both sides
            log.warning("debrief skipped: no client (%s)", type(exc).__name__)
            return {}
    pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="debrief")
    futures = {pool.submit(_call, conv, card, client): card.person_id for card in (a, b)}
    done, pending = wait(futures, timeout=TIMEOUT_S)
    pool.shutdown(wait=False, cancel_futures=True)
    out: dict[str, dict] = {}
    tin = tout = failed = 0
    for fut in done:
        try:
            result, i, o = fut.result()
        except Exception as exc:
            failed += 1
            log.warning("debrief side skipped (%s)", type(exc).__name__)
            continue
        out[futures[fut]] = result.model_dump()
        tin, tout = tin + i, tout + o
    _remember(conv.id, out, (tin, tout), (conv.a_id, conv.b_id))
    log.info("debrief run done=%d failed=%d timed_out=%d input_tokens=%d output_tokens=%d seconds=%.2f",
             len(out), failed, len(pending), tin, tout, time.monotonic() - started)
    return out
