"""End to end flow of section 4 of docs/build-plan.md, with stubs."""
import pytest
from fastapi.testclient import TestClient

from app import people
from app.contracts import Person
from app.main import app
from app.platform import pipeline
from app.platform.store import MAX_PENDING_REQUESTS, store

client = TestClient(app)
EVENT_ID = "nova-claude-hackathon"
EVENT = f"/events/{EVENT_ID}"


def seed_ids() -> set[str]:
    """Seeded attendee ids, whatever the seed holds today."""
    return {p.id for p in people.load_event_attendees(EVENT_ID)}
NOVA = Person(id="N001", source="nova", display_name="Nora", headline="VP Product, fintech", extra={"why": "Scaled a fintech PM team"})


@pytest.fixture(autouse=True)
def fresh_store():
    store.__init__()
    pipeline.seed()
    yield


def join(name="Test", **extra):
    data = {"name": name, "email": f"{name.lower()}@example.org", "goals": "find a cofounder", "offers": "product advice", "cv_text": "PM", "consent": "true", **extra}
    r = client.post(f"{EVENT}/profiles", data=data)
    assert r.status_code == 200, r.text
    return r.json()["profile_id"]


def run(pid):
    run_id = client.post(f"/profiles/{pid}/runs").json()["run_id"]
    return client.get(f"/runs/{run_id}/stream").text


def test_health_reports_models_and_mock_flag():
    h = client.get("/health").json()
    assert h["ok"] and h["models"]["fast"] and h["models"]["smart"] and isinstance(h["mock_llm"], bool)


def test_event_and_attendees():
    ids = seed_ids()
    assert ids
    assert client.get(EVENT).json()["attendee_count"] == len(ids)
    assert {a["id"] for a in client.get(f"{EVENT}/attendees").json()} == ids
    assert client.get("/events/other").status_code == 404


def test_sign_up_requires_consent():
    ok = {"name": "X", "email": "x@example.org"}
    assert client.post(f"{EVENT}/profiles", data={"name": "X", "email": "x@example.org"}).status_code == 422
    assert client.post(f"{EVENT}/profiles", data={**ok, "consent": "false"}).status_code == 400


def test_sign_up_requires_a_valid_email_and_never_exposes_it():
    assert client.post(f"{EVENT}/profiles", data={"name": "X", "consent": "true"}).status_code == 422
    for bad in ("", "nope", "a@b", "a b@c.org"):
        assert client.post(f"{EVENT}/profiles", data={"name": "X", "consent": "true", "email": bad}).status_code == 422
    r = client.post(f"{EVENT}/profiles", data={"name": "X", "consent": "true", "email": " x@example.org "})
    pid = r.json()["profile_id"]
    assert store.people[pid].email == "x@example.org"
    run(pid)
    for body in (r.text, client.get(f"{EVENT}/attendees").text, client.get(f"/profiles/{pid}/agent").text,
                 client.get(f"/profiles/{pid}/brief").text):
        assert "x@example.org" not in body
    pid = join(links="https://example.org")
    assert store.people[pid].consent_at is not None
    assert store.people[pid].extra["links"] == ["https://example.org"]


def test_agent_read_and_patch():
    pid = join()
    assert client.get(f"/profiles/{pid}/agent").json()["person_id"] == pid
    r = client.patch(f"/profiles/{pid}/agent", json={"dealbreakers": ["sales pitch"]}).json()
    assert r["dealbreakers"] == ["sales pitch"] and r["wants"] == ["find a cofounder"]


def test_run_streams_every_event_in_order_and_brief_is_stored(monkeypatch):
    monkeypatch.setattr(people, "search_nova", lambda q, limit=5: [NOVA])
    pid = join()
    body = run(pid)
    order = [line.removeprefix("event: ") for line in body.splitlines() if line.startswith("event: ")]
    for ev in ("shortlist", "turn", "verdict", "result", "brief", "done"):
        assert ev in order
    assert order.index("brief") == len(order) - 2 and order[-1] == "done"

    brief = client.get(f"/profiles/{pid}/brief").json()
    assert 1 <= len(brief["items"]) <= 5
    item = brief["items"][0]
    assert item["first_question"] and item["why"] and 0 <= item["score"] <= 100
    assert client.get(f"/conversations/{item['conversation_id']}").json()["a_id"] == pid
    assert brief["outside"] == [{"person_id": "N001", "display_name": "Nora", "headline": "VP Product, fintech",
                                 "why": "Scaled a fintech PM team", "source": "nova"}]
    assert "N001" not in store.cards                             # Nova never gets an agent
    assert all(i["person_id"] != "N001" for i in brief["items"])  # nor a conversation


def test_brief_without_nova_results_has_no_outside(monkeypatch):
    def boom(q, limit=5):
        raise RuntimeError("nova down")
    for fake in (lambda q, limit=5: [], boom):
        monkeypatch.setattr(people, "search_nova", fake)
        pid = join()
        assert "event: error" not in run(pid)
        assert client.get(f"/profiles/{pid}/brief").json()["outside"] == []


def test_brief_404_before_run():
    pid = join()
    assert client.get(f"/profiles/{pid}/brief").status_code == 404
    assert client.get("/runs/nope/stream").status_code == 404


def test_double_yes_with_cap_of_pending_requests():
    pids = []
    for i in range(MAX_PENDING_REQUESTS + 1):
        pids.append(join(f"P{i}"))
        run(pids[-1])
    # Any seeded person that every run matched with serves as the target of all the requests.
    shared = set.intersection(*({m.b_id for m in store.results[pid]} for pid in pids)) & seed_ids()
    assert shared, "the runs share no seeded match"
    target = min(shared)
    match_ids = [next(m.id for m in store.results[pid] if m.b_id == target) for pid in pids]

    for mid in match_ids[:MAX_PENDING_REQUESTS]:
        assert client.post(f"/matches/{mid}/request").json()["status"] == "requested"
    assert client.post(f"/matches/{match_ids[-1]}/request").status_code == 409   # target is at the cap
    assert client.post(f"/matches/{match_ids[0]}/request").status_code == 409    # already requested

    assert client.post(f"/matches/{match_ids[0]}/accept").json()["status"] == "accepted"
    assert client.post(f"/matches/{match_ids[1]}/decline").json()["status"] == "declined"
    assert client.post(f"/matches/{match_ids[0]}/decline").status_code == 409    # already answered
    assert client.post(f"/matches/{match_ids[-1]}/request").json()["status"] == "requested"  # slot freed
    assert client.post("/matches/nope/request").status_code == 404


def test_delete_live_profile_removes_its_data():
    pid = join()
    run(pid)
    conv_id = client.get(f"/profiles/{pid}/brief").json()["items"][0]["conversation_id"]
    assert client.delete(f"/profiles/{pid}").json() == {"deleted": pid}
    assert client.get(f"/profiles/{pid}/agent").status_code == 404
    assert client.get(f"/profiles/{pid}/brief").status_code == 404
    assert client.get(f"/conversations/{conv_id}").status_code == 404
    assert all(pid not in (m.a_id, m.b_id) for m in store.matches.values())
    assert client.delete(f"/profiles/{min(seed_ids())}").status_code == 403
    assert client.delete(f"/profiles/{pid}").status_code == 404
