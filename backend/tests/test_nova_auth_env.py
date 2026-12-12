"""Nova token seeded from the environment (Railway). No network: httpx.MockTransport."""
import json
import time

import httpx
import pytest

from app import people as people_part
from app.people import nova, nova_auth


@pytest.fixture(autouse=True)
def env(tmp_path, monkeypatch):
    f = tmp_path / "vol" / "t.json"
    monkeypatch.setenv("NOVA_TOKEN_FILE", str(f))
    monkeypatch.setenv("NOVA_SEARCHES_FILE", str(tmp_path / "searches.json"))
    monkeypatch.setenv("NOVA_REFRESH_TOKEN", "RT-secret-1")
    monkeypatch.setenv("NOVA_CLIENT_ID", "cid")
    monkeypatch.setenv("NOVA_TOKEN_ENDPOINT", "https://auth.example/token")
    monkeypatch.delenv("NOVA_MCP_URL", raising=False)
    monkeypatch.delenv("NOVA_MCP_TOKEN", raising=False)
    nova._cache.clear()
    nova._inflight.clear()
    return f


def client(status=200, body=None):
    def h(request):
        return httpx.Response(status, json=body if body is not None else
                              {"access_token": "AT-secret-2", "refresh_token": "RT-secret-3", "expires_in": 3600})
    return httpx.Client(transport=httpx.MockTransport(h))


def test_seeds_from_env_and_saves_0600(env):
    assert nova_auth.access_token(client()) == "AT-secret-2"
    assert json.loads(env.read_text())["refresh_token"] == "RT-secret-3"  # rotated token lives in the file
    assert oct(env.stat().st_mode & 0o777) == "0o600"


def test_file_wins_over_env(env):
    nova_auth.save({"access_token": "FILE-AT", "expires_at": time.time() + 3600, "refresh_token": "x"}, env)
    assert nova_auth.access_token(client(500)) == "FILE-AT"


def test_failed_refresh_gives_none_and_empty_search(env, caplog):
    with caplog.at_level("DEBUG"):
        assert nova_auth.access_token(client(401, {"error": "RT-secret-1"})) is None
    assert not env.exists()
    assert "401" in caplog.text
    assert "secret" not in caplog.text
    assert people_part.search_nova("product managers in Madrid", 3) == []


def test_tokens_never_in_logs(env, caplog):
    with caplog.at_level("DEBUG"):
        nova_auth.access_token(client())
        nova_auth.access_token(client())
    assert "secret" not in caplog.text


def test_no_env_no_file_is_none(monkeypatch):
    monkeypatch.delenv("NOVA_REFRESH_TOKEN")
    assert nova_auth.access_token() is None


def test_export_env_prints_names_only(env, capsys, monkeypatch):
    nova_auth.save({"refresh_token": "RT-secret-1", "client_id": "cid", "access_token": "AT-secret-2"}, env)
    monkeypatch.setattr(nova_auth.shutil, "which", lambda _: None)
    assert nova_auth.export_env() == 0
    out = capsys.readouterr().out
    assert "NOVA_REFRESH_TOKEN" in out
    assert "RT-secret" not in out and "AT-secret" not in out
