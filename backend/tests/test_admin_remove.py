"""Part 4, F2 (#284): the organiser can remove a live profile (full erase); seeded attendees and bad tokens cannot."""
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.platform import erase, tombstone
from app.platform.store import store

client = TestClient(app)
ADMIN = {"Authorization": "Bearer test-admin"}


@pytest.fixture
def admin_on(monkeypatch):
    monkeypatch.setenv("ADMIN_TOKEN", "test-admin")


def _live() -> str:
    r = client.post("/events/nova-claude-hackathon/profiles", data={"consent": True, "name": "Remove Me", "cv_text": "Engineer, 3 years."})
    assert r.status_code in (200, 201), r.text
    pid = r.json()["profile_id"]
    assert pid in store.people and pid in store.edit_tokens
    return pid


def test_needs_the_admin_token(admin_on):
    pid = _live()
    assert client.delete(f"/admin/profiles/{pid}").status_code in (401, 403)
    assert client.delete(f"/admin/profiles/{pid}", headers={"Authorization": "Bearer nope"}).status_code in (401, 403)
    assert pid in store.people


def test_hidden_without_an_admin_token(monkeypatch):
    monkeypatch.delenv("ADMIN_TOKEN", raising=False)
    assert client.delete("/admin/profiles/whatever", headers=ADMIN).status_code == 404


def test_removes_a_live_profile_like_the_owner_delete(admin_on):
    pid = _live()
    assert client.delete(f"/admin/profiles/{pid}", headers=ADMIN).status_code == 204
    assert pid not in store.people and pid not in store.edit_tokens and pid not in store.cards
    assert tombstone.is_erased(pid)
    assert all(r["id"] != pid for r in client.get("/event/attendees").json())


def test_refuses_seeded_and_unknown(admin_on):
    seeded = next(p for p in store.people if p not in store.edit_tokens)
    assert client.delete(f"/admin/profiles/{seeded}", headers=ADMIN).status_code == 409
    assert seeded in store.people
    assert client.delete("/admin/profiles/NOPE123", headers=ADMIN).status_code == 404


def test_a_failed_erase_answers_500(admin_on, monkeypatch):
    pid = _live()
    real = erase.erase_profile
    monkeypatch.setattr(erase, "erase_profile", lambda p: (_ for _ in ()).throw(RuntimeError("disk")))
    assert client.delete(f"/admin/profiles/{pid}", headers=ADMIN).status_code == 500
    monkeypatch.setattr(erase, "erase_profile", real)                 # (undo() would also drop ADMIN_TOKEN)
    assert client.delete(f"/admin/profiles/{pid}", headers=ADMIN).status_code == 204   # a retry finishes the job
