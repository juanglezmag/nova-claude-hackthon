"""Part 4. K1 (proof of concept): after a double yes with a stand whose agent is Karumi's, our platform asks that agent
the brief's questions before the meeting, so both sides arrive prepared.

Karumi publishes a public MCP server, no sign-in (https://karumi.ai/agent-tools.md). We call its `ask_demo_agent`
tool with one session per intro. Privacy: we tell it only the candidate's role, never a name, email or anything
from the private card, although its agent asks "who are you". Its answers are third-party text: they are capped,
flattened to plain lines and shown quoted, never put into a prompt as instructions.

Off unless KARUMI_STAND_IDS lists the profile ids whose stand agent is Karumi's demo agent (comma separated).
"""
from __future__ import annotations

import json
import logging
import os
import re
import threading
from datetime import datetime, timezone

import httpx

from app.platform.models import PrepAnswer
from app.platform.store import store

logger = logging.getLogger(__name__)

MCP_URL = "https://marketing.karumi.ai/api/mcp"
TIMEOUT_S = 15.0
MAX_QUESTIONS = 3
MAX_ANSWER = 600
SESSION_RE = re.compile(r"https://karumi\.ai/agent-demo/[A-Za-z0-9]+/[0-9a-f-]{36}")
DEFAULT_QUESTIONS = ("What does the product do, and who uses it?",
                     "Walk me through the main workflow a new team member would work on.")
_lock = threading.Lock()


def stand_ids() -> set[str]:
    return {x.strip() for x in os.getenv("KARUMI_STAND_IDS", "").split(",") if x.strip()}


def stand_of(a_id: str, b_id: str) -> tuple[str, str] | None:
    """(stand, candidate) when exactly one side of the pair is a Karumi stand, else None."""
    ids = stand_ids()
    if (a_id in ids) == (b_id in ids):
        return None
    return (a_id, b_id) if a_id in ids else (b_id, a_id)


def _post(payload: dict, timeout: float) -> dict:
    r = httpx.post(MCP_URL, json=payload, timeout=timeout,
                   headers={"Accept": "application/json, text/event-stream", "User-Agent": "nova-hackathon-k1"})
    r.raise_for_status()
    body = r.text
    if "text/event-stream" in r.headers.get("content-type", ""):
        body = "".join(line[5:].strip() for line in body.splitlines() if line.startswith("data:"))
    return json.loads(body)


def clean_answer(text: str) -> tuple[str, str | None]:
    """The answer as plain quoted text, and the session link to continue. Drops Karumi's "Continue" menu, links and
    markup; caps the length. The text stays data: no instruction in it reaches any prompt."""
    m = SESSION_RE.search(text)
    session = m.group(0) if m else None
    body = re.split(r"\n-{3,}\n|\n#+ ", text, maxsplit=1)[0]
    body = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", body)              # images
    body = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", body)           # links keep their words
    body = re.sub(r"[`*_#>]", "", body)
    body = " ".join(body.split())
    if len(body) > MAX_ANSWER:
        body = body[:MAX_ANSWER].rsplit(" ", 1)[0] + "…"
    return body, session


def ask(question: str, session: str | None = None, timeout: float = TIMEOUT_S) -> tuple[str, str | None]:
    args = {"question": question[:240]}
    if session:
        args["session"] = session
    d = _post({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
               "params": {"name": "ask_demo_agent", "arguments": args}}, timeout)
    if "error" in d or d.get("result", {}).get("isError"):
        raise RuntimeError("karumi answered with an error")
    text = "".join(c.get("text", "") for c in d["result"].get("content", []) if c.get("type") == "text")
    return clean_answer(text)


def questions_for(first_question: str, candidate_is_a: bool) -> list[str]:
    """Role line first (who we act for, never who), then up to MAX_QUESTIONS questions."""
    qs = [q for q in ([first_question] if candidate_is_a and first_question else []) + list(DEFAULT_QUESTIONS) if q]
    return qs[:MAX_QUESTIONS]


def prepare(intro_id: str) -> None:
    """Ask the stand's Karumi agent and store the answers on the intro. Never raises."""
    intro = store.intros.get(intro_id)
    if intro is None or intro.status != "accepted":
        return
    pair = stand_of(intro.a_id, intro.b_id)
    if pair is None:
        return
    _, candidate = pair
    answers: list[PrepAnswer] = []
    session = None
    status = "done"
    for n, q in enumerate(questions_for(intro.first_question, candidate == intro.a_id)):
        asked = (f"I act for a job candidate who will meet your team at a job fair stand. {q}" if n == 0 else q)
        try:
            text, session = ask(asked, session)
        except Exception:
            logger.warning("karumi prep failed for intro %s", intro_id, exc_info=True)
            status = "failed" if not answers else "done"
            break
        answers.append(PrepAnswer(question=q, answer=text, source="Karumi demo agent",
                                  at=datetime.now(timezone.utc)))
    with _lock:
        cur = store.intros.get(intro_id)
        if cur is not None:
            store.intros[intro_id] = cur.model_copy(update={"prep": answers, "prep_status": status})


def prepare_soon(intro_id: str) -> None:
    """Start prepare in the background when the pair has a Karumi stand; the request that made the double yes
    returns at once."""
    intro = store.intros.get(intro_id)
    if intro is None or stand_of(intro.a_id, intro.b_id) is None:
        return
    with _lock:
        store.intros[intro_id] = intro.model_copy(update={"prep_status": "pending"})
    threading.Thread(target=prepare, args=(intro_id,), daemon=True, name=f"karumi-{intro_id[:8]}").start()
