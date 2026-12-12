"""E1 (Part 4): MCP server at /mcp/a/{token}. Plain JSON-RPC over TestClient, no network, no Claude."""
import json
import logging

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.platform import auth, erase, mcp_server
from app.platform.store import store

HEADERS = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json"}
PID = "LE1TEST01"


@pytest.fixture(scope="module")
def client():
    # The with-block runs the lifespan, which starts the MCP session manager. It can start once per process, so one client for the module.
    with TestClient(app) as c:
        yield c


@pytest.fixture
def token():
    t = auth.new_token(PID)
    yield t
    store.edit_tokens.pop(PID, None)


def rpc(client, path, method, params=None, id_=1):
    return client.post(path, headers=HEADERS, json={"jsonrpc": "2.0", "id": id_, "method": method, "params": params or {}})


def call_get_event(client, path):
    return rpc(client, path, "tools/call", {"name": "get_event", "arguments": {}}).json()["result"]


def test_initialize(client, token):
    r = rpc(client, f"/mcp/a/{token}/", "initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                                       "clientInfo": {"name": "t", "version": "0"}})
    assert r.status_code == 200
    assert r.json()["result"]["serverInfo"]["name"] == "nova-event"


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


def test_invalid_token_is_a_tool_error_without_detail(client, token):
    res = call_get_event(client, "/mcp/a/not-a-real-token/")
    assert res["isError"] is True
    assert res["content"][0]["text"].endswith("invalid or expired connector URL")


def test_path_without_slash_works_for_post(client, token):
    r = rpc(client, f"/mcp/a/{token}", "tools/list")
    assert r.status_code == 200
    assert r.history == []
    assert any(t["name"] == "get_event" for t in r.json()["result"]["tools"])
    assert not call_get_event(client, f"/mcp/a/{token}").get("isError")


def test_erased_profile_is_rejected(client, token):
    store.people[PID] = next(iter(store.people.values())).model_copy(update={"id": PID, "source": "live"})
    assert not call_get_event(client, f"/mcp/a/{token}/").get("isError")
    erase.erase_profile(PID)
    res = call_get_event(client, f"/mcp/a/{token}/")
    assert res["isError"] is True and res["content"][0]["text"].endswith("invalid or expired connector URL")


def test_access_log_never_shows_connector_paths():
    mcp_server.hide_connector_paths()
    mcp_server.hide_connector_paths()
    lg = logging.getLogger("uvicorn.access")
    assert sum(isinstance(f, mcp_server._HideConnector) for f in lg.filters) == 1
    mk = lambda path: logging.LogRecord("uvicorn.access", logging.INFO, "", 0, '%s - "%s %s HTTP/%s" %d',
                                        ("1.2.3.4:5", "POST", path, "1.1", 200), None)
    assert not lg.filter(mk("/mcp/a/secret-token/"))
    assert not lg.filter(mk("/mcp/a/secret-token"))
    assert lg.filter(mk("/health"))
