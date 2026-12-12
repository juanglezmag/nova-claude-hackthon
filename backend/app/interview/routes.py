"""Interview API: text turns, voice session, worker transcript, finish and confirm. Not included in main.py (Part 4): from app.interview.routes import router; app.include_router(router)."""
from __future__ import annotations

import logging
import os
import secrets
import threading
import time
import uuid
from typing import Literal

from fastapi import APIRouter, Header, HTTPException, Response
from pydantic import BaseModel, Field

from app.interview import script, voice
from app.interview.card import InterviewCard, agent_view, validate_card
from app.interview.writer import Interview, render, user_turns, write_card
from app.matching import vault
from app.matching.claude_client import HAIKU, LLMError, ask
from app.platform import auth
from app.platform.store import store

log = logging.getLogger(__name__)
router = APIRouter(prefix="/interviews")

MAX_TEXT = 4000
NO_VAULT_SOURCES = ("simulated", "nova")  # these people never get a vault entry

MAX_USER_TURNS = 2 * len(script.REQUIRED) + 6
MAX_AGENT_TURNS = 2 * MAX_USER_TURNS  # voice: greeting, one or two segments per answer, closing
MAX_ITEMS, MAX_ITEM_TEXT, MAX_MARKERS, MAX_MARKER = 40, 500, 10, 80

_lock = threading.RLock()
_write_lock = threading.Lock()
_interviews: dict[str, Interview] = {}
_voice_started: set[str] = set()  # interviews whose agent was already dispatched (in-process)
_loaded = False


class NextQuestion(BaseModel):
    question: str


class Start(BaseModel):
    person_id: str = Field(max_length=100)
    language: Literal["es", "en"] = "es"


class Turn(BaseModel):
    text: str = Field(max_length=MAX_TEXT)


class Transcript(BaseModel):
    role: Literal["agent", "user"]
    text: str = Field(max_length=MAX_TEXT)


def _reset() -> None:
    """Test hook: forget in-memory interviews (the snapshot is reloaded lazily)."""
    global _loaded
    with _lock:
        _interviews.clear()
        _voice_started.clear()
        _loaded = False


def _ensure() -> None:
    global _loaded
    with _lock:
        if _loaded:
            return
        _loaded = True
        data = vault.load_section("interviews")
        if not isinstance(data, dict):
            return
        for iid, raw in data.items():
            try:
                _interviews.setdefault(iid, Interview.model_validate(raw))
            except Exception as exc:
                log.warning("skipping unreadable stored interview (%s)", type(exc).__name__)


def _persist() -> None:
    """Best-effort: a failed write is logged without path or content; memory stays authoritative."""
    with _write_lock:  # snapshot and write in the same order, so a stale snapshot never lands last
        with _lock:
            data = {iid: iv.model_dump(mode="json") for iid, iv in _interviews.items()}
        try:
            vault.save_section("interviews", data)
        except Exception as exc:
            log.warning("interviews snapshot not written (%s)", type(exc).__name__)


def language_of(pid: str) -> str | None:
    """The language ("es" or "en") of the person's latest interview, or None if they never started one (#287: the
    brief follows the profile's language)."""
    _ensure()
    with _lock:
        mine = [iv for iv in _interviews.values() if iv.person_id == pid]
    return max(mine, key=lambda iv: iv.started_at).language if mine else None


def forget(pid: str) -> None:
    """Drop every interview of `pid` from memory and from the snapshot (profile delete, #143).
    Loads the snapshot first, so a later lazy load cannot bring the deleted interviews back."""
    _ensure()
    with _lock:
        for iid in [k for k, v in _interviews.items() if v.person_id == pid]:
            del _interviews[iid]
            _voice_started.discard(iid)
    _persist()


def _get(iid: str, token: str | None) -> Interview:
    _ensure()
    with _lock:
        iv = _interviews.get(iid)
    if iv is None:
        raise HTTPException(404, "unknown interview")
    if not auth.is_owner(iv.person_id, token):
        raise HTTPException(403, "edit token missing or wrong")
    return iv


@router.post("")
def start(body: Start, x_edit_token: str | None = Header(None)):
    if not auth.is_owner(body.person_id, x_edit_token):
        raise HTTPException(403, "edit token missing or wrong")
    person = store.people.get(body.person_id)
    if person is None or person.source in NO_VAULT_SOURCES:
        raise HTTPException(422, "interviews are not available for this person")
    _ensure()
    question = f"{script.OPENING[body.language]} {_topic_question(0, body.language)}"
    iv = Interview(id=uuid.uuid4().hex, person_id=body.person_id, language=body.language,
                   started_at=time.time(), turns=[("agent", question)])
    with _lock:
        for old_id in [k for k, v in _interviews.items() if v.person_id == body.person_id]:
            del _interviews[old_id]  # one open interview per person
            _voice_started.discard(old_id)
        _interviews[iv.id] = iv
    _persist()
    return {"interview_id": iv.id, "question": question}


def _topic_question(n: int, lang: str) -> str:
    """Scripted question for the n-th required topic, or the closing line when all were asked."""
    required = [t for t in script.TOPICS if t.id in script.REQUIRED]
    return required[n].question[lang] if n < len(required) else script.CLOSING[lang]


MAX_REACTION = 160


def _next_question(n_user: int, lang: str, transcript: str) -> str:
    """#267 F6: the code owns the topic order. One non-empty answer covers a topic, so the n-th answer leads to topic
    n+1 and no topic is asked twice in a row (Haiku used to pick the question and asked the timeline 4 times). Haiku
    only writes a short reaction; one that asks something or runs long is dropped, and so is a failed call."""
    scripted = _topic_question(n_user, lang)
    if n_user >= len(script.REQUIRED):
        return scripted  # closing line: no model call
    try:
        reaction = " ".join(ask(HAIKU, script.reaction_prompt(lang), transcript, NextQuestion, max_tokens=200)
                            .question.split())
    except LLMError:
        reaction = ""
    if "?" in reaction or "¿" in reaction or len(reaction) > MAX_REACTION:
        reaction = ""
    return f"{reaction} {scripted}" if reaction else scripted


def _answered(iv: Interview) -> int:
    return sum(1 for t in user_turns(iv) if t.strip())


def _closed(iv: Interview) -> bool:
    """The text interview already sent its closing line (#321): it is over for turns."""
    closing = script.CLOSING[iv.language]
    return any(role == "agent" and text == closing for role, text in iv.turns)


@router.post("/{iid}/turns")
def turns(iid: str, body: Turn, x_edit_token: str | None = Header(None)):
    """`ended` is true once the closing line is the answer: the web then hides the answer box and shows the review.
    A turn after that (or past MAX_USER_TURNS) stores nothing, calls no model and returns the same closed state, so
    the closing line is never appended twice."""
    iv = _get(iid, x_edit_token)
    if not body.text.strip():
        raise HTTPException(422, "text must not be blank")
    with _lock:
        if _interviews.get(iid) is not iv:  # replaced by a newer start while we were reading
            raise HTTPException(404, "unknown interview")
        if _closed(iv) or _answered(iv) >= MAX_USER_TURNS:  # bound cost and storage: no model, nothing stored
            return {"question": script.CLOSING[iv.language], "can_end": True, "ended": True}
        iv.turns.append(("user", body.text))
        n_user = _answered(iv)
        transcript = render(iv)
    question = _next_question(n_user, iv.language, transcript)
    with _lock:
        iv.turns.append(("agent", question))
    _persist()
    ended = question == script.CLOSING[iv.language]
    return {"question": question, "can_end": ended or script.can_end(iv.started_at, time.time(), n_user),
            "ended": ended}


@router.post("/{iid}/transcript", status_code=204)
def transcript(iid: str, body: Transcript, x_worker_token: str | None = Header(None)):
    expected = os.getenv("WORKER_TOKEN")
    if not (expected and x_worker_token and secrets.compare_digest(expected.encode(), x_worker_token.encode())):
        raise HTTPException(401, "worker token missing or wrong")
    _ensure()
    with _lock:
        iv = _interviews.get(iid)
        if iv is None:
            raise HTTPException(404, "unknown interview")
        if body.role == "user" and _answered(iv) >= MAX_USER_TURNS:
            return Response(status_code=204)  # same bound as /turns: ignore, do not fail the worker
        if body.role == "agent" and sum(1 for role, _ in iv.turns if role == "agent") >= MAX_AGENT_TURNS:
            return Response(status_code=204)  # bound storage on the agent side too
        iv.turns.append((body.role, body.text))
    _persist()
    return Response(status_code=204)


@router.post("/{iid}/voice")
def start_voice(iid: str, x_edit_token: str | None = Header(None)):
    iv = _get(iid, x_edit_token)
    with _lock:  # claim the dispatch: a second call (reload, retry) only gets a fresh token for the same room
        if _interviews.get(iid) is not iv:
            raise HTTPException(404, "unknown interview")
        first = iid not in _voice_started
        _voice_started.add(iid)
    try:
        return voice.create_voice_session(iid, iv.language, f"person-{iv.person_id}", dispatch=first,
                                         started_at=iv.started_at)
    except voice.VoiceUnavailable as exc:
        if first:
            with _lock:
                _voice_started.discard(iid)
        raise HTTPException(503, str(exc)) from None


@router.post("/{iid}/finish")
def finish(iid: str, x_edit_token: str | None = Header(None)) -> InterviewCard:
    iv = _get(iid, x_edit_token)
    with _lock:
        snap = iv.model_copy(deep=True)
    try:
        return write_card(snap)
    except LLMError:
        raise HTTPException(503, "card writer unavailable, try again")


def _check_bounds(card: InterviewCard) -> None:
    if len(card.items) > MAX_ITEMS or len(card.headline) > MAX_ITEM_TEXT:
        raise HTTPException(422, "card too large")
    for i in card.items:
        if len(i.text) > MAX_ITEM_TEXT or len(i.markers) > MAX_MARKERS or any(len(m) > MAX_MARKER for m in i.markers):
            raise HTTPException(422, "card item too large")


def prepare_confirm(iid: str, token: str | None, card: InterviewCard) -> Interview:
    """Every check confirm runs (owner, interview still open, card owner, bounds), with the same HTTP errors and no
    writes: Part 4 calls it before building the agent card, so a failure there leaves the interview untouched (#153)."""
    iv = _get(iid, token)
    if card.person_id != iv.person_id:
        raise HTTPException(422, "card belongs to another person")
    _check_bounds(card)
    return iv


@router.post("/{iid}/confirm")
def confirm(iid: str, card: InterviewCard, x_edit_token: str | None = Header(None)):
    iv = prepare_confirm(iid, x_edit_token, card)
    with _lock:
        turns_ = user_turns(iv)
    card = validate_card(card, turns_)
    existing = vault.get(iv.person_id)
    if card.items or existing is None:
        # Never the headline: it is model-written and could carry a secret marker (the leak filter skips public text).
        public_text = existing.public_text if existing and existing.public_text else \
            ". ".join(i.text for i in card.items if i.tier == "public")
        vault.put_card(card, public_text, None)
    # else: an empty card must not wipe an existing entry
    with _lock:
        _interviews.pop(iid, None)  # transcripts hold secrets: purge once the card is stored
    _persist()
    shown = agent_view(card)
    brief = lambda i: {"id": i.id, "category": i.category, "text": i.text}  # noqa: E731
    return {"public": [brief(i) for i in shown if i.tier == "public"],
            "ask": [brief(i) for i in shown if i.tier == "ask"]}
