"""E1 (Part 4): MCP server at /mcp/a/{token}. Plain JSON-RPC over TestClient, no network, no Claude."""
import json
import logging

import pytest
from fastapi.testclient import TestClient
from mcp.server.mcpserver.exceptions import ToolError

import app.main  # noqa: F401  (imported on purpose: the log filter must be installed by the import alone)
from app.main import app as fastapi_app
from app.platform import auth, erase, mcp_server, tombstone
from app.platform.store import store

HEADERS = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json"}
PID = "LE1TEST01"
INIT = {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "0"}}


@pytest.fixture
def client():
    with TestClient(fastapi_app) as c:      # the lifespan builds and starts a fresh MCP app each time
        yield c


@pytest.fixture
def token():
    t = auth.new_connector_token(PID)
    yield t
    auth.drop_connector_tokens(PID)
    for table in (store.people, store.cards, store.edit_tokens):
        table.pop(PID, None)
    tombstone._reset()


def rpc(client, path, method, params=None, id_=1):
    return client.post(path, headers=HEADERS, json={"jsonrpc": "2.0", "id": id_, "method": method, "params": params or {}})


def call_get_event(client, path):
    return rpc(client, path, "tools/call", {"name": "get_event", "arguments": {}}).json()["result"]


def live_person():
    return next(iter(store.people.values())).model_copy(update={"id": PID, "source": "live"})


def test_initialize(client, token):
    r = rpc(client, f"/mcp/a/{token}/", "initialize", INIT)
    assert r.status_code == 200
    assert r.json()["result"]["serverInfo"]["name"] == "nova-event"


def test_two_startups_in_a_row(token):
    for _ in range(2):
        with TestClient(fastapi_app) as c:
            assert c.get("/health").status_code == 200
            assert rpc(c, f"/mcp/a/{token}/", "initialize", INIT).status_code == 200


def test_mcp_failing_to_start_keeps_the_api_up(monkeypatch, token):
    def boom():
        raise RuntimeError("no mcp today")
    monkeypatch.setattr(mcp_server, "build_app", boom)
    with TestClient(fastapi_app) as c:
        assert c.get("/health").status_code == 200
        assert rpc(c, f"/mcp/a/{token}/", "tools/list").status_code == 503
    assert mcp_server.delegate.current is None


def test_503_when_no_app_is_running(token):
    assert mcp_server.delegate.current is None
    assert rpc(TestClient(fastapi_app), f"/mcp/a/{token}/", "tools/list").status_code == 503    # no with-block, no lifespan


def test_tools_list_has_read_only_get_event(client, token):
    tools = rpc(client, f"/mcp/a/{token}/", "tools/list").json()["result"]["tools"]
    t = next(t for t in tools if t["name"] == "get_event")
    assert t["annotations"]["readOnlyHint"] is True


def test_get_event_with_valid_token(client, token):
    res = call_get_event(client, f"/mcp/a/{token}/")
    assert not res.get("isError")
    out = json.loads(res["content"][0]["text"])
    assert out["event"]["city"] and out["event"]["name"].startswith("Claude Community")
    assert out["profile_status"] == "no_card"
    for word in ("public", "ask", "secret", "double yes"):
        assert word in out["how_to_profile"]
    assert token not in str(out)


def test_has_card(client, token):
    store.cards[PID] = next(iter(store.cards.values())).model_copy(update={"person_id": PID})
    out = json.loads(call_get_event(client, f"/mcp/a/{token}/")["content"][0]["text"])
    assert out["profile_status"] == "has_card"


def test_unknown_token_is_404_before_the_sdk(client):
    r = rpc(client, "/mcp/a/not-a-real-token/", "tools/list")
    assert r.status_code == 404 and r.json() == {"detail": mcp_server.INVALID}


def test_edit_token_does_not_open_the_connector(client):
    edit = auth.new_token(PID)
    try:
        assert rpc(client, f"/mcp/a/{edit}/", "tools/list").status_code == 404
    finally:
        store.edit_tokens.pop(PID, None)


def test_tool_level_check_is_a_second_line():
    class Ctx:                                         # what the SDK hands the tool, minus the delegate's check
        class request_context:
            class request:
                scope = {"path_params": {"token": "not-a-real-token"}}
    with pytest.raises(ToolError, match="invalid or expired connector URL"):
        mcp_server.profile_id(Ctx)


def test_paths_that_are_not_a_connector(client, token):
    assert client.get("/health").status_code == 200
    for path in ("/mcp/a", "/mcp/a/"):
        assert client.post(path, headers=HEADERS, json={}).status_code == 404
    assert rpc(client, "/mcp/a/x/y", "tools/list").status_code == 404           # unknown token x
    assert rpc(client, f"/mcp/a/{token}/y", "tools/list").status_code == 404    # valid token, no such route


def test_path_without_slash_works_for_post(client, token):
    r = rpc(client, f"/mcp/a/{token}", "tools/list")
    assert r.status_code == 200
    assert r.history == []
    assert any(t["name"] == "get_event" for t in r.json()["result"]["tools"])
    assert not call_get_event(client, f"/mcp/a/{token}").get("isError")


def test_erased_profile_is_404_with_the_same_body(client, token):
    store.people[PID] = live_person()
    assert rpc(client, f"/mcp/a/{token}/", "tools/list").status_code == 200
    unknown = rpc(client, "/mcp/a/never-existed/", "tools/list")
    erase.erase_profile(PID)
    gone = rpc(client, f"/mcp/a/{token}/", "tools/list")
    assert gone.status_code == unknown.status_code == 404
    assert gone.content == unknown.content
    assert auth.pid_for_connector(token) is None
    assert not [h for h, p in store.connector_tokens.items() if p == PID]       # the rows are gone too


def test_connector_tokens_are_stored_hashed_and_persisted(token):
    h = auth.token_hash(token)
    assert token not in store.connector_tokens and store.connector_tokens[h] == PID
    assert [r["id"] for r in store.db.q("SELECT id FROM connector_tokens WHERE id=?", (h,))] == [h]
    assert auth.pid_for_connector(token) == PID and auth.pid_for_connector(None) is None


def test_token_never_in_logs_or_bodies(client, token, caplog):
    caplog.set_level(logging.DEBUG)
    store.people[PID] = live_person()
    bodies = [rpc(client, f"/mcp/a/{token}/", "tools/list").text, str(call_get_event(client, f"/mcp/a/{token}/")),
              rpc(client, "/mcp/a/bogus-token-zzz/", "tools/list").text]
    erase.erase_profile(PID)
    bodies.append(rpc(client, f"/mcp/a/{token}/", "tools/list").text)
    server = "\n".join(r.getMessage() for r in caplog.records if not r.name.startswith("httpx"))    # httpx is the test's own client
    assert server and any(r.name.startswith("mcp") for r in caplog.records)
    assert token not in server and "bogus-token-zzz" not in server
    assert all(token not in b for b in bodies)


def test_access_log_filter_is_installed_by_importing_main():
    lg = logging.getLogger("uvicorn.access")                      # no hide_connector_paths() call here
    assert sum(isinstance(f, mcp_server._HideConnector) for f in lg.filters) == 1
    mk = lambda path: logging.LogRecord("uvicorn.access", logging.INFO, "", 0, '%s - "%s %s HTTP/%s" %d',
                                        ("1.2.3.4:5", "POST", path, "1.1", 200), None)
    assert not lg.filter(mk("/mcp/a/secret-token/"))
    assert not lg.filter(mk("/mcp/a/secret-token"))
    assert lg.filter(mk("/health"))
    mcp_server.hide_connector_paths()                               # idempotent
    assert sum(isinstance(f, mcp_server._HideConnector) for f in lg.filters) == 1


def test_dns_rebinding_follows_env(monkeypatch):
    monkeypatch.delenv("MCP_ALLOWED_HOSTS", raising=False)
    assert mcp_server.security().enable_dns_rebinding_protection is False
    monkeypatch.setenv("MCP_ALLOWED_HOSTS", "*")
    assert mcp_server.security().enable_dns_rebinding_protection is False
    monkeypatch.setenv("MCP_ALLOWED_HOSTS", "api.example.com, api.example.com:*")
    s = mcp_server.security()
    assert s.enable_dns_rebinding_protection and s.allowed_hosts == ["api.example.com", "api.example.com:*"]


def test_dns_rebinding_blocks_a_foreign_host(monkeypatch, token):
    monkeypatch.setenv("MCP_ALLOWED_HOSTS", "api.example.com")
    with TestClient(fastapi_app) as c:
        assert rpc(c, f"/mcp/a/{token}/", "tools/list").status_code == 421       # TestClient's Host is "testserver"
        r = c.post(f"/mcp/a/{token}/", headers={**HEADERS, "Host": "api.example.com"},
                   json={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}})
        assert r.status_code == 200


# --- issuing and rotating connector URLs (POST /profiles/agent, POST /profiles/{pid}/connector) ---

def _path(url: str) -> str:
    assert url.endswith(tuple("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_"))
    return "/mcp/a/" + url.split("/mcp/a/", 1)[1] + "/"


def _event(client, path):
    return json.loads(call_get_event(client, path)["content"][0]["text"])


def _cleanup(pid):
    auth.drop_connector_tokens(pid)
    for table in (store.people, store.cards, store.edit_tokens):
        table.pop(pid, None)
    tombstone._reset()


def test_agent_profile_needs_consent(client):
    assert client.post("/profiles/agent", json={}).status_code == 422
    assert client.post("/profiles/agent", json={"consent": False}).status_code == 422
    assert client.post("/profiles/agent").status_code == 422


def test_issue_rotate_delete_end_to_end(client):
    r = client.post("/profiles/agent", json={"consent": True})
    assert r.status_code == 200
    body = r.json()
    pid, edit = body["profile_id"], body["edit_token"]
    try:
        assert len(pid) == 9 and pid[0] == "L"
        assert body["connector_url"].startswith("http://testserver/mcp/a/")
        old = _path(body["connector_url"])
        assert rpc(client, old, "initialize", INIT).status_code == 200
        assert _event(client, old)["profile_status"] == "no_card"

        assert client.post(f"/profiles/{pid}/connector").status_code == 403           # not the owner
        assert client.post(f"/profiles/{pid}/connector", headers={"X-Edit-Token": "wrong"}).status_code == 403
        assert rpc(client, old, "initialize", INIT).status_code == 200                # a failed rotation changes nothing

        rot = client.post(f"/profiles/{pid}/connector", headers={"X-Edit-Token": edit})
        assert rot.status_code == 200
        new = _path(rot.json()["connector_url"])
        assert new != old
        assert rpc(client, old, "initialize", INIT).status_code == 404
        assert rpc(client, new, "initialize", INIT).status_code == 200
        assert _event(client, new)["event"]["name"]
        assert sum(1 for p in store.connector_tokens.values() if p == pid) == 1       # at most one live token

        assert client.delete(f"/profiles/{pid}", headers={"X-Edit-Token": edit}).status_code == 204
        assert rpc(client, new, "initialize", INIT).status_code == 404
        assert client.post(f"/profiles/{pid}/connector", headers={"X-Edit-Token": edit}).status_code in (403, 404)
    finally:
        _cleanup(pid)


def test_connector_url_base(client, monkeypatch):
    monkeypatch.delenv("PUBLIC_API_URL", raising=False)
    made = []
    try:
        r = client.post("/profiles/agent", json={"consent": True}, headers={"X-Forwarded-Proto": "https"})
        made.append(r.json()["profile_id"])
        assert r.json()["connector_url"].startswith("https://testserver/mcp/a/")
        monkeypatch.setenv("PUBLIC_API_URL", "https://api.example.com/")
        r = client.post("/profiles/agent", json={"consent": True}, headers={"X-Forwarded-Proto": "http"})
        made.append(r.json()["profile_id"])
        assert r.json()["connector_url"].startswith("https://api.example.com/mcp/a/")
        assert "//mcp" not in r.json()["connector_url"]
    finally:
        for pid in made:
            _cleanup(pid)


def test_rotation_races_with_erase(client):
    """Rotating a profile that was just erased issues nothing."""
    pid = "LROTERASE"
    store.edit_tokens[pid] = auth.token_hash("x")
    tombstone.mark(pid)
    try:
        assert auth.rotate_connector_token(pid) is None
        assert not any(p == pid for p in store.connector_tokens.values())
    finally:
        _cleanup(pid)


def test_health_reports_mcp(client):
    assert client.get("/health").json()["mcp"] is True


def test_health_mcp_false_when_it_failed_to_start(monkeypatch):
    monkeypatch.setattr(mcp_server, "build_app", lambda: (_ for _ in ()).throw(BaseExceptionGroup("g", [ValueError("x")])))
    with TestClient(fastapi_app) as c:
        assert c.get("/health").json()["mcp"] is False


def test_websocket_is_closed_not_ignored(client):
    from starlette.websockets import WebSocketDisconnect
    with pytest.raises(WebSocketDisconnect) as e:
        with client.websocket_connect("/mcp/a/whatever/"):
            pass
    assert e.value.code == 1008


def test_origins_and_hosts_env(monkeypatch):
    monkeypatch.setenv("MCP_ALLOWED_HOSTS", "api.example.com")
    monkeypatch.setenv("MCP_ALLOWED_ORIGINS", "https://claude.ai, https://x.example")
    s = mcp_server.security()
    assert s.enable_dns_rebinding_protection and s.allowed_hosts == ["api.example.com"]
    assert s.allowed_origins == ["https://claude.ai", "https://x.example"]


def test_warning_when_hosts_unset(monkeypatch, caplog):
    monkeypatch.delenv("MCP_ALLOWED_HOSTS", raising=False)
    with caplog.at_level(logging.WARNING, logger="platform.mcp"):
        with TestClient(fastapi_app):
            pass
    assert "MCP_ALLOWED_HOSTS is not set" in caplog.text
    caplog.clear()
    monkeypatch.setenv("MCP_ALLOWED_HOSTS", "a.example")
    with caplog.at_level(logging.WARNING, logger="platform.mcp"):
        with TestClient(fastapi_app):
            pass
    assert "MCP_ALLOWED_HOSTS is not set" not in caplog.text
