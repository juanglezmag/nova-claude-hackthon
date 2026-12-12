"""D9 (#55) hooks: POST /profiles takes an optional email, stores it on the Person and never returns or logs it;
a live run ends in `done` with `emailed`, even when the email fails."""
import logging

import pytest
from fastapi.testclient import TestClient

from app import people
from app.main import app
from app.platform import pipeline
from app.platform.store import store

client = TestClient(app)
ADDR = "ana.privada@example.org"


def create(**extra):
    return client.post("/profiles", data={"consent": True, "name": "Ana Test", "interests": "agents", "offers": "python", **extra})


def test_signup_stores_the_email_and_never_returns_it(caplog):
    with caplog.at_level(logging.DEBUG):
        r = create(email=f"  {ADDR} ")
    assert r.status_code == 200 and ADDR not in r.text
    pid, tok = r.json()["profile_id"], r.json()["edit_token"]
    assert store.people[pid].email == ADDR
    for path, h in ((f"/profiles/{pid}/card", {"X-Edit-Token": tok}), (f"/profiles/{pid}/card", {}),
                    ("/event/attendees", {}), (f"/profiles/{pid}/matches", {"X-Edit-Token": tok})):
        assert ADDR not in client.get(path, headers=h).text, path
    assert ADDR not in caplog.text


def test_signup_without_email_still_works():
    r = create()
    assert r.status_code == 200 and store.people[r.json()["profile_id"]].email == ""


def test_invalid_email_is_422_and_not_echoed():
    r = create(email="not-an-email<x>")
    assert r.status_code == 422 and "not-an-email" not in r.text


def _run(pid):
    events = []
    pipeline.run(pid, emit=events.append, k=3, with_nova=False)
    return events


@pytest.fixture
def live_pid():
    pid = create(email=ADDR).json()["profile_id"]
    yield pid
    store.people.pop(pid, None)
    store.cards.pop(pid, None)


def test_live_run_ends_in_done_with_emailed(live_pid, monkeypatch, caplog):
    sent = []
    monkeypatch.setattr(people, "send_brief", lambda p, b: sent.append((p.id, b)) or True)
    with caplog.at_level(logging.DEBUG):
        events = _run(live_pid)
    assert events[-1].type == "done" and events[-1].data["emailed"] is True
    (pid, brief), = sent
    assert pid == live_pid and brief.person_id == live_pid and brief.items
    assert ADDR not in caplog.text


@pytest.mark.parametrize("fail", ["raises", "false"])
def test_email_failure_never_breaks_the_run(live_pid, monkeypatch, fail):
    def send(p, b):
        if fail == "raises":
            raise RuntimeError("resend down")
        return False
    monkeypatch.setattr(people, "send_brief", send)
    events = _run(live_pid)
    assert events[-1].type == "done" and events[-1].data["emailed"] is False
    assert not [e for e in events if e.type == "error"]


def test_real_send_with_mocks_skips_and_run_is_done(live_pid, monkeypatch):
    """The real send under MOCK_PARTS=all (tests): no network, emailed False, done as usual."""
    import httpx
    monkeypatch.setenv("RESEND_API_KEY", "re_test")
    monkeypatch.setattr(httpx, "post", lambda *a, **k: (_ for _ in ()).throw(AssertionError("network")))
    events = _run(live_pid)
    assert events[-1].type == "done" and events[-1].data["emailed"] is False


def test_no_email_for_people_without_address_or_not_live(monkeypatch):
    calls = []
    monkeypatch.setattr(people, "send_brief", lambda p, b: calls.append(p.id) or True)
    pid = create().json()["profile_id"]                         # live, no email
    seeded = next(p.id for p in store.people.values() if p.source != "live" and p.id in store.cards)
    try:
        assert "emailed" not in _run(pid)[-1].data               # nobody to email: done as before
        assert "emailed" not in _run(seeded)[-1].data
    finally:
        store.people.pop(pid, None)
        store.cards.pop(pid, None)
    assert calls == []
