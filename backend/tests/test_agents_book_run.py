"""Part 4. C10 (#297) through the real API with the fake parts: a run books its matches before `done`, no request."""
from fastapi.testclient import TestClient

from app.main import app
from app.platform import auth
from app.platform.store import store
from tests.test_mocks import create_profile, parse_sse, token_header

client = TestClient(app)


def test_a_run_books_every_match_before_done_and_a_rerun_adds_nothing():
    pid, tok = create_profile(name="Agents Book")
    events = parse_sse(client.get(f"/profiles/{pid}/run").text)
    assert events[-1][0] == "done"
    matched = {d["b_id"] for n, d in events if n == "result" and d["is_match"]}
    assert matched, "the fake judge should produce at least one match"
    mine = client.get(f"/profiles/{pid}/intros", headers=token_header(tok)).json()
    booked = {r["other_id"]: r for r in mine}
    assert matched <= set(booked)
    for other in matched:
        r = booked[other]
        assert r["status"] == "accepted" and r["direction"] == "sent"
        assert r["meeting"]["by_agents"] is True
        want = "proposed" if auth.has_owner(other) else "confirmed"
        assert r["meeting"]["status"] == want
    count = len(store.intros)
    parse_sse(client.get(f"/profiles/{pid}/run?new=1").text)
    again = client.get(f"/profiles/{pid}/intros", headers=token_header(tok)).json()
    assert len(store.intros) == count and {r["id"] for r in again} == {r["id"] for r in mine}


def test_a_run_of_a_seeded_attendee_books_nothing(monkeypatch):
    """#313 review: the organiser warms seeded attendees (warm.sh) before the doors open; those runs must not fill the
    stands' timetable with meetings nobody asked for."""
    pid, tok = create_profile(name="Seeded Warm")
    monkeypatch.setattr(auth, "has_owner", lambda p: p != pid and p in store.edit_tokens)
    before = dict(store.intros)
    events = parse_sse(client.get(f"/profiles/{pid}/run", headers=token_header(tok)).text)
    assert events[-1][0] == "done" and any(d.get("is_match") for n, d in events if n == "result")
    assert store.intros == before
