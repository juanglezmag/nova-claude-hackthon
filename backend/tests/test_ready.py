"""Part 4. /ready and SEED_MODE=background, and the edit token never leaving the server except at sign-up.
Tests never call Claude or Nova: the parts are mocked (conftest). The seed state is restored after each test."""
from __future__ import annotations

import importlib
import threading
import time

import pytest
from fastapi.testclient import TestClient

from app import agents, main as main_module, people
from app.contracts import AgentCard, Person
from app.platform import fakes, pipeline
from app.platform.store import store

READY_KEYS = {"status", "db", "people", "cards", "cards_built", "cards_reused", "errors"}


@pytest.fixture
def seed_snapshot():
    snap = dict(pipeline.seed_state)
    yield
    pipeline.seed_state.clear()
    pipeline.seed_state.update(snap)


def test_ready_is_200_with_the_fields_after_the_seed(seed_snapshot):
    assert pipeline.seed_state["status"] == "done"
    client = TestClient(main_module.app)
    r = client.get("/ready")
    assert r.status_code == 200
    body = r.json()
    assert READY_KEYS <= set(body)
    assert body["status"] == "done"
    assert body["db"] == "memory"                        # DB_PATH is :memory: in tests
    assert body["people"] == len(store.people) and body["cards"] == len(store.cards)
    assert body["cards_built"] == pipeline.seed_state["cards_built"]
    assert body["cards_reused"] == pipeline.seed_state["cards_reused"]
    assert body["errors"] == len(pipeline.seed_state["errors"])


def test_ready_is_503_until_the_seed_is_done(seed_snapshot, monkeypatch):
    client = TestClient(main_module.app)
    monkeypatch.setitem(pipeline.seed_state, "status", "running")
    assert client.get("/ready").status_code == 503
    monkeypatch.setitem(pipeline.seed_state, "status", "done")
    assert client.get("/ready").status_code == 200


def test_ready_db_is_file_and_never_the_path(seed_snapshot, monkeypatch, tmp_path):
    secret_dir = tmp_path / "secret-dir"
    monkeypatch.setattr(store.db, "path", str(secret_dir / "app.db"))
    r = TestClient(main_module.app).get("/ready")
    assert r.status_code == 200
    assert r.json()["db"] == "file"
    assert "secret-dir" not in r.text and str(tmp_path) not in r.text


def test_ready_reports_a_failed_card_in_errors(seed_snapshot, monkeypatch):
    bad = Person(id="rdy-bad", source="dataset", display_name="Bad", interests=["ai"])
    monkeypatch.setattr(people, "load_event_attendees", lambda eid: [bad])

    def boom(p):
        raise RuntimeError("boom")

    monkeypatch.setattr(agents, "build_card", boom)
    pipeline.seed()                                      # sync, as at boot; the failing person has no card
    r = TestClient(main_module.app).get("/ready")
    assert r.status_code == 200
    assert r.json()["errors"] == 1
    assert "rdy-bad" not in store.cards
    assert len(pipeline.seed_state["errors"]) == 1 and "rdy-bad" in pipeline.seed_state["errors"][0]


def test_background_seed_opens_health_and_ready_answers_503_until_done(seed_snapshot, monkeypatch):
    """SEED_MODE=background: the app answers /health while build_card is still blocked."""
    gate = threading.Event()
    attendee = Person(id="bg-1", source="dataset", display_name="Bg", interests=["bg probe"])

    def slow_build(p):
        gate.wait(timeout=5)                             # build_card waits until the test lets it finish
        return AgentCard(person_id=p.id, summary="slow", wants=["a"], offers=["b"])

    # reload() runs parts.apply_mocks(), which points agents/people at the fakes again: patch the fakes it reads.
    monkeypatch.setattr(fakes, "load_event_attendees", lambda eid: [attendee])
    monkeypatch.setattr(fakes, "build_card", slow_build)
    monkeypatch.setenv("SEED_MODE", "background")
    monkeypatch.setitem(pipeline.seed_state, "status", "pending")   # not "done" before the reload starts the seed
    try:
        reloaded = importlib.reload(main_module)
        client = TestClient(reloaded.app)
        assert client.get("/health").status_code == 200
        assert client.get("/ready").status_code == 503
        gate.set()
        deadline = time.monotonic() + 5                  # bounded wait for the seed thread, no sleep
        while pipeline.seed_state["status"] != "done" and time.monotonic() < deadline:
            pass
        assert pipeline.seed_state["status"] == "done"
        assert client.get("/ready").status_code == 200
        assert "bg-1" in store.cards
    finally:
        gate.set()
        monkeypatch.undo()                               # back to the test environment before reloading
        for pid in ("bg-1",):
            if pid in store.cards:
                del store.cards[pid]
            if pid in store.people:
                del store.people[pid]
        importlib.reload(main_module)                    # sync seed again, as the other tests expect


def test_edit_token_is_only_in_the_sign_up_response():
    client = TestClient(main_module.app)
    r = client.post("/profiles", data={"consent": True, "name": "Token Probe", "cv_text": "PM"})
    assert r.status_code == 200
    body = r.json()
    pid, token = body["profile_id"], body["edit_token"]
    assert token
    for path in ("/health", "/ready", "/event", "/event/attendees", f"/profiles/{pid}/card",
                 f"/profiles/{pid}/matches", f"/profiles/{pid}/intros", f"/profiles/{pid}/run", "/openapi.json"):
        resp = client.get(path, headers={"X-Edit-Token": token})     # the owner's own requests never echo it
        assert resp.status_code == 200, path
        assert token not in resp.text, path
    owner = client.get(f"/profiles/{pid}/card", headers={"X-Edit-Token": token})
    assert owner.status_code == 200 and token not in owner.text
    intro = client.post(f"/profiles/{pid}/intro", headers={"X-Edit-Token": token},
                        files={"media": ("i.webm", b"x", "video/webm")})
    assert intro.status_code == 200 and token not in intro.text


def test_edit_token_is_stored_hashed_and_still_works():
    from fastapi.testclient import TestClient

    from app.main import app
    from app.platform.store import store

    c = TestClient(app)
    r = c.post("/profiles", data={"consent": True, "name": "Hash", "cv_text": "PM"}).json()
    pid, token = r["profile_id"], r["edit_token"]
    assert store.edit_tokens[pid] != token and token not in store.edit_tokens[pid]
    assert "private_goal" in c.get(f"/profiles/{pid}/card", headers={"X-Edit-Token": token}).json()
    assert "private_goal" not in c.get(f"/profiles/{pid}/card", headers={"X-Edit-Token": store.edit_tokens[pid]}).json()
