import json
import sys
import types

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.contracts import Person
from app.interview import routes as router_mod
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

        def with_grants(self, grants):
            calls["grants"] = grants
            return self

        def to_jwt(self):
            return "jwt-token"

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
    store.edit_tokens["P1"] = "tok"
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
    assert r.json() == {"url": "wss://lk.example", "token": "jwt-token", "room": f"interview-{iid}"}
    assert calls["room"].name == f"interview-{iid}"
    assert not getattr(calls["room"], "metadata", "")  # room metadata is readable by every participant
    d = calls["dispatch"]
    assert d.agent_name == "interviewer" and d.room == f"interview-{iid}"
    assert json.loads(d.metadata) == {"interview_id": iid, "language": "es"}
    assert calls["grants"].room_join is True and calls["grants"].room == f"interview-{iid}"
    assert calls["closed"]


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
    assert r.status_code == 503 and "LIVEKIT" in r.json()["detail"]


def test_voice_503_when_livekit_api_not_installed(client, monkeypatch):
    set_env(monkeypatch)
    monkeypatch.setitem(sys.modules, "livekit", None)  # makes `import livekit` raise ImportError
    monkeypatch.setitem(sys.modules, "livekit.api", None)
    iid = start(client)
    r = client.post(f"/interviews/{iid}/voice", headers=OWNER)
    assert r.status_code == 503 and "livekit-api" in r.json()["detail"]


def test_voice_503_when_livekit_call_fails(client, monkeypatch):
    set_env(monkeypatch)
    install_fake_livekit(monkeypatch)
    sys.modules["livekit.api"].LiveKitAPI.__init__ = lambda self, *a: (_ for _ in ()).throw(RuntimeError("boom"))
    iid = start(client)
    r = client.post(f"/interviews/{iid}/voice", headers=OWNER)
    assert r.status_code == 503 and "boom" not in r.text
