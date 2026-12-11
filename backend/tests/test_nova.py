"""Nova MCP client. No network except the `live` test, which needs NOVA_MCP_URL and NOVA_MCP_TOKEN."""
import asyncio
import os
from types import SimpleNamespace

import httpx
import pytest

from app.people import nova, nova_auth, search_nova


@pytest.fixture(autouse=True)
def no_real_token_file(tmp_path, monkeypatch):
    """Offline tests never read the real OAuth token file."""
    if os.getenv("NOVA_LIVE") != "1":
        monkeypatch.setenv("NOVA_TOKEN_FILE", str(tmp_path / "absent.json"))

# Masked fixture: invented values, shaped like a search_results payload.
FIXTURE = {
    "search_id": "s-0001",
    "results": [
        {
            "id": "a1b2",
            "name": "A*** P***",
            "headline": "Senior Product Manager",
            "location": {"city": "Madrid", "country": "ES"},
            "summary": "Product lead in payments.",
            "experience": [{"company": "F*** Bank", "title": "Senior PM"}],
            "skills": ["payments", "B2B"],
            "seniority": "senior",
        },
        {"title": "Product Director"},
    ],
}


class FakeSession:
    def __init__(self):
        self.calls = []

    async def call_tool(self, name, arguments):
        self.calls.append(name)
        return SimpleNamespace(is_error=False, structured_content=FIXTURE, content=[])


@pytest.mark.parametrize("tool", ["campaign_create", "send_message", "search_delete", ""])
def test_forbidden_tool_raises_before_calling(tool):
    session = FakeSession()
    with pytest.raises(nova.ForbiddenToolError):
        asyncio.run(nova.call_tool(session, tool, {}))
    assert session.calls == []


def test_allowed_tools_are_exactly_search():
    assert nova.ALLOWED_TOOLS == {"search_create", "search_results"}
    session = FakeSession()
    asyncio.run(nova.call_tool(session, "search_results", {"search_id": "s-0001"}))
    assert session.calls == ["search_results"]


def test_mapping_from_masked_fixture():
    people = [nova.to_person(p, i) for i, p in enumerate(nova.extract_profiles(FIXTURE))]
    a, b = people
    assert a.source == "nova" and a.id == "Na1b2"
    assert a.display_name == "A*** P***"
    assert a.headline == "Senior Product Manager"
    assert a.city == "Madrid"
    assert "payments" in a.cv_text and "Senior PM" in a.cv_text
    assert a.extra["seniority"] == "senior" and a.extra["nova_id"] == "a1b2"
    assert b.id == "N001" and b.display_name == "Nova profile 2" and b.headline == "Product Director"
    assert all(p.id.startswith("N") for p in people)


def test_args_follow_advertised_schema():
    create = {"properties": {"description": {"type": "string"}, "max_results": {"type": "integer"}}}
    assert nova.create_args(create, "q", 3) == {"description": "q", "max_results": 3}
    assert nova.results_args({"properties": {"searchId": {"type": "string"}}}, "s1", 3) == {"searchId": "s1"}
    assert nova.extract_search_id({"search": {"id": "s9"}}) == "s9"


def test_network_failure_returns_empty(monkeypatch, caplog):
    monkeypatch.setenv("NOVA_MCP_URL", "http://127.0.0.1:9/recruiter/mcp")
    monkeypatch.setenv("NOVA_MCP_TOKEN", "test-token-not-real")
    monkeypatch.setenv("NOVA_TIMEOUT_S", "5")
    assert search_nova("anything") == []
    assert "test-token-not-real" not in caplog.text


def test_timeout_returns_empty(monkeypatch):
    async def hang(*a, **k):
        await asyncio.sleep(10)

    monkeypatch.setenv("NOVA_MCP_URL", "http://example.invalid/mcp")
    monkeypatch.setenv("NOVA_MCP_TOKEN", "x")
    monkeypatch.setenv("NOVA_TIMEOUT_S", "0.2")
    monkeypatch.setattr(nova, "_search_async", hang)
    assert search_nova("anything") == []


def test_missing_env_returns_empty(monkeypatch):
    monkeypatch.delenv("NOVA_MCP_URL", raising=False)
    monkeypatch.delenv("NOVA_MCP_TOKEN", raising=False)
    assert search_nova("anything") == []


def _token_file(tmp_path, monkeypatch, expires_in):
    import time
    path = tmp_path / "tok.json"
    monkeypatch.setenv("NOVA_TOKEN_FILE", str(path))
    nova_auth.save({"access_token": "old-access", "refresh_token": "r1", "client_id": "c1",
                    "token_endpoint": "https://auth.example/oauth/token", "resource": "https://x/mcp",
                    "expires_at": time.time() + expires_in}, path)
    return path


def test_token_file_valid_is_used_without_refresh(tmp_path, monkeypatch):
    path = _token_file(tmp_path, monkeypatch, 3600)
    def boom(request):
        raise AssertionError("must not refresh")
    client = httpx.Client(transport=httpx.MockTransport(boom))
    assert nova_auth.access_token(client) == "old-access"
    assert oct(path.stat().st_mode & 0o777) == "0o600"


def test_token_file_near_expiry_is_refreshed_and_saved(tmp_path, monkeypatch):
    import json
    path = _token_file(tmp_path, monkeypatch, 10)
    seen = {}
    def handler(request):
        seen.update(dict(httpx.QueryParams(request.content.decode())))
        return httpx.Response(200, json={"access_token": "new-access", "expires_in": 3600})
    client = httpx.Client(transport=httpx.MockTransport(handler))
    assert nova_auth.access_token(client) == "new-access"
    assert seen["grant_type"] == "refresh_token" and seen["refresh_token"] == "r1" and seen["client_id"] == "c1"
    saved = json.loads(path.read_text())
    assert saved["access_token"] == "new-access" and saved["refresh_token"] == "r1"


def test_refresh_failure_returns_empty(tmp_path, monkeypatch):
    _token_file(tmp_path, monkeypatch, 10)
    monkeypatch.setenv("NOVA_MCP_URL", "https://x/mcp")
    monkeypatch.setattr(nova_auth, "refresh", lambda data, client=None: (_ for _ in ()).throw(RuntimeError("401")))
    assert search_nova("anything") == []


@pytest.mark.live
@pytest.mark.skipif(os.getenv("NOVA_LIVE") != "1", reason="set NOVA_LIVE=1 with NOVA_MCP_URL and a token file")
def test_live_search():
    people = search_nova("senior product people in Madrid fintech", 5)
    assert len(people) >= 1
    assert all(p.source == "nova" and p.id.startswith("N") for p in people)
