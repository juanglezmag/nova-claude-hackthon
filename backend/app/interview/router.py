"""Text interview API. Not included in main.py (Part 4): app.include_router(interview.router)."""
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

from app.interview import script
from app.interview.card import InterviewCard, agent_view, public_view, validate_card
from app.interview.writer import Interview, render, user_turns, write_card
from app.matching import vault
from app.matching.claude_client import HAIKU, LLMError, ask
from app.platform.store import store

log = logging.getLogger(__name__)
router = APIRouter(prefix="/interviews")

MAX_TEXT = 4000
NO_VAULT_SOURCES = ("simulated", "nova")  # these people never get a vault entry

_lock = threading.RLock()
_interviews: dict[str, Interview] = {}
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
    with _lock:
        data = {iid: iv.model_dump(mode="json") for iid, iv in _interviews.items()}
        try:
            vault.save_section("interviews", data)
        except Exception as exc:
            log.warning("interviews snapshot not written (%s)", type(exc).__name__)


def _owner(pid: str, token: str | None) -> bool:
    saved = store.edit_tokens.get(pid)
    return bool(saved and token and secrets.compare_digest(saved.encode(), token.encode()))


def _get(iid: str, token: str | None) -> Interview:
    _ensure()
    with _lock:
        iv = _interviews.get(iid)
    if iv is None:
        raise HTTPException(404, "unknown interview")
    if not _owner(iv.person_id, token):
        raise HTTPException(403, "edit token missing or wrong")
    return iv


@router.post("")
def start(body: Start, x_edit_token: str | None = Header(None)):
    if not _owner(body.person_id, x_edit_token):
        raise HTTPException(403, "edit token missing or wrong")
    person = store.people.get(body.person_id)
    if person is None or person.source in NO_VAULT_SOURCES:
        raise HTTPException(422, "interviews are not available for this person")
    _ensure()
    question = f"{script.OPENING[body.language]} {_topic_question(0, body.language)}"
    iv = Interview(id=uuid.uuid4().hex, person_id=body.person_id, language=body.language,
                   started_at=time.time(), turns=[("agent", question)])
    with _lock:
        _interviews[iv.id] = iv
    _persist()
    return {"interview_id": iv.id, "question": question}


def _topic_question(n: int, lang: str) -> str:
    """Scripted question for the n-th required topic, or the closing line when all were asked."""
    required = [t for t in script.TOPICS if t.id in script.REQUIRED]
    return required[n].question[lang] if n < len(required) else script.CLOSING[lang]


@router.post("/{iid}/turns")
def turns(iid: str, body: Turn, x_edit_token: str | None = Header(None)):
    iv = _get(iid, x_edit_token)
    with _lock:
        iv.turns.append(("user", body.text))
        n_user = len(user_turns(iv))
        transcript = render(iv)
    try:
        question = ask(HAIKU, script.script_prompt(iv.language), transcript, NextQuestion, max_tokens=500).question.strip()
        if not question:
            raise LLMError("empty question")
    except LLMError:
        question = _topic_question(n_user, iv.language)
    with _lock:
        iv.turns.append(("agent", question))
    _persist()
    return {"question": question, "can_end": script.can_end(iv.started_at, time.time(), n_user)}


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
        iv.turns.append((body.role, body.text))
    _persist()
    return Response(status_code=204)


@router.post("/{iid}/finish")
def finish(iid: str, x_edit_token: str | None = Header(None)) -> InterviewCard:
    iv = _get(iid, x_edit_token)
    with _lock:
        snap = iv.model_copy(deep=True)
    try:
        return write_card(snap)
    except LLMError:
        return InterviewCard(person_id=iv.person_id, language=iv.language)


@router.post("/{iid}/confirm")
def confirm(iid: str, card: InterviewCard, x_edit_token: str | None = Header(None)):
    iv = _get(iid, x_edit_token)
    if card.person_id != iv.person_id:
        raise HTTPException(422, "card belongs to another person")
    with _lock:
        turns_ = user_turns(iv)
    card = validate_card(card, turns_)
    existing = vault.get(iv.person_id)
    public_text = existing.public_text if existing and existing.public_text else \
        ". ".join([card.headline, *(i.text for i in public_view(card))]).strip(". ")
    vault.put_card(card, public_text, None)
    shown = agent_view(card)
    return {"public": [i.model_dump() for i in shown if i.tier == "public"],
            "ask": [i.model_dump() for i in shown if i.tier == "ask"]}
