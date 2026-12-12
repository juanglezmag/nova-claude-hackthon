"""DELETE /profiles/{pid} (D7): owner only, and nothing about the person is left."""
import pytest
from fastapi.testclient import TestClient

from app.contracts import AgentCard, Conversation, MatchResult, Person, Turn, Verdict
from app.main import app
from app.platform import auth, erase
from app.platform import runs as runlog
from app.platform.models import Intro
from app.platform.store import store

client = TestClient(app)


@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    for name in ("people", "cards", "conversations", "results", "intros", "edit_tokens"):
        monkeypatch.setattr(store, name, {})
    for t in ("runs", "run_events", "run_stages", "pair_cache"):
        store.db.x(f"DELETE FROM {t}")
    monkeypatch.setattr(runlog.runs, "_runs", {})
    monkeypatch.setattr(runlog.runs, "_active", {})


def person(pid):
    store.people[pid] = Person(id=pid, source="live", display_name=pid)
    store.cards[pid] = AgentCard(person_id=pid, summary="s", wants=[], offers=[], style="")


def verdict(a, b):
    return Verdict(a_id=a, b_id=b, value_for_a=4, value_for_b=4, dealbreaker_hit=False, evidence=[], first_question="q", reasons=[])


def conv(cid, a, b):
    store.conversations[cid] = Conversation(id=cid, a_id=a, b_id=b, turns=[Turn(speaker=a, text="hola")])
    return MatchResult(a_id=a, b_id=b, is_match=True, score=80, verdict=verdict(a, b), conversation_id=cid)


def seed():
    for p in ("A", "B", "C"):
        person(p)
    token = auth.new_token("A")
    auth.new_token("B")
    store.results["A"] = [conv("c-ab", "A", "B"), conv("c-ac", "A", "C")]
    store.results["B"] = [store.results["A"][0].model_copy(update={"a_id": "B", "b_id": "A"})]
    store.results["C"] = [store.results["A"][1].model_copy(update={"a_id": "C", "b_id": "A"})]
    conv("c-bc", "B", "C")
    store.results["B"] = store.results["B"] + [MatchResult(a_id="B", b_id="C", is_match=True, score=70, verdict=verdict("B", "C"), conversation_id="c-bc")]
    from datetime import datetime
    store.intros["i1"] = Intro(id="i1", match_id="c-ab", a_id="A", b_id="B", score=80, first_question="q", from_id="A", to_id="B", status="requested", created_at=datetime.now())
    store.intros["i2"] = Intro(id="i2", match_id="c-bc", a_id="B", b_id="C", score=70, first_question="q", from_id="B", to_id="C", status="requested", created_at=datetime.now())
    store.db.x("INSERT INTO runs(id, person_id, status, started_at) VALUES('r1','A','done','2026-01-01')")
    store.db.x("INSERT INTO run_events(run_id, seq, type, data, at) VALUES('r1',1,'turn','{}','2026-01-01')")
    store.db.x("INSERT INTO pair_cache(key,a_id,b_id,conversation,verdict,created_at) VALUES('k1','A','B','{}','{}','x')")
    store.db.x("INSERT INTO pair_cache(key,a_id,b_id,conversation,verdict,created_at) VALUES('k2','B','C','{}','{}','x')")
    return token


def test_owner_deletes_everything():
    token = seed()
    r = client.delete("/profiles/A", headers={"X-Edit-Token": token})
    assert r.status_code == 204 and r.content == b""
    assert "A" not in store.people and "A" not in store.cards and "A" not in store.edit_tokens and "A" not in store.results
    assert [c for c in store.conversations] == ["c-bc"]
    assert [m.conversation_id for m in store.results["B"]] == ["c-bc"] and store.results["C"] == []
    assert list(store.intros) == ["i2"]
    assert store.db.q("SELECT 1 FROM runs") == [] and store.db.q("SELECT 1 FROM run_events") == []
    assert [r["key"] for r in store.db.q("SELECT key FROM pair_cache")] == ["k2"]
    assert "B" in store.people and "B" in store.edit_tokens          # the others are untouched


def test_gone_from_attendees_and_shortlists():
    token = seed()
    assert "A" in [a["id"] for a in client.get("/event/attendees").json()]
    client.delete("/profiles/A", headers={"X-Edit-Token": token})
    assert "A" not in [a["id"] for a in client.get("/event/attendees").json()]
    assert all("A" not in (m["a_id"], m["b_id"]) for pid in "BC" for m in [m.model_dump() for m in store.results[pid]])


def test_without_or_with_the_wrong_token_is_403_and_nothing_changes():
    token = seed()
    assert client.delete("/profiles/A").status_code == 403
    assert client.delete("/profiles/A", headers={"X-Edit-Token": "nope"}).status_code == 403
    assert client.delete("/profiles/B", headers={"X-Edit-Token": token}).status_code == 403     # someone else's profile
    assert client.delete("/profiles/ghost", headers={"X-Edit-Token": token}).status_code == 403
    assert "A" in store.people and len(store.conversations) == 3


def test_a_second_delete_is_403_like_any_unknown_profile():
    token = seed()
    assert client.delete("/profiles/A", headers={"X-Edit-Token": token}).status_code == 204
    assert client.delete("/profiles/A", headers={"X-Edit-Token": token}).status_code == 403


def test_a_run_in_flight_blocks_the_delete_without_deleting_anything(monkeypatch):
    token = seed()
    monkeypatch.setattr(runlog.runs, "forget", lambda pid: False)
    r = client.delete("/profiles/A", headers={"X-Edit-Token": token})
    assert r.status_code == 409 and r.json()["detail"]["code"] == "run_in_flight"
    assert "A" in store.people and "A" in store.edit_tokens
    with pytest.raises(erase.RunInFlight):
        erase.erase_profile("A")
