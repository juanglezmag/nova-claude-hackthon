"""Part 4, #267: runs and conversations are not public. Starting or following a profile's run needs its edit token;
a conversation needs the token of one of its two people."""
from fastapi.testclient import TestClient

from app.contracts import Conversation
from app.main import app
from app.platform import auth
from app.platform.store import store

client = TestClient(app)


def _live(pid: str) -> str:
    store.cards.setdefault(pid, next(iter(store.cards.values())))
    return auth.new_token(pid)


def test_run_routes_need_the_owner(run_auth):
    pid = next(p for p in store.cards if p not in store.edit_tokens)
    token = _live(pid)
    try:
        assert client.post(f"/profiles/{pid}/runs").status_code == 403
        assert client.post(f"/profiles/{pid}/runs", headers={"X-Edit-Token": "wrong"}).status_code == 403
        assert client.get(f"/profiles/{pid}/run").status_code == 403
        assert client.get(f"/profiles/{pid}/run?after=0").status_code == 403
        ok = client.post(f"/profiles/{pid}/runs", headers={"X-Edit-Token": token})
        assert ok.status_code in (200, 429), ok.text
    finally:
        store.edit_tokens.pop(pid, None)


def test_conversation_is_for_its_two_people_only(run_auth):
    a, b, c = [p for p in store.cards if p not in store.edit_tokens][:3]
    ta, tc = _live(a), _live(c)
    store.conversations["conv_auth_test"] = Conversation(id="conv_auth_test", a_id=a, b_id=b, turns=[])
    try:
        assert client.get("/conversations/conv_auth_test").status_code == 403
        assert client.get("/conversations/conv_auth_test", headers={"X-Edit-Token": tc}).status_code == 403   # outsider
        r = client.get("/conversations/conv_auth_test", headers={"X-Edit-Token": ta})
        assert r.status_code == 200 and r.json()["id"] == "conv_auth_test"
        assert client.get("/conversations/nope", headers={"X-Edit-Token": ta}).status_code == 404
    finally:
        store.conversations.pop("conv_auth_test", None)
        for p in (a, c):
            store.edit_tokens.pop(p, None)
