"""Build plan section 0: real Nova profiles never get an agent. They reach the user as `outside` items."""
from fastapi.testclient import TestClient

from app import agents, people
from app.contracts import AgentCard, Person
from app.main import app
from app.platform import pipeline
from app.platform.store import store

client = TestClient(app)


def _nova(i, why):
    return Person(id=f"anon-{i}", source="nova", display_name=f"Nova {i}", headline="CFO", extra={"why": why})


def _me():
    r = client.post("/profiles", data={"consent": True, "name": "Me", "interests": "find a CFO", "cv_text": "PM"})
    return r.json()["profile_id"]


def test_nova_people_get_no_card_no_conversation_and_come_out_as_outside(monkeypatch):
    pid = _me()
    monkeypatch.setattr(people, "search_nova", lambda q, limit=5: [_nova(1, "was an auditor, now CFO"), _nova(2, ["hires PMs", "fintech"])])
    built = []
    real_build = agents.build_card
    monkeypatch.setattr(agents, "build_card", lambda p: built.append(p.id) or real_build(p))
    events = []
    pipeline.run(pid, emit=events.append, k=5, with_nova=True)
    assert built == []                                             # no card for anyone from Nova
    sl = next(e for e in events if e.type == "shortlist")
    assert all(not c["person_id"].startswith("anon-") for c in sl.data["candidates"])
    assert [o["person_id"] for o in sl.data["outside"]] == ["anon-1", "anon-2"]
    assert sl.data["outside"][0] == {"person_id": "anon-1", "display_name": "Nova 1", "headline": "CFO",
                                     "why": ["was an auditor, now CFO"]}
    assert all(not str(e.data.get("with", "")).startswith("anon-") for e in events)
    assert "anon-1" not in store.people and "anon-1" not in store.cards
    assert all(a["source"] != "nova" for a in client.get("/event/attendees").json())


def test_cards_saved_for_nova_people_by_older_versions_are_never_candidates(monkeypatch):
    pid = _me()
    old = _nova(9, "x")
    store.people[old.id] = old
    store.cards[old.id] = AgentCard(person_id=old.id, summary="old", wants=["a"], offers=["b"])
    try:
        events = []
        pipeline.run(pid, emit=events.append, k=50, with_nova=False)
        sl = next(e for e in events if e.type == "shortlist")
        assert old.id not in [c["person_id"] for c in sl.data["candidates"]]
        assert old.id not in [a["id"] for a in client.get("/event/attendees").json()]
    finally:
        store.cards.pop(old.id, None)
        store.people.pop(old.id, None)


def test_without_nova_outside_is_an_empty_list():
    pid = _me()
    events = []
    pipeline.run(pid, emit=events.append, k=5, with_nova=False)
    assert next(e for e in events if e.type == "shortlist").data["outside"] == []


def test_outside_never_carries_private_fields_and_clips_odd_input(monkeypatch):
    import json
    pid = _me()
    secret = Person(id="anon-7", source="nova", display_name="N" * 500, headline="", cv_text="SECRET-CV",
                    interests=["SECRET-INTEREST"], extra={"why": {"bad": "shape"}, "email": "SECRET@x.y"})
    odd_why = Person(id="anon-8", source="nova", display_name="", extra={"why": ["ok", 3, None, "x" * 900]})
    wrong = Person(id="R999", source="dataset", display_name="Not Nova")
    monkeypatch.setattr(people, "search_nova", lambda q, limit=5: [secret, secret, odd_why, wrong])
    events = []
    pipeline.run(pid, emit=events.append, k=5, with_nova=True)
    out = next(e for e in events if e.type == "shortlist").data["outside"]
    text = json.dumps(out)
    assert "SECRET" not in text
    assert [o["person_id"] for o in out] == ["anon-7", "anon-8"]       # duplicate and non-Nova dropped
    assert len(out[0]["display_name"]) == 200 and out[0]["why"] == []
    assert out[1]["display_name"] == "Nova profile" and out[1]["why"] == ["ok", "x" * 200]


def test_a_late_nova_search_never_changes_what_was_emitted(monkeypatch):
    import threading
    pid = _me()
    monkeypatch.setenv("RUN_TIMEOUT_S", "0.4")
    release, left = threading.Event(), threading.Event()

    def slow(q, limit=5):
        release.wait(5)
        left.set()
        return [_nova(1, "late")]

    monkeypatch.setattr(people, "search_nova", slow)
    events = []
    try:
        pipeline.run(pid, emit=events.append, k=5, with_nova=True)
        snapshot = [e.model_dump() for e in events]
    finally:
        release.set()
        assert left.wait(5)
    assert next(e for e in events if e.type == "shortlist").data["outside"] == []
    assert [e.model_dump() for e in events] == snapshot
    assert any(e.type == "error" and e.data["stage"] == "nova" for e in events)


def test_old_nova_card_is_404_and_seed_never_builds_one(monkeypatch):
    old = _nova(5, "x")
    store.people[old.id] = old
    store.cards[old.id] = AgentCard(person_id=old.id, summary="old", wants=["a"], offers=["b"])
    try:
        assert client.get(f"/profiles/{old.id}/card").status_code == 404
    finally:
        store.cards.pop(old.id, None)
        store.people.pop(old.id, None)
    built = []
    monkeypatch.setattr(people, "load_event_attendees", lambda eid: [_nova(6, "x")])
    monkeypatch.setattr(agents, "build_card", lambda p: built.append(p.id))
    pipeline.seed()
    assert built == [] and "anon-6" not in store.cards
    assert any("anon-6" in e for e in pipeline.seed_state["errors"])
