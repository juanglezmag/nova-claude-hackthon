"""Part 4. HTTP API. Run: uvicorn app.main:app --reload"""
from __future__ import annotations

import json
import logging
import os
import queue
import threading
import uuid

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from app import agents, interview, people
from app.contracts import DEFAULT_EVENT, RunEvent
from app.platform import pipeline
from app.platform.store import store

logger = logging.getLogger(__name__)
app = FastAPI(title="Agent networking API")
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("ALLOWED_ORIGINS", "*").split(","), allow_methods=["*"], allow_headers=["*"])
pipeline.seed()


@app.get("/health")
def health():
    return {"ok": True, "event": DEFAULT_EVENT.id, "people": len(store.people)}


@app.get("/event")
def event():
    return DEFAULT_EVENT


@app.get("/event/attendees")
def attendees():
    return [{"id": p.id, "name": p.display_name, "headline": p.headline, "city": p.city, "source": p.source} for p in store.people.values()]


@app.post("/profiles")
async def create_profile(name: str = Form(...), interests: str = Form(""), offers: str = Form(""),
                         cv_text: str = Form(""), cv: UploadFile | None = File(None)):
    text = people.parse_cv(await cv.read()) if cv else cv_text
    pid = "L" + uuid.uuid4().hex[:8]
    split = lambda s: [x.strip() for x in s.split(",") if x.strip()]
    p = people.person_from_upload(pid, name, text, split(interests), split(offers))
    store.people[pid] = p
    store.cards[pid] = agents.build_card(p)
    return {"profile_id": pid, "card": store.cards[pid]}


@app.post("/profiles/{pid}/intro")
async def add_intro(pid: str, media: UploadFile = File(...)):
    """Video or audio intro. Updates the person and rebuilds the agent card."""
    if pid not in store.people:
        raise HTTPException(404)
    r = interview.intro_from_media(await media.read(), media.content_type or "")
    p = store.people[pid].model_copy(update={"intro_transcript": r.transcript, "intro_style": r.style})
    store.people[pid] = p
    store.cards[pid] = agents.build_card(p)
    return {"intro": r, "card": store.cards[pid]}


@app.get("/profiles/{pid}/card")
def card(pid: str):
    if pid not in store.cards:
        raise HTTPException(404)
    return store.cards[pid]


@app.get("/profiles/{pid}/run")
def run_stream(pid: str):
    """Server-sent events: shortlist, turn, verdict, result, done."""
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
