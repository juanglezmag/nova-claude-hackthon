"""QA #267 F6: the text interview asked the timeline question 4 times in a row. The code now owns the topic order:
one non-empty answer covers a topic, and a topic is never asked more than twice in a row. No model calls."""
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.contracts import Person
from app.interview import routes as router_mod
from app.interview import script
from app.platform.auth import token_hash
from app.platform.store import store

OWNER = {"X-Edit-Token": "tok"}
TIMING_ES = next(t for t in script.TOPICS if t.id == "timing").question["es"]


@pytest.fixture
def client():
    store.people["P1"] = Person(id="P1", source="live", display_name="Ana")
    store.edit_tokens["P1"] = token_hash("tok")
    app = FastAPI()
    app.include_router(router_mod.router)
    yield TestClient(app)
    store.people.pop("P1", None)
    store.edit_tokens.pop("P1", None)


def stuck_on_timing(monkeypatch, text=TIMING_ES):
    """A Haiku that keeps asking the timeline question, whatever the schema: the production symptom."""
    def _ask(model, system, user, schema, max_tokens=8000, timeout=None):
        return schema(**{name: text for name in schema.model_fields})
    monkeypatch.setattr(router_mod, "ask", _ask)


def topic_of(question: str) -> str | None:
    hits = [t.id for t in script.TOPICS if t.question["es"] in question]
    return hits[0] if hits else None


def run(client, answers):
    r = client.post("/interviews", json={"person_id": "P1", "language": "es"}, headers=OWNER)
    iid, questions = r.json()["interview_id"], [r.json()["question"]]
    for a in answers:
        questions.append(client.post(f"/interviews/{iid}/turns", json={"text": a}, headers=OWNER).json()["question"])
    return questions


def test_timeline_is_not_asked_four_times_in_a_row(client, monkeypatch):
    stuck_on_timing(monkeypatch)
    qs = run(client, ["Busco un cofundador técnico", "pronto", "no sé, depende", "cuando se pueda", "ya veremos"])
    timing_in_a_row = max(len(run_) for run_ in "".join("t" if TIMING_ES in q else " " for q in qs).split() or [""])
    assert timing_in_a_row <= 2, qs
    # One answer covers a topic: the five topics come in order, then the closing line.
    assert [topic_of(q) for q in qs[:5]] == [t.id for t in script.TOPICS]
    assert qs[5] == script.CLOSING["es"]


def test_reaction_keeps_no_question_of_its_own(client, monkeypatch):
    stuck_on_timing(monkeypatch, "Entendido.")
    qs = run(client, ["Busco inversión"])
    assert qs[1] == f"Entendido. {TIMING_ES}"
