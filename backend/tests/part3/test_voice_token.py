import json
import sys
import types

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.contracts import Person
from app.interview import routes as router_mod
from app.interview.worker import main as worker
from app.platform.auth import token_hash
from app.platform.store import store

OWNER = {"X-Edit-Token": "tok"}
calls: dict = {}


def install_fake_livekit(monkeypatch):
    """Inject fake livekit modules; record every request the endpoint makes."""
    calls.clear()

    class Req:
        def __init__(self, **kw):
            self.__dict__.update(kw)

    class Rooms:
        async def create_room(self, req):
            calls["room"] = req

    class Dispatch:
        async def create_dispatch(self, req):
            calls["dispatch"] = req
            calls["dispatches"] = calls.get("dispatches", 0) + 1

    class LiveKitAPI:
        def __init__(self, url, key, secret):
            calls["client"] = (url, key, secret)
            self.room, self.agent_dispatch = Rooms(), Dispatch()

        async def aclose(self):
            calls["closed"] = True

    class AccessToken:
        def __init__(self, key, secret):
            calls["token_key"] = key

        def with_identity(self, identity):
            calls["identity"] = identity
            return self

        def with_ttl(self, ttl):
            calls["ttl"] = ttl
            return self

        def with_grants(self, grants):
            calls["grants"] = grants
            return self

        def to_jwt(self):
            calls["jwts"] = calls.get("jwts", 0) + 1
            return f"jwt-token-{calls['jwts']}"

    api = types.ModuleType("livekit.api")
    api.LiveKitAPI, api.AccessToken = LiveKitAPI, AccessToken
    api.CreateRoomRequest = api.CreateAgentDispatchRequest = api.VideoGrants = Req
    pkg = types.ModuleType("livekit")
    pkg.api = api
    monkeypatch.setitem(sys.modules, "livekit", pkg)
    monkeypatch.setitem(sys.modules, "livekit.api", api)


@pytest.fixture
def client(monkeypatch):
    store.people["P1"] = Person(id="P1", source="live", display_name="Ana")
    store.edit_tokens["P1"] = token_hash("tok")
    router_mod._reset()
    app = FastAPI()
    app.include_router(router_mod.router)
    yield TestClient(app)
    store.people.pop("P1", None)
    store.edit_tokens.pop("P1", None)
    router_mod._reset()


def start(client, language="en"):
    r = client.post("/interviews", json={"person_id": "P1", "language": language}, headers=OWNER)
    assert r.status_code == 200, r.text
    return r.json()["interview_id"]


def set_env(monkeypatch):
    monkeypatch.setenv("LIVEKIT_URL", "wss://lk.example")
    monkeypatch.setenv("LIVEKIT_API_KEY", "key")
    monkeypatch.setenv("LIVEKIT_API_SECRET", "secret")


def test_voice_endpoint_puts_config_in_dispatch_not_room(client, monkeypatch):
    set_env(monkeypatch)
    install_fake_livekit(monkeypatch)
    iid = start(client, "es")
    r = client.post(f"/interviews/{iid}/voice", headers=OWNER)
    assert r.status_code == 200, r.text
    assert r.json() == {"url": "wss://lk.example", "token": "jwt-token-1", "room": f"interview-{iid}"}
    assert calls["room"].name == f"interview-{iid}"
    assert not getattr(calls["room"], "metadata", "")  # room metadata is readable by every participant
    d = calls["dispatch"]
    assert d.agent_name == "interviewer" and d.room == f"interview-{iid}"
    started = router_mod._interviews[iid].started_at
    assert json.loads(d.metadata) == {"interview_id": iid, "language": "es", "started_at": started}
    assert worker.dispatch_started_at(d.metadata, started + 30) == started  # what the worker reads back
    assert calls["grants"].room_join is True and calls["grants"].room == f"interview-{iid}"
    assert calls["closed"]
    assert calls["ttl"].total_seconds() == 15 * 60


def test_voice_requires_owner_and_known_interview(client, monkeypatch):
    set_env(monkeypatch)
    install_fake_livekit(monkeypatch)
    iid = start(client)
    assert client.post(f"/interviews/{iid}/voice").status_code == 403
    assert client.post(f"/interviews/{iid}/voice", headers={"X-Edit-Token": "bad"}).status_code == 403
    assert client.post("/interviews/nope/voice", headers=OWNER).status_code == 404
    assert "dispatch" not in calls


def test_voice_503_when_env_missing(client, monkeypatch):
    install_fake_livekit(monkeypatch)
    for name in ("LIVEKIT_URL", "LIVEKIT_API_KEY", "LIVEKIT_API_SECRET"):
        monkeypatch.delenv(name, raising=False)
    iid = start(client)
    r = client.post(f"/interviews/{iid}/voice", headers=OWNER)
    assert r.status_code == 503 and r.json()["detail"] == "voice unavailable, use text"


def test_voice_503_when_livekit_api_not_installed(client, monkeypatch):
    set_env(monkeypatch)
    monkeypatch.setitem(sys.modules, "livekit", None)  # makes `import livekit` raise ImportError
    monkeypatch.setitem(sys.modules, "livekit.api", None)
    iid = start(client)
    r = client.post(f"/interviews/{iid}/voice", headers=OWNER)
    assert r.status_code == 503 and r.json()["detail"] == "voice unavailable, use text"


def test_voice_503_when_livekit_call_fails(client, monkeypatch):
    set_env(monkeypatch)
    install_fake_livekit(monkeypatch)
    sys.modules["livekit.api"].LiveKitAPI.__init__ = lambda self, *a: (_ for _ in ()).throw(RuntimeError("boom"))
    iid = start(client)
    r = client.post(f"/interviews/{iid}/voice", headers=OWNER)
    assert r.status_code == 503 and "boom" not in r.text


def test_voice_twice_dispatches_once_and_mints_two_tokens(client, monkeypatch):
    set_env(monkeypatch)
    install_fake_livekit(monkeypatch)
    iid = start(client)
    a = client.post(f"/interviews/{iid}/voice", headers=OWNER).json()
    b = client.post(f"/interviews/{iid}/voice", headers=OWNER).json()
    assert calls["dispatches"] == 1
    assert a["room"] == b["room"] and a["token"] != b["token"]


def test_failed_first_voice_call_can_be_retried(client, monkeypatch):
    set_env(monkeypatch)
    install_fake_livekit(monkeypatch)
    iid = start(client)
    api = sys.modules["livekit.api"]
    good_init = api.LiveKitAPI.__init__
    api.LiveKitAPI.__init__ = lambda self, *a: (_ for _ in ()).throw(RuntimeError("boom"))
    assert client.post(f"/interviews/{iid}/voice", headers=OWNER).status_code == 503
    api.LiveKitAPI.__init__ = good_init
    assert client.post(f"/interviews/{iid}/voice", headers=OWNER).status_code == 200
    assert calls["dispatches"] == 1


def test_transcript_ignores_user_turns_beyond_the_cap(client, monkeypatch):
    monkeypatch.setenv("WORKER_TOKEN", "w")
    iid = start(client)
    for _ in range(router_mod.MAX_USER_TURNS + 3):
        r = client.post(f"/interviews/{iid}/transcript", json={"role": "user", "text": "x"},
                        headers={"X-Worker-Token": "w"})
        assert r.status_code == 204
    assert router_mod._answered(router_mod._interviews[iid]) == router_mod.MAX_USER_TURNS


def test_transcript_ignores_agent_turns_beyond_the_cap(client, monkeypatch):
    monkeypatch.setenv("WORKER_TOKEN", "w")
    iid = start(client)
    for _ in range(router_mod.MAX_AGENT_TURNS + 3):
        r = client.post(f"/interviews/{iid}/transcript", json={"role": "agent", "text": "x"},
                        headers={"X-Worker-Token": "w"})
        assert r.status_code == 204
    turns = router_mod._interviews[iid].turns
    assert sum(1 for role, _ in turns if role == "agent") == router_mod.MAX_AGENT_TURNS
    r = client.post(f"/interviews/{iid}/transcript", json={"role": "user", "text": "still heard"},
                    headers={"X-Worker-Token": "w"})
    assert r.status_code == 204 and turns[-1] == ("user", "still heard")  # the agent cap never blocks answers
