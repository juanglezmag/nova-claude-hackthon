"""AgentCard.ask and Conversation.debrief: additive, with defaults, and ask never reaches the public card."""
from fastapi.testclient import TestClient

from app.contracts import AgentCard, Conversation, Turn
from app.main import app
from app.platform.store import store

client = TestClient(app)


def test_old_payloads_still_validate():
    card = AgentCard.model_validate({"person_id": "p", "summary": "s", "wants": [], "offers": []})
    conv = Conversation.model_validate({"id": "c", "a_id": "a", "b_id": "b", "turns": []})
    assert card.ask == [] and conv.debrief == {}


def test_new_fields_round_trip():
    card = AgentCard(person_id="p", summary="s", wants=[], offers=[], ask=["Only 20 minutes"])
    conv = Conversation(id="c", a_id="a", b_id="b", turns=[Turn(speaker="a", text="hi")],
                        debrief={"a": {"interest": 4, "would_meet": True}})
    assert AgentCard.model_validate(card.model_dump()).ask == ["Only 20 minutes"]
    assert Conversation.model_validate(conv.model_dump()).debrief["a"]["interest"] == 4


def test_defaults_are_not_shared():
    a = AgentCard(person_id="a", summary="", wants=[], offers=[])
    b = AgentCard(person_id="b", summary="", wants=[], offers=[])
    a.ask.append("x")
    assert b.ask == []


def test_ask_is_not_in_the_public_card():
    r = client.post("/profiles", data={"consent": True, "name": "Ask", "cv_text": "PM"})
    pid = r.json()["profile_id"]
    store.cards[pid] = store.cards[pid].model_copy(update={"ask": ["Not hiring juniors"]})
    public = client.get(f"/profiles/{pid}/card").json()
    assert "ask" not in public
    owner = client.get(f"/profiles/{pid}/card", headers={"X-Edit-Token": r.json()["edit_token"]}).json()
    assert owner["ask"] == ["Not hiring juniors"]
