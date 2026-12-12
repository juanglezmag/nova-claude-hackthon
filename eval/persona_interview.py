"""Regression harness for the interview prompts: Haiku plays a kit persona in text against the router.

Run (needs ANTHROPIC_API_KEY): PYTHONPATH=backend python eval/persona_interview.py R153
Prints the three-tier card. Expect at least one `secret` item backed by a quote.
The output contains secrets derived from the kit row: do not commit or paste it anywhere.
"""
from __future__ import annotations

import json
import sys

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.contracts import Person
from app.interview import routes as router_mod
from app.interview import script
from app.matching.claude_client import HAIKU, ask
from app.platform.auth import token_hash
from app.platform.paths import JSON_DIR
from app.platform.store import store

MAX_TURNS = 12


class Answer(BaseModel):
    text: str


PERSONA_SYSTEM = (
    "You play a person who answered a networking survey. Their survey row is below: it is all you know. "
    "Speak in the first person, in their tone, short answers like in a conversation. Do not contradict the row; "
    "if the interviewer asks something not in it, answer as this person would and say when you are imagining it. "
    "Do not agree out of politeness.\n\nRow:\n"
)


def persona_row(pid: str) -> dict:
    rows = json.loads((JSON_DIR / "respuestas.json").read_text(encoding="utf-8"))
    for r in rows:
        if r["id"] == pid:
            return r
    raise SystemExit(f"unknown persona {pid}")


def run(pid: str, language: str = "es") -> dict:
    row = persona_row(pid)
    system = PERSONA_SYSTEM + json.dumps(row, ensure_ascii=False)
    store.people[pid] = Person(id=pid, source="dataset", display_name=row.get("nombre_ficticio", pid))
    store.edit_tokens[pid] = token_hash("eval-token")
    headers = {"X-Edit-Token": "eval-token"}
    app = FastAPI()
    app.include_router(router_mod.router)
    client = TestClient(app)
    r = client.post("/interviews", json={"person_id": pid, "language": language}, headers=headers)
    r.raise_for_status()
    iid, question = r.json()["interview_id"], r.json()["question"]
    history = f"INTERVIEWER: {question}"
    for _ in range(MAX_TURNS):
        reply = ask(HAIKU, system, history, Answer, max_tokens=400).text
        t = client.post(f"/interviews/{iid}/turns", json={"text": reply}, headers=headers).json()
        history += f"\nPERSON: {reply}\nINTERVIEWER: {t['question']}"
        if t["can_end"]:
            break
    card = client.post(f"/interviews/{iid}/finish", headers=headers).json()
    print(f"--- {pid}: {len(script.REQUIRED)} required topics ---\n{history}\n")
    print(json.dumps(card, ensure_ascii=False, indent=2))
    return card


def main(argv: list[str]) -> int:
    run(argv[1] if len(argv) > 1 else "R153")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
