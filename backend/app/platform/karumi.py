"""Part 4. K1 (proof of concept): after a double yes with a stand whose agent is Karumi's, our platform asks that agent
a few questions before the meeting, so the candidate arrives prepared.

Karumi publishes a public MCP server, no sign-in (https://karumi.ai/agent-tools.md). We call its `ask_demo_agent`
tool with one session per intro. Privacy: we send fixed questions and the candidate's role only. Nothing from either
card or from the match goes out, although Karumi's agent asks "who are you". Its answers are third-party text: they
are capped, flattened to plain lines and shown quoted, never put into a prompt as instructions.

Off unless KARUMI_STAND_IDS lists the profile ids whose stand agent is Karumi's demo agent (comma separated).
"""
from __future__ import annotations

import json
import logging
import os
import re
import threading
import time
from datetime import datetime, timedelta, timezone

import httpx

from app.platform.models import Intro, PrepAnswer
from app.platform.store import store

logger = logging.getLogger(__name__)

MCP_URL = "https://marketing.karumi.ai/api/mcp"
TIMEOUT_S = 15.0                 # per call, whole call
DEADLINE_S = 40.0                # all questions of one intro
STALE_S = 120                    # a "pending" older than this has no thread behind it (restart): shown as failed
MAX_BYTES = 200_000
MAX_ANSWER = 320
ROLE = "I act for a job candidate who will meet your team at a job fair stand. "
QUESTIONS = ("What does the product do, and who uses it?",
             "Walk me through the main workflow a new team member would work on.",
             "What is the team working on right now that a new hire would join?")
SESSION_RE = re.compile(r"https://karumi\.ai/agent-demo/[A-Za-z0-9]+/[0-9a-f-]{36}")


def stand_ids() -> set[str]:
    return {x.strip() for x in os.getenv("KARUMI_STAND_IDS", "").split(",") if x.strip()}


def stand_of(a_id: str, b_id: str) -> tuple[str, str] | None:
    """(stand, candidate) when exactly one side of the pair is a Karumi stand, else None."""
    ids = stand_ids()
    if (a_id in ids) == (b_id in ids):
        return None
    return (a_id, b_id) if a_id in ids else (b_id, a_id)


def _post(payload: dict, timeout: float) -> dict:
    """One JSON-RPC call; the whole call, body included, within `timeout` seconds and MAX_BYTES."""
    end = time.monotonic() + timeout
    chunks, size = [], 0
    with httpx.stream("POST", MCP_URL, json=payload, timeout=httpx.Timeout(timeout, connect=5.0),
                      headers={"Accept": "application/json, text/event-stream", "User-Agent": "nova-hackathon-k1"}) as r:
        r.raise_for_status()
        ctype = r.headers.get("content-type", "")
        for chunk in r.iter_bytes():
            size += len(chunk)
            if size > MAX_BYTES or time.monotonic() > end:
                raise RuntimeError("karumi answer too large or too slow")
            chunks.append(chunk)
    body = b"".join(chunks).decode("utf-8", "replace")
    if "text/event-stream" in ctype:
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


def _set(intro_id: str, **fields) -> None:
    from app.platform import intros                    # lazy: intros imports this module
    intros.update_prep(intro_id, **fields)


def prepare(intro_id: str) -> None:
    """Ask the stand's Karumi agent and store the answers on the intro. Never raises."""
    try:
        intro = store.intros.get(intro_id)
        if intro is None or intro.status != "accepted" or stand_of(intro.a_id, intro.b_id) is None:
            return
        answers: list[PrepAnswer] = []
        session = None
        end = time.monotonic() + DEADLINE_S
        for n, q in enumerate(QUESTIONS):
            left = end - time.monotonic()
            if left <= 1:
                break
            try:
                text, session = ask((ROLE + q) if n == 0 else q, session, timeout=min(TIMEOUT_S, left))
            except Exception:
                logger.warning("karumi prep call failed for intro %s", intro_id, exc_info=True)
                break
            answers.append(PrepAnswer(question=q, answer=text, source="Karumi demo agent",
                                      at=datetime.now(timezone.utc)))
        _set(intro_id, prep=answers, prep_status="done" if answers else "failed")
    except Exception:
        logger.exception("karumi prep failed for intro %s", intro_id)
        try:
            _set(intro_id, prep_status="failed")
        except Exception:
            logger.exception("karumi prep could not record the failure for intro %s", intro_id)


def prepare_soon(intro_id: str) -> None:
    """Mark the intro pending and start prepare in the background when the pair has a Karumi stand; the request
    that made the double yes returns at once."""
    intro = store.intros.get(intro_id)
    if intro is None or stand_of(intro.a_id, intro.b_id) is None:
        return
    _set(intro_id, prep_status="pending")
    threading.Thread(target=prepare, args=(intro_id,), daemon=True, name=f"karumi-{intro_id[:8]}").start()


def status_of(intro: Intro) -> str:
    """prep_status as shown: a "pending" with no thread left behind it (older than STALE_S) reads as failed."""
    if intro.prep_status == "pending" and intro.decided_at is not None \
            and datetime.now(timezone.utc) - intro.decided_at > timedelta(seconds=STALE_S):
        return "failed"
    return intro.prep_status
