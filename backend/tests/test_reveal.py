"""Ask #102: after a double yes each side may reveal some of its own secrets to the other. Owner only; never before
both said yes; a foreign id is 422; the other side sees exactly what was revealed for that intro and nothing else."""
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.contracts import MatchResult, Person, Verdict
from app.interview.card import CardItem, InterviewCard
from app.main import app
from app.matching import vault
from app.platform import auth
from app.platform.store import store

client = TestClient(app)
T: dict[str, str] = {}


def h(pid):
    if pid not in T:
        T[pid] = auth.new_token(pid)
    return {"X-Edit-Token": T[pid]}


@pytest.fixture(autouse=True)
def world(monkeypatch):
    monkeypatch.setattr(store, "people", {})
    monkeypatch.setattr(store, "results", {})
    monkeypatch.setattr(store, "intros", {})
    monkeypatch.setattr(store, "edit_tokens", {})
    monkeypatch.delenv("PART3_STATE", raising=False)
    T.clear()
    vault._reset()
    for pid in ("A", "B"):
        store.people[pid] = Person(id=pid, source="live", display_name=pid)
        h(pid)
    for pid, sid, text in (("A", "a1", "Leaving my job in March"), ("A", "a2", "Selling my company"), ("B", "b1", "Hiring a CTO quietly")):
        e = vault.get(pid)
        items = (e.secrets if e else []) + [CardItem(id=sid, tier="secret", category="goal", text=text)]
        vault.put_card(InterviewCard(person_id=pid, items=items), "", None)
    v = Verdict(a_id="A", b_id="B", value_for_a=4, value_for_b=4, dealbreaker_hit=False, evidence=[], first_question="q", reasons=["r"])
    store.results["A"] = [MatchResult(a_id="A", b_id="B", is_match=True, score=80, verdict=v, conversation_id="m1")]
    yield
    vault._reset()


def _intro(accept=True, meet=True):
    iid = client.post("/matches/m1/request", json={"by": "A"}, headers=h("A")).json()["id"]
    if accept:
        assert client.post(f"/intros/{iid}/accept", json={"by": "B"}, headers=h("B")).status_code == 200
    if accept and meet:                          # C10: contact only once the meeting is confirmed
        at = (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat()
        assert client.post(f"/intros/{iid}/meeting", json={"by": "A", "at": at, "place": "Barra"}, headers=h("A")).status_code == 200
        assert client.post(f"/intros/{iid}/meeting/confirm", json={"by": "B"}, headers=h("B")).status_code == 200
    return iid


def test_no_reveal_until_the_meeting_is_confirmed():
    iid = _intro(meet=False)
    r = client.post(f"/intros/{iid}/reveal", json={"by": "A", "revealed_item_ids": ["a1"]}, headers=h("A"))
    assert r.status_code == 409 and r.json()["detail"]["code"] == "no_meeting"
    at = (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat()
    client.post(f"/intros/{iid}/meeting", json={"by": "A", "at": at, "place": "Barra"}, headers=h("A"))
    r = client.post(f"/intros/{iid}/reveal", json={"by": "A", "revealed_item_ids": ["a1"]}, headers=h("A"))
    assert r.status_code == 409 and r.json()["detail"]["code"] == "no_meeting"          # proposed is not enough
    client.post(f"/intros/{iid}/meeting/confirm", json={"by": "B"}, headers=h("B"))
    assert client.post(f"/intros/{iid}/reveal", json={"by": "A", "revealed_item_ids": ["a1"]}, headers=h("A")).status_code == 200


def _row(pid, iid):
    return {r["id"]: r for r in client.get(f"/profiles/{pid}/intros", headers=h(pid)).json()}[iid]


def test_options_are_your_own_secrets_owner_only():
    assert client.get("/profiles/A/reveal-options").status_code == 403
    assert client.get("/profiles/A/reveal-options", headers=h("B")).status_code == 403
    ids = [o["id"] for o in client.get("/profiles/A/reveal-options", headers=h("A")).json()]
    assert "a1" in ids and "a2" in ids and "b1" not in ids


def test_reveal_after_double_yes_shows_only_the_chosen_item_to_the_other_side():
    iid = _intro()
    r = client.post(f"/intros/{iid}/reveal", json={"by": "A", "revealed_item_ids": ["a1"]}, headers=h("A"))
    assert r.status_code == 200, r.text
    seen_by_b = _row("B", iid)
    assert [x["text"] for x in seen_by_b["revealed_by_them"]] == ["Leaving my job in March"]
    assert "Selling my company" not in str(client.get("/profiles/B/intros", headers=h("B")).json())
    assert [x["id"] for x in _row("A", iid)["revealed_by_you"]] == ["a1"]
    assert _row("A", iid)["can_reveal"] is True and _row("B", iid)["can_reveal"] is True
    assert _row("A", iid)["revealed_by_them"] == []


def test_no_reveal_before_both_said_yes():
    iid = _intro(accept=False)
    r = client.post(f"/intros/{iid}/reveal", json={"by": "A", "revealed_item_ids": ["a1"]}, headers=h("A"))
    assert r.status_code == 409 and r.json()["detail"]["code"] == "not_accepted"
    assert "revealed_by_them" not in _row("B", iid)


def test_reveal_rules():
    iid = _intro()
    body = {"by": "A", "revealed_item_ids": ["a1"]}
    assert client.post(f"/intros/{iid}/reveal", json=body).status_code == 403
    assert client.post(f"/intros/{iid}/reveal", json=body, headers=h("B")).status_code == 403
    foreign = client.post(f"/intros/{iid}/reveal", json={"by": "A", "revealed_item_ids": ["b1"]}, headers=h("A"))
    assert foreign.status_code == 422 and foreign.json()["detail"]["code"] == "not_your_item"
    store.people["C"] = Person(id="C", source="live", display_name="C")
    assert client.post(f"/intros/{iid}/reveal", json={"by": "C", "revealed_item_ids": []}, headers=h("C")).status_code == 404
    assert client.post("/intros/nope/reveal", json=body, headers=h("A")).status_code == 404


def test_sending_again_replaces_the_choice():
    iid = _intro()
    client.post(f"/intros/{iid}/reveal", json={"by": "A", "revealed_item_ids": ["a1", "a2"]}, headers=h("A"))
    client.post(f"/intros/{iid}/reveal", json={"by": "A", "revealed_item_ids": []}, headers=h("A"))
    assert _row("B", iid)["revealed_by_them"] == []


def test_every_reveal_is_logged_without_the_text(caplog):
    iid = _intro()
    with caplog.at_level("INFO", logger="app.reveal"):
        client.post(f"/intros/{iid}/reveal", json={"by": "A", "revealed_item_ids": ["a1"]}, headers=h("A"))
        client.post(f"/intros/{iid}/reveal", json={"by": "A", "revealed_item_ids": []}, headers=h("A"))
    lines = [r.getMessage() for r in caplog.records if r.name == "app.reveal"]
    assert len(lines) == 2 and "items=a1" in lines[0] and "items=-" in lines[1]
    assert "Leaving" not in " ".join(lines)


def test_no_reveal_to_an_attendee_nobody_answers_for(monkeypatch):
    store.edit_tokens.pop("B")                                   # B is seeded: its agent accepts at once
    iid = client.post("/matches/m1/request", json={"by": "A"}, headers=h("A")).json()["id"]
    assert store.intros[iid].status == "accepted"
    r = client.post(f"/intros/{iid}/reveal", json={"by": "A", "revealed_item_ids": ["a1"]}, headers=h("A"))
    assert r.status_code == 409 and r.json()["detail"]["code"] == "no_person"
    assert _row("A", iid)["can_reveal"] is False


def test_declined_and_pending_are_409_for_both_sides():
    iid = _intro(accept=False)
    assert client.post(f"/intros/{iid}/reveal", json={"by": "B", "revealed_item_ids": ["b1"]}, headers=h("B")).status_code == 409
    client.post(f"/intros/{iid}/decline", json={"by": "B"}, headers=h("B"))
    assert client.post(f"/intros/{iid}/reveal", json={"by": "A", "revealed_item_ids": ["a1"]}, headers=h("A")).status_code == 409


def test_limits_duplicates_and_no_vault_entry():
    iid = _intro()
    too_many = {"by": "A", "revealed_item_ids": [f"x{n}" for n in range(21)]}
    assert client.post(f"/intros/{iid}/reveal", json=too_many, headers=h("A")).status_code == 422
    r = client.post(f"/intros/{iid}/reveal", json={"by": "A", "revealed_item_ids": ["a1", "a1"]}, headers=h("A"))
    assert [x["id"] for x in r.json()["revealed_by_you"]] == ["a1"]
    vault.delete("B")
    assert client.post(f"/intros/{iid}/reveal", json={"by": "B", "revealed_item_ids": []}, headers=h("B")).status_code == 200
    assert client.post(f"/intros/{iid}/reveal", json={"by": "B", "revealed_item_ids": ["b1"]}, headers=h("B")).status_code == 422


def test_reveals_survive_a_restart(tmp_path, monkeypatch):
    monkeypatch.setenv("PART3_STATE", str(tmp_path / "part3.json"))
    vault._reset()
    vault.put_card(InterviewCard(person_id="A", items=[CardItem(id="a1", tier="secret", category="goal", text="Leaving my job in March")]), "", None)
    iid = _intro()
    client.post(f"/intros/{iid}/reveal", json={"by": "A", "revealed_item_ids": ["a1"]}, headers=h("A"))
    vault._reset()
    assert [x["id"] for x in _row("B", iid)["revealed_by_them"]] == ["a1"]


def test_part3_state_defaults_next_to_a_file_db(tmp_path):
    from app.main import part3_state_path
    db = str(tmp_path / "nova.db")
    assert part3_state_path({"DB_PATH": db}) == str(tmp_path / "part3.json")
    assert part3_state_path({"DB_PATH": ":memory:"}) is None
    assert part3_state_path({"DB_PATH": ""}) is None and part3_state_path({}) is None
    assert part3_state_path({"DB_PATH": db, "PART3_STATE": "/x/p.json"}) is None
    assert part3_state_path({"DB_PATH": db, "PART3_STATE": "  "}) == str(tmp_path / "part3.json")


def test_a_refused_reveal_is_logged(caplog):
    iid = _intro()
    with caplog.at_level("INFO", logger="app.reveal"):
        client.post(f"/intros/{iid}/reveal", json={"by": "A", "revealed_item_ids": ["b1"]}, headers=h("A"))
    assert any("refused" in r.getMessage() and "b1" in r.getMessage() for r in caplog.records if r.name == "app.reveal")
