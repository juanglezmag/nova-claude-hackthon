"""Part 4. HTTP API, section 4 of docs/build-plan.md. Run: uvicorn app.main:app --reload"""
from __future__ import annotations

import json
import os
import re
import uuid

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app import agents, interview, people
from app.contracts import DEFAULT_EVENT, AgentCard, Brief, Event, MatchResult, now
from app.platform import pipeline, runs
from app.platform.store import MAX_PENDING_REQUESTS, store

MODELS = {
    "fast": os.getenv("MODEL_FAST", "claude-haiku-5-5"),     # cards, shortlist
    "smart": os.getenv("MODEL_SMART", "claude-sonnet-5-5"),  # agents, judge
}

app = FastAPI(title="Agent networking API")
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("ALLOWED_ORIGINS", "*").split(","), allow_methods=["*"], allow_headers=["*"])
pipeline.seed()


def mock_llm() -> bool:
    return os.getenv("MOCK_LLM", "1") == "1"


def _event(slug: str) -> Event:
    if slug != DEFAULT_EVENT.id:
        raise HTTPException(404, "unknown event")
    return DEFAULT_EVENT


def _attendees() -> list:
    """People at the event. Nova profiles are not attendees and never get an agent."""
    return [p for p in store.people.values() if p.source != "nova"]


def _person(pid: str):
    if pid not in store.people:
        raise HTTPException(404, "unknown profile")
    return store.people[pid]


def _card(pid: str) -> AgentCard:
    if pid not in store.cards:
        raise HTTPException(404, "no agent for this profile")
    return store.cards[pid]


def _match(mid: str) -> MatchResult:
    if mid not in store.matches:
        raise HTTPException(404, "unknown match")
    return store.matches[mid]


EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _split(s: str) -> list[str]:
    return [x.strip() for x in s.replace("\n", ",").split(",") if x.strip()]


@app.get("/health")
def health():
    return {"ok": True, "event": DEFAULT_EVENT.id, "people": len(store.people), "models": MODELS, "mock_llm": mock_llm()}


@app.get("/events/{slug}")
def event(slug: str):
    return {**_event(slug).model_dump(), "attendee_count": len(_attendees())}


@app.get("/events/{slug}/attendees")
def attendees(slug: str):
    _event(slug)
    return [{"id": p.id, "display_name": p.display_name, "headline": p.headline, "city": p.city,
             "goals": p.interests, "source": p.source} for p in _attendees()]


@app.post("/events/{slug}/profiles")
async def create_profile(slug: str, name: str = Form(...), email: str = Form(...), consent: bool = Form(...), goals: str = Form(""),
                         offers: str = Form(""), links: str = Form(""), cv_text: str = Form(""),
                         cv: UploadFile | None = File(None)):
    """Sign-up. `email` and `consent` are required; consent must be true. Goals, offers and links are comma
    or line separated. The email is private: it is never logged nor returned by any endpoint."""
    _event(slug)
    if not consent:
        raise HTTPException(400, "consent is required to join")
    email = email.strip()
    if not EMAIL_RE.match(email):
        raise HTTPException(422, "invalid email")
    text = people.parse_cv(await cv.read()) if cv else cv_text
    pid = "L" + uuid.uuid4().hex[:8]
    p = people.person_from_upload(pid, name, text, _split(goals), _split(offers))
    p = p.model_copy(update={"consent_at": now(), "email": email, "extra": {**p.extra, "links": _split(links)}})
    store.people[pid] = p
    store.cards[pid] = agents.build_card(p)
    return {"profile_id": pid, "agent": store.cards[pid]}


@app.post("/profiles/{pid}/intro")
async def add_intro(pid: str, media: UploadFile = File(...)):
    """Video or audio intro. Updates the person and rebuilds the agent card."""
    _card(pid)
    r = interview.intro_from_media(await media.read(), media.content_type or "")
    p = _person(pid).model_copy(update={"intro_transcript": r.transcript, "intro_style": r.style})
    store.people[pid] = p
    store.cards[pid] = agents.build_card(p)
    return {"intro": r, "agent": store.cards[pid]}


@app.get("/profiles/{pid}/agent")
def get_agent(pid: str):
    return _card(pid)


class AgentPatch(BaseModel):
    summary: str | None = None
    wants: list[str] | None = None
    offers: list[str] | None = None
    style: str | None = None
    private_goal: str | None = None
    dealbreakers: list[str] | None = None


@app.patch("/profiles/{pid}/agent")
def patch_agent(pid: str, patch: AgentPatch):
    store.cards[pid] = _card(pid).model_copy(update=patch.model_dump(exclude_none=True))
    return store.cards[pid]


@app.post("/profiles/{pid}/runs")
def start_run(pid: str):
    _card(pid)
    run = runs.start(pid, lambda emit: pipeline.run(pid, emit=emit))
    return {"run_id": run.id}


@app.get("/runs/{run_id}/stream")
def run_stream(run_id: str):
    """Server-sent events: shortlist, turn, verdict, result, brief, done (or error). Replays from the start."""
    if run_id not in runs.runs:
        raise HTTPException(404, "unknown run")
    run = runs.runs[run_id]

    def gen():
        for ev in run.follow():
            yield f"event: {ev.type}\ndata: {json.dumps(ev.data, default=str)}\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream")


@app.get("/profiles/{pid}/brief", response_model=Brief)
def brief(pid: str):
    _person(pid)
    if pid not in store.briefs:
        raise HTTPException(404, "no brief yet: start a run")
    return store.briefs[pid]


@app.get("/conversations/{cid}")
def conversation(cid: str):
    if cid not in store.conversations:
        raise HTTPException(404, "unknown conversation")
    return store.conversations[cid]


@app.post("/matches/{mid}/request")
def request_match(mid: str):
    """A asks to meet B. Refused with 409 if B already has the maximum of pending requests."""
    m = _match(mid)
    if m.status != "proposed":
        raise HTTPException(409, f"match is {m.status}")
    if store.pending_requests_for(m.b_id) >= MAX_PENDING_REQUESTS:
        raise HTTPException(409, f"{m.b_id} already has {MAX_PENDING_REQUESTS} pending requests")
    m.status = "requested"
    return m


def _answer(mid: str, status: str) -> MatchResult:
    m = _match(mid)
    if m.status != "requested":
        raise HTTPException(409, f"match is {m.status}")
    m.status = status
    return m


@app.post("/matches/{mid}/accept")
def accept_match(mid: str):
    return _answer(mid, "accepted")


@app.post("/matches/{mid}/decline")
def decline_match(mid: str):
    return _answer(mid, "declined")


@app.delete("/profiles/{pid}")
def delete_profile(pid: str):
    """Remove a live attendee and their data. Seeded profiles are not deletable."""
    if _person(pid).source != "live":
        raise HTTPException(403, "only live profiles can be deleted")
    store.delete_person(pid)
    return {"deleted": pid}
