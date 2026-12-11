"""Nova MCP client. No network except the `live` test (NOVA_LIVE=1 plus URL and a token file)."""
import asyncio
import json
import os
import time
from types import SimpleNamespace

import httpx
import pytest

from app import people as people_part
from app.people import nova, nova_auth


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    """Offline tests never read the real OAuth token file and start with an empty cache."""
    if os.getenv("NOVA_LIVE") != "1":
        monkeypatch.setenv("NOVA_TOKEN_FILE", str(tmp_path / "absent.json"))
        monkeypatch.setenv("NOVA_SEARCHES_FILE", str(tmp_path / "searches.json"))
    nova._cache.clear()
    nova._inflight.clear()


def row(pid="anon-aaaabbbbcccc1111", **kw):
    """Masked row with the real shape of search_execute / search_results data (invented values)."""
    base = {
        "profileId": pid, "novaUrl": f"https://recruiter.example/searches/1/results?profile={pid}",
        "fullName": "L*** S.", "title": "Product Manager",
        "headline": "Product Manager | Cards & Payments", "location": "Madrid",
        "linkedinUrl": f"https://www.linkedin.com/in/{pid}", "totalYearsOfExperience": 11,
        "isNova": False, "novaPercentage": 0, "isOpenToOpportunities": False, "isOpenToWork": False,
        "blacklist": None, "shortlists": [], "hiddenShortlistsCount": 0,
        "latestExperience": {"title": "Product Manager", "company": "B*** Payments", "isCurrent": True},
        "latestEducation": {"school": "U*** Madrid", "degree": "Master in Banking", "fieldOfStudy": "Finance"},
        "searchPercentage": 100, "matchPercentage": 77, "yearsInRelevantRoles": None,
    }
    base.update(kw)
    return base


EXECUTED = {"search": {"id": 7, "status": "COMPLETED", "totalResults": 2},
            "data": [row(), row("anon-ddddeeeeffff2222", blacklist={"reason": "x"})], "totalCount": 2}


class FakeSession:
    def __init__(self, results=EXECUTED):
        self.calls = []
        self.results = results

    async def call_tool(self, name, arguments):
        self.calls.append((name, arguments))
        payload = {"id": 7, "status": "DRAFT"} if name == "search_create" else (
            self.results if name == "search_results" else EXECUTED)
        return SimpleNamespace(is_error=False, structured_content=None,
                               content=[SimpleNamespace(text=json.dumps(payload))])


@pytest.mark.parametrize("tool", ["campaign_create", "conversation_send_message", "shortlist_add_profiles",
                                  "contact_reveal", "search_delete", "agent_search_criteria", ""])
def test_forbidden_tool_raises_before_calling(tool):
    session = FakeSession()
    with pytest.raises(nova.ForbiddenToolError):
        asyncio.run(nova.call_tool(session, tool, {}))
    assert session.calls == []


def test_allowed_tools_are_only_search():
    assert nova.ALLOWED_TOOLS == {"search_create", "search_execute", "search_results"}


def test_mapping_from_masked_row():
    p = nova.to_person(row())
    assert p.source == "nova" and p.id == "Naaaabbbbcccc"
    assert p.display_name == "L*** S." and p.city == "Madrid"
    assert p.headline == "Product Manager | Cards & Payments"
    assert "B*** Payments" in p.cv_text and "11 years" in p.cv_text and "Master in Banking" in p.cv_text
    assert p.extra["why"] == "Product Manager at B*** Payments, 11 years of experience"
    assert p.extra["nova_match"] == 77
    assert p.extra["nova_id"] == "anon-aaaabbbbcccc1111"
    assert "linkedinUrl" not in p.extra and "linkedin_url" not in p.extra


def test_blacklisted_rows_are_dropped():
    assert [r["profileId"] for r in nova.rows_from(EXECUTED)] == ["anon-aaaabbbbcccc1111"]


def test_criteria_from_free_text():
    c = nova.criteria_for("Senior product people in Barcelona fintech")
    assert c["general"]["locations"] == [{"value": "Barcelona"}]
    terms = [v["value"] for v in c["general"]["keywords"]["niceToHave"]["groups"][0]["values"]]
    assert terms == ["senior product", "product fintech", "senior", "product", "fintech"]
    assert "must" not in c["general"]["keywords"]
    assert set(c) == {"general", "roles", "companies", "languages", "educations"}
    assert nova.criteria_for("a cofounder")["general"]["locations"] == [{"value": "Madrid"}]  # event city


def test_first_time_creates_then_executes_and_remembers_the_search():
    session = FakeSession()
    criteria = nova.criteria_for("product fintech")
    rows = asyncio.run(nova._steps(session, criteria, 5))
    assert [c[0] for c in session.calls] == ["search_create", "search_execute"]
    assert len(rows) == 1
    entry = json.loads(nova.searches_file().read_text())[nova.criteria_key(criteria)]
    assert entry["search_id"] == 7 and entry["executed_at"]
    assert set(entry) == {"search_id", "executed_at"}  # ids and times only, no profile data


def test_executed_search_is_only_read_never_executed_again():
    criteria = nova.criteria_for("product fintech")
    asyncio.run(nova._steps(FakeSession(), criteria, 5))
    session = FakeSession()
    asyncio.run(nova._steps(session, criteria, 5))
    assert [c[0] for c in session.calls] == ["search_results"]


def test_created_but_not_executed_search_is_reused_not_recreated():
    criteria = nova.criteria_for("product fintech")
    nova._save_entry(nova.criteria_key(criteria), {"search_id": 7, "executed_at": None})
    session = FakeSession()
    asyncio.run(nova._steps(session, criteria, 5))
    assert [c[0] for c in session.calls] == ["search_execute"]


def _live_env(monkeypatch, wait="5"):
    monkeypatch.setenv("NOVA_MCP_URL", "https://x/mcp")
    monkeypatch.setenv("NOVA_MCP_TOKEN", "t")
    monkeypatch.setenv("NOVA_WAIT_S", wait)


def test_search_returns_and_caches(monkeypatch, real_parts):
    calls = []

    async def fake(criteria, limit, url, token):
        calls.append(criteria)
        return [nova.to_person(row())]

    monkeypatch.setattr(nova, "_search_async", fake)
    _live_env(monkeypatch)
    people = people_part.search_nova("product fintech", 5)
    assert len(people) == 1 and people[0].source == "nova"
    assert people_part.search_nova("Product  FINTECH", 5) == people  # cache: no second search
    assert len(calls) == 1


def test_slow_nova_returns_empty_fast_then_cached(monkeypatch, real_parts):
    import threading
    release = threading.Event()

    async def slow(criteria, limit, url, token):
        while not release.is_set():
            await asyncio.sleep(0.01)
        return [nova.to_person(row())]

    monkeypatch.setattr(nova, "_search_async", slow)
    _live_env(monkeypatch, wait="0.2")
    t = time.time()
    assert people_part.search_nova("product fintech", 5) == []
    assert time.time() - t < 2
    assert people_part.search_nova("product fintech", 5) == []  # still running: shares the same search
    release.set()
    for _ in range(200):
        if nova._cache:
            break
        time.sleep(0.01)
    assert len(people_part.search_nova("product fintech", 5)) == 1


def test_network_failure_returns_empty(monkeypatch, caplog, real_parts):
    monkeypatch.setenv("NOVA_MCP_URL", "http://127.0.0.1:9/recruiter/mcp")
    monkeypatch.setenv("NOVA_MCP_TOKEN", "test-token-not-real")
    monkeypatch.setenv("NOVA_TIMEOUT_S", "5")
    assert people_part.search_nova("anything") == []
    assert "test-token-not-real" not in caplog.text


def test_background_timeout_returns_empty(monkeypatch, real_parts):
    async def hang(*a, **k):
        await asyncio.sleep(10)

    _live_env(monkeypatch, wait="5")
    monkeypatch.setenv("NOVA_TIMEOUT_S", "0.2")
    monkeypatch.setattr(nova, "_search_async", hang)
    assert people_part.search_nova("anything") == []


def test_missing_env_returns_empty(monkeypatch, real_parts):
    monkeypatch.delenv("NOVA_MCP_URL", raising=False)
    monkeypatch.delenv("NOVA_MCP_TOKEN", raising=False)
    assert people_part.search_nova("anything") == []


def _token_file(tmp_path, monkeypatch, expires_in):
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


def test_refresh_failure_returns_empty(tmp_path, monkeypatch, real_parts):
    _token_file(tmp_path, monkeypatch, 10)
    monkeypatch.setenv("NOVA_MCP_URL", "https://x/mcp")

    def fail(data, client=None):
        raise RuntimeError("401")
    monkeypatch.setattr(nova_auth, "refresh", fail)
    assert people_part.search_nova("anything") == []


@pytest.mark.live
@pytest.mark.skipif(os.getenv("NOVA_LIVE") != "1", reason="set NOVA_LIVE=1 with NOVA_MCP_URL and a token file")
def test_live_search(monkeypatch, real_parts):
    monkeypatch.setenv("NOVA_WAIT_S", "180")  # wait for the background search in this test
    people = people_part.search_nova("senior product people in Madrid fintech", 5)
    assert len(people) >= 1
    assert all(p.source == "nova" and p.id.startswith("N") for p in people)
