import importlib
import logging

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.contracts import Person
from app.interview.card import CardItem, Evidence, InterviewCard
from app.matching import vault
from app.matching.claude_client import LLMError
from app.platform.store import store

router_mod = importlib.import_module("app.interview.router")  # package attribute `router` is the APIRouter
OWNER = {"X-Edit-Token": "tok"}


@pytest.fixture
def client(monkeypatch):
    store.people["P1"] = Person(id="P1", source="live", display_name="Ana")
    store.edit_tokens["P1"] = "tok"
    app = FastAPI()
    app.include_router(router_mod.router)
    yield TestClient(app)
    store.people.pop("P1", None)
    store.edit_tokens.pop("P1", None)
    store.people.pop("S1", None)
    store.edit_tokens.pop("S1", None)


def fake_ask(monkeypatch, card_items=None, fail=False):
    def _ask(model, system, user, schema, max_tokens=8000):
        if fail:
            raise LLMError("x")
        if schema is InterviewCard:
            return InterviewCard(person_id="P1", language="en", headline="Ana, designer", items=card_items or [])
        return schema(question="And what else?")

    monkeypatch.setattr(router_mod, "ask", _ask)
    from app.interview import writer
    monkeypatch.setattr(writer, "ask", _ask)


def item(id, tier, cat, text, quote, markers=()):
    return CardItem(id=id, tier=tier, category=cat, text=text, markers=list(markers), evidence=[Evidence(quote=quote)])


def start(client):
    r = client.post("/interviews", json={"person_id": "P1", "language": "en"}, headers=OWNER)
    assert r.status_code == 200, r.text
    return r.json()["interview_id"], r.json()["question"]


def test_full_text_interview_flow(client, monkeypatch):
    items = [item("a", "public", "goal", "Wants to meet sales leaders", "meet sales leaders")]
    fake_ask(monkeypatch, items)
    iid, q = start(client)
    assert "before anything is saved" in q.lower() or "review" in q.lower()
    r = client.post(f"/interviews/{iid}/turns", json={"text": "I want to meet sales leaders"}, headers=OWNER)
    assert r.status_code == 200 and r.json()["question"] == "And what else?"
    assert r.json()["can_end"] is False
    r = client.post(f"/interviews/{iid}/finish", headers=OWNER)
    assert r.status_code == 200
    card = r.json()
    assert card["items"][0]["evidence"][0]["quote"] == "meet sales leaders"


def test_turns_fall_back_to_script_on_llm_error(client, monkeypatch):
    fake_ask(monkeypatch, fail=True)
    iid, _ = start(client)
    r = client.post(f"/interviews/{iid}/turns", json={"text": "hi"}, headers=OWNER)
    assert r.json()["question"] == router_mod.script.TOPICS[1].question["en"]
    for _ in range(10):
        r = client.post(f"/interviews/{iid}/turns", json={"text": "ok"}, headers=OWNER)
    assert r.json()["question"] == router_mod.script.CLOSING["en"]
    assert r.json()["can_end"] is True


def test_confirm_stores_secrets_and_returns_none(client, monkeypatch):
    fake_ask(monkeypatch)
    iid, _ = start(client)
    client.post(f"/interviews/{iid}/turns", json={"text": "I am looking for a new job at Acme, tell nobody"}, headers=OWNER)
    card = InterviewCard(person_id="P1", language="en", headline="Ana", items=[
        item("s", "secret", "goal", "Looks for a new job", "looking for a new job", ["acme"]),
        item("p", "public", "goal", "Meet people", "tell nobody"),
        item("k", "ask", "offer", "Offers help", "I am looking"),
    ])
    r = client.post(f"/interviews/{iid}/confirm", json=card.model_dump(), headers=OWNER)
    assert r.status_code == 200
    body = r.json()
    assert [i["id"] for i in body["public"]] == ["p"]
    assert [i["id"] for i in body["ask"]] == ["k"]
    assert [i.id for i in vault.get("P1").secrets] == ["s"]


def test_confirm_revalidates_tiers(client, monkeypatch):
    fake_ask(monkeypatch)
    iid, _ = start(client)
    client.post(f"/interviews/{iid}/turns", json={"text": "I want to change jobs: new job please"}, headers=OWNER)
    card = InterviewCard(person_id="P1", items=[item("s", "public", "goal", "Wants a new job", "new job please")])
    r = client.post(f"/interviews/{iid}/confirm", json=card.model_dump(), headers=OWNER)
    assert r.json() == {"public": [], "ask": []}
    assert [i.id for i in vault.get("P1").secrets] == ["s"]


def test_confirm_rejects_other_person_card(client, monkeypatch):
    fake_ask(monkeypatch)
    iid, _ = start(client)
    r = client.post(f"/interviews/{iid}/confirm", json=InterviewCard(person_id="X").model_dump(), headers=OWNER)
    assert r.status_code == 422


def test_finish_with_no_answers(client, monkeypatch):
    fake_ask(monkeypatch, [item("a", "public", "goal", "x", "never said")])
    iid, _ = start(client)
    r = client.post(f"/interviews/{iid}/finish", headers=OWNER)
    assert r.status_code == 200 and r.json()["items"] == []


def test_finish_on_llm_error_returns_empty_card(client, monkeypatch):
    fake_ask(monkeypatch, fail=True)
    iid, _ = start(client)
    client.post(f"/interviews/{iid}/turns", json={"text": "hello"}, headers=OWNER)
    r = client.post(f"/interviews/{iid}/finish", headers=OWNER)
    assert r.status_code == 200 and r.json()["items"] == []


def test_transcript_requires_worker_token(client, monkeypatch):
    fake_ask(monkeypatch)
    iid, _ = start(client)
    url = f"/interviews/{iid}/transcript"
    body = {"role": "user", "text": "hi"}
    monkeypatch.delenv("WORKER_TOKEN", raising=False)
    assert client.post(url, json=body).status_code == 401
    assert client.post(url, json=body, headers={"X-Worker-Token": "w"}).status_code == 401  # unset env
    monkeypatch.setenv("WORKER_TOKEN", "w")
    assert client.post(url, json=body).status_code == 401
    assert client.post(url, json=body, headers={"X-Worker-Token": "bad"}).status_code == 401
    assert client.post(url, json=body, headers={"X-Worker-Token": "w"}).status_code == 204
    assert router_mod._interviews[iid].turns[-1] == ("user", "hi")


def test_interview_requires_owner_token(client, monkeypatch):
    fake_ask(monkeypatch)
    assert client.post("/interviews", json={"person_id": "P1", "language": "es"}).status_code == 403
    assert client.post("/interviews", json={"person_id": "P1", "language": "es"}, headers={"X-Edit-Token": "no"}).status_code == 403
    iid, _ = start(client)
    for path, body in (("turns", {"text": "x"}), ("finish", None), ("confirm", InterviewCard(person_id="P1").model_dump())):
        assert client.post(f"/interviews/{iid}/{path}", json=body).status_code == 403
        assert client.post(f"/interviews/{iid}/{path}", json=body, headers={"X-Edit-Token": "no"}).status_code == 403


def test_refuses_simulated_and_nova(client):
    for src in ("nova", "simulated"):
        store.people["S1"] = Person.model_construct(id="S1", source=src, display_name="S")
        store.edit_tokens["S1"] = "tok"
        r = client.post("/interviews", json={"person_id": "S1", "language": "es"}, headers=OWNER)
        assert r.status_code == 422


def test_unknown_interview_is_404(client):
    assert client.post("/interviews/nope/finish", headers=OWNER).status_code == 404


def test_text_too_long_is_422(client, monkeypatch):
    fake_ask(monkeypatch)
    iid, _ = start(client)
    r = client.post(f"/interviews/{iid}/turns", json={"text": "x" * 4001}, headers=OWNER)
    assert r.status_code == 422


def test_interviews_survive_restart(client, monkeypatch, tmp_path):
    monkeypatch.setenv("PART3_STATE", str(tmp_path / "s.json"))
    fake_ask(monkeypatch)
    iid, _ = start(client)
    client.post(f"/interviews/{iid}/turns", json={"text": "hello"}, headers=OWNER)
    router_mod._reset()
    r = client.post(f"/interviews/{iid}/finish", headers=OWNER)
    assert r.status_code == 200
    assert len(router_mod._interviews[iid].turns) == 3


def test_failed_snapshot_write_does_not_fail_request(client, monkeypatch, caplog):
    fake_ask(monkeypatch)

    def boom(name, data):
        raise OSError("/secret/path/disk full")

    monkeypatch.setattr(router_mod.vault, "save_section", boom)
    with caplog.at_level(logging.WARNING):
        iid, _ = start(client)
        r = client.post(f"/interviews/{iid}/turns", json={"text": "hello"}, headers=OWNER)
    assert r.status_code == 200
    assert "OSError" in caplog.text and "/secret/path" not in caplog.text
