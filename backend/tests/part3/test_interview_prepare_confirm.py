"""prepare_confirm (#153): the same checks and HTTP errors as confirm, and nothing written."""
import json

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from app.contracts import Person
from app.interview import routes
from app.interview.card import CardItem, Evidence, InterviewCard
from app.matching import vault
from app.platform.auth import token_hash
from app.platform.store import store

OWNER = {"X-Edit-Token": "tok"}


@pytest.fixture
def iid(monkeypatch, tmp_path):
    monkeypatch.setenv("PART3_STATE", str(tmp_path / "s.json"))
    store.people["P1"] = Person(id="P1", source="live", display_name="Ana")
    store.edit_tokens["P1"] = token_hash("tok")
    app = FastAPI()
    app.include_router(routes.router)
    r = TestClient(app).post("/interviews", json={"person_id": "P1", "language": "en"}, headers=OWNER)
    yield r.json()["interview_id"]
    store.people.pop("P1", None)
    store.edit_tokens.pop("P1", None)
    vault.delete("P1")


def card(person_id="P1", n_items=1, text="Wants to meet sales leaders"):
    items = [CardItem(id=f"i{k}", tier="public", category="goal", text=text, evidence=[Evidence(quote="sales")])
             for k in range(n_items)]
    return InterviewCard(person_id=person_id, language="en", headline="Ana", items=items)


def snapshot():
    return json.dumps(vault.load_section("interviews"), sort_keys=True), vault.get("P1")


def test_returns_the_interview_and_writes_nothing(iid):
    before = snapshot()
    iv = routes.prepare_confirm(iid, "tok", card())
    assert iv.id == iid and iv.person_id == "P1"
    assert iid in routes._interviews and snapshot() == before


@pytest.mark.parametrize("token, card_, status", [
    (None, card(), 403),
    ("wrong", card(), 403),
    ("tok", card(person_id="S1"), 422),
    ("tok", card(n_items=routes.MAX_ITEMS + 1), 422),
    ("tok", card(text="x" * (routes.MAX_ITEM_TEXT + 1)), 422),
])
def test_same_errors_as_confirm(iid, token, card_, status):
    with pytest.raises(HTTPException) as exc:
        routes.prepare_confirm(iid, token, card_)
    assert exc.value.status_code == status
    assert iid in routes._interviews and vault.get("P1") is None


def test_unknown_or_confirmed_interview_is_404(iid):
    with pytest.raises(HTTPException) as exc:
        routes.prepare_confirm("nope", "tok", card())
    assert exc.value.status_code == 404
    routes.confirm(iid, card(), "tok")
    with pytest.raises(HTTPException) as exc:
        routes.prepare_confirm(iid, "tok", card())
    assert exc.value.status_code == 404


def test_confirm_uses_it(iid, monkeypatch):
    seen = []
    real = routes.prepare_confirm
    monkeypatch.setattr(routes, "prepare_confirm", lambda *a: seen.append(a) or real(*a))
    routes.confirm(iid, card(), "tok")
    assert seen == [(iid, "tok", card())]
