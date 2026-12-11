"""Part 4. HTTP API. Run: uvicorn app.main:app --reload"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import queue
import secrets
import threading
import uuid

from fastapi import FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel

from app import agents, interview, people
from app.contracts import DEFAULT_EVENT, RunEvent
from app.platform import intros, parts, pipeline
from app.platform.store import store

logger = logging.getLogger(__name__)
app = FastAPI(title="Agent networking API")
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("ALLOWED_ORIGINS", "*").split(","), allow_methods=["*"], allow_headers=["*"])
parts.apply_mocks()      # MOCK_PARTS, before anything calls a part


def _seed_in_background() -> None:
    try:
        pipeline.seed()
    except Exception:
        logger.exception("background seed failed")


BACKGROUND_SEED = os.getenv("SEED_MODE", "sync").strip().lower() == "background"
if BACKGROUND_SEED:                 # the port opens at once; /ready says when the seed is done
    pipeline.seed_state["status"] = "running"
    threading.Thread(target=_seed_in_background, daemon=True, name="seed").start()
else:
    pipeline.seed()


@app.get("/health")
def health():
    return {"ok": True, "event": DEFAULT_EVENT.id, "people": len(store.people), "mock_parts": parts.active()}


@app.get("/ready")
def ready():
    st = pipeline.seed_state
    body = {"status": st["status"], "db": "memory" if store.db.path == ":memory:" else "file",
            "people": len(store.people), "cards": len(store.cards), "cards_built": st["cards_built"],
            "cards_reused": st["cards_reused"], "errors": len(st["errors"])}
    return JSONResponse(body, status_code=200 if st["status"] == "done" else 503)


@app.get("/event")
def event():
    return DEFAULT_EVENT


@app.get("/event/attendees")
def attendees():
    return [{"id": p.id, "name": p.display_name, "headline": p.headline, "city": p.city, "source": p.source} for p in store.people.values()]


MAX_UPLOAD = 10 * 1024 * 1024
LIMITS = {"name": 100, "interests": 1000, "offers": 1000, "cv_text": 20000}


def _public_card(card) -> dict:
    return card.model_dump(include={"person_id", "summary", "wants", "offers", "style"})


def _read_upload(f: UploadFile) -> bytes:
    data = f.file.read(MAX_UPLOAD + 1)
    if len(data) > MAX_UPLOAD:
        raise HTTPException(413, "file too large (10 MB max)")
    return data


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _owner(pid: str, token: str | None) -> bool:
    saved = store.edit_tokens.get(pid)                     # only the hash is stored
    return bool(saved and token and secrets.compare_digest(saved, _token_hash(token)))


@app.post("/profiles")
def create_profile(name: str = Form(...), interests: str = Form(""), offers: str = Form(""),
                   cv_text: str = Form(""), cv: UploadFile | None = File(None)):
    if not name.strip():
        raise HTTPException(422, "name is required")
    for k, v in (("name", name), ("interests", interests), ("offers", offers), ("cv_text", cv_text)):
        if len(v) > LIMITS[k]:
            raise HTTPException(422, f"{k} too long (max {LIMITS[k]} characters)")
    if cv:
        data = _read_upload(cv)
        try:
            text = people.parse_cv(data)[:LIMITS["cv_text"]]
        except Exception:
            logger.exception("parse_cv failed")
            raise HTTPException(422, "could not read the CV")
    else:
        text = cv_text
    pid = "L" + uuid.uuid4().hex[:8]
    split = lambda s: [x.strip() for x in s.split(",") if x.strip()]
    p = people.person_from_upload(pid, name.strip(), text, split(interests), split(offers))
    try:
        card_ = agents.build_card(p)
    except Exception:
        logger.exception("build_card failed for %s", pid)
        raise HTTPException(502, "could not build the profile, try again")
    store.people[pid] = p
    store.cards[pid] = card_
    token = secrets.token_urlsafe(16)
    store.edit_tokens[pid] = _token_hash(token)
    return {"profile_id": pid, "edit_token": token, "card": card_}


@app.post("/profiles/{pid}/intro")
def add_intro(pid: str, media: UploadFile = File(...), x_edit_token: str | None = Header(None)):
    """Video or audio intro. Updates the person and rebuilds the agent card. Owner only."""
    p0 = store.people.get(pid)
    if p0 is None or p0.source != "live":
        raise HTTPException(404)
    if not _owner(pid, x_edit_token):
        raise HTTPException(403, "edit token missing or wrong")
    data = _read_upload(media)
    try:
        r = interview.intro_from_media(data, media.content_type or "")
    except Exception:
        logger.exception("intro_from_media failed for %s", pid)
        raise HTTPException(422, "could not read the recording")
    update = {k: v for k, v in (("intro_transcript", r.transcript), ("intro_style", r.style)) if v and v.strip()}
    p = p0.model_copy(update=update)
    try:
        card_ = agents.build_card(p)
    except Exception:
        logger.exception("build_card failed for %s", pid)
        raise HTTPException(502, "could not update the profile, try again")
    store.people[pid] = p
    store.cards[pid] = card_
    return {"intro": r, "card": card_}


@app.get("/profiles/{pid}/card")
def card(pid: str, x_edit_token: str | None = Header(None)):
    """Full card only for the owner (edit token). Everyone else gets the public fields."""
    if pid not in store.cards:
        raise HTTPException(404)
    c = store.cards[pid]
    if _owner(pid, x_edit_token):
        return c
    return _public_card(c)


@app.get("/profiles/{pid}/run")
def run_stream(pid: str):
    """Server-sent events: shortlist, turn, verdict, result, done."""
    if pipeline.seed_state["status"] not in ("done", "error") and BACKGROUND_SEED:
        raise HTTPException(503, "warming up")
    if pid not in store.cards:
        raise HTTPException(404)
    q: queue.Queue = queue.Queue()
    try:
        heartbeat = float(os.getenv("SSE_HEARTBEAT_SECONDS", "15"))
    except ValueError:
        heartbeat = 15.0
    if not heartbeat > 0 or heartbeat == float("inf"):
        heartbeat = 15.0
    cancel = threading.Event()

    def work():
        try:
            pipeline.run(pid, emit=q.put, cancel=cancel)
        except Exception:
            logger.exception("run failed for %s", pid)
            q.put(RunEvent(type="error", data={"stage": "run", "message": "run failed"}))
            q.put(RunEvent(type="done", data={"matches": 0, "errors": 1}))
        q.put(None)

    threading.Thread(target=work, daemon=True).start()

    def gen():
        try:
            while True:
                try:
                    ev = q.get(timeout=heartbeat)
                except queue.Empty:
                    yield ": ping\n\n"
                    continue
                if ev is None:
                    break
                yield f"event: {ev.type}\ndata: {json.dumps(ev.data, default=str)}\n\n"
        finally:
            cancel.set()

    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.get("/profiles/{pid}/matches")
def matches(pid: str):
    return store.results.get(pid, [])


@app.get("/conversations/{cid}")
def conversation(cid: str):
    if cid not in store.conversations:
        raise HTTPException(404)
    return store.conversations[cid]


class ByBody(BaseModel):
    by: str


def _row(i: intros.Intro, pid: str) -> dict:
    """Intro as seen by pid. Never exposes more than that side may know."""
    other = i.to_id if i.from_id == pid else i.from_id
    p = store.people.get(other)
    sent = i.from_id == pid
    row = {"id": i.id, "other_id": other, "other_name": p.display_name if p else other,
           "direction": "sent" if sent else "received", "status": i.status,
           "created_at": i.created_at, "decided_at": i.decided_at}
    if i.status == "accepted":
        row.update(match_id=i.match_id, headline=p.headline if p else None, score=i.score)
        if pid == i.a_id:
            row["first_question"] = i.first_question
    elif sent and i.status == "requested":
        row["match_id"] = i.match_id
    return row


def _intro_call(fn, key: str, body: ByBody):
    try:
        return _row(fn(key, body.by), body.by)
    except intros.IntroError as e:
        raise HTTPException(e.http_status, detail={"code": e.code, "message": e.message})


@app.post("/matches/{mid}/request")
def request_intro(mid: str, body: ByBody):
    return _intro_call(intros.request, mid, body)


@app.post("/intros/{iid}/accept")
def accept_intro(iid: str, body: ByBody):
    return _intro_call(intros.accept, iid, body)


@app.post("/intros/{iid}/decline")
def decline_intro(iid: str, body: ByBody):
    return _intro_call(intros.decline, iid, body)


@app.get("/profiles/{pid}/intros")
def profile_intros(pid: str):
    return [_row(i, pid) for i in intros.for_person(pid)]
