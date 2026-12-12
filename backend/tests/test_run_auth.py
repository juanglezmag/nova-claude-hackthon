"""Part 4, #267: runs and conversations are not public. Starting or following a profile's run needs its edit token;
a conversation needs the token of one of its two people."""
from fastapi.testclient import TestClient

from app.contracts import Conversation
from app.main import app
from app.main import runs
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
        assert client.get("/conversations/nope", headers={"X-Edit-Token": ta}).status_code == 403
    finally:
        store.conversations.pop("conv_auth_test", None)
        for p in (a, c):
            store.edit_tokens.pop(p, None)


def test_a_refused_call_starts_nothing_and_other_tokens_do_not_pass(run_auth, monkeypatch):
    pid, other = [p for p in store.cards if p not in store.edit_tokens and runs.latest(p) is None][:2]
    _live(pid)
    t_other = _live(other)
    try:
        for kw in ({}, {"headers": {"X-Edit-Token": t_other}}, {"params": {"with_nova": "1"}}):
            assert client.post(f"/profiles/{pid}/runs", **kw).status_code == 403
        assert client.get(f"/profiles/{pid}/run", headers={"Last-Event-ID": "3"}).status_code == 403
        assert client.get(f"/profiles/{pid}/run", headers={"X-Edit-Token": t_other}).status_code == 403
        assert runs.latest(pid) is None                                       # no run was started by any of them
        monkeypatch.setenv("ADMIN_TOKEN", "a" * 40)
        assert client.post(f"/profiles/{pid}/runs", headers={"Authorization": "Bearer wrong"}).status_code == 403
        ok = client.post(f"/profiles/{pid}/runs", headers={"Authorization": "Bearer " + "a" * 40})   # warm.sh
        assert ok.status_code in (200, 429), ok.text
    finally:
        for p in (pid, other):
            store.edit_tokens.pop(p, None)


def test_conversation_b_side_reads_and_unknown_is_403(run_auth):
    a, b = [p for p in store.cards if p not in store.edit_tokens][:2]
    tb = _live(b)
    store.conversations["conv_auth_b"] = Conversation(id="conv_auth_b", a_id=a, b_id=b, turns=[])
    try:
        assert client.get("/conversations/conv_auth_b", headers={"X-Edit-Token": tb}).status_code == 200
        assert client.get("/conversations/nope", headers={"X-Edit-Token": tb}).status_code == 403
    finally:
        store.conversations.pop("conv_auth_b", None)
        store.edit_tokens.pop(b, None)


def test_without_an_admin_token_no_bearer_opens_runs(run_auth, monkeypatch):
    monkeypatch.delenv("ADMIN_TOKEN", raising=False)
    pid = next(p for p in store.cards if p not in store.edit_tokens)
    for h in ("Bearer ", "Bearer x", "bearer", "Basic x"):
        assert client.post(f"/profiles/{pid}/runs", headers={"Authorization": h}).status_code == 403, h
