"""Part 4, F2 (#284): the organiser can remove a live profile (full erase); seeded attendees and bad tokens cannot."""
from fastapi.testclient import TestClient

from app.main import app
from app.platform.store import store

client = TestClient(app)
ADMIN = {"Authorization": "Bearer test-admin"}


def test_admin_removes_a_live_profile_and_refuses_seeded_ones(monkeypatch):
    monkeypatch.setenv("ADMIN_TOKEN", "test-admin")
    made = client.post("/profiles/agent", json={"consent": True}).json()
    pid = made["profile_id"]
    assert client.delete(f"/admin/profiles/{pid}").status_code in (401, 403)          # no token
    assert client.delete(f"/admin/profiles/{pid}", headers={"Authorization": "Bearer nope"}).status_code in (401, 403)
    assert client.delete(f"/admin/profiles/{pid}", headers=ADMIN).status_code == 204
    assert pid not in store.edit_tokens and pid not in store.people
    seeded = next(p for p in store.people if p not in store.edit_tokens)
    assert client.delete(f"/admin/profiles/{seeded}", headers=ADMIN).status_code == 409
    assert seeded in store.people
    assert client.delete("/admin/profiles/NOPE123", headers=ADMIN).status_code == 404
