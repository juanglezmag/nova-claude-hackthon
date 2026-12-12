"""Guards on sign-up and intro, and a signature check that keeps the fakes honest once the parts are real."""
import inspect

import pytest
from fastapi.testclient import TestClient

from app import agents, interview, people
from app.contracts import IntroResult
from app.main import LIMITS, app
from app.platform import fakes, parts
from app.platform.store import store

client = TestClient(app)


@pytest.fixture(autouse=True)
def all_mocked():
    parts.apply_mocks("all")
    yield
    parts.apply_mocks("all")


def new_profile():
    r = client.post("/profiles", data={"consent": True, "name": "Guard", "cv_text": "PM"})
    assert r.status_code == 200
    return r.json()["profile_id"], {"X-Edit-Token": r.json()["edit_token"]}


@pytest.mark.parametrize("group,name", [(g, n) for g, (_, names) in parts.GROUPS.items() for n in names])
def test_fakes_keep_the_real_signatures(group, name):
    """If a part renames a parameter of its public function, CI goes red here, even though tests run on fakes."""
    real = inspect.signature(parts.real(group, name))
    fake = inspect.signature(getattr(fakes, name))
    assert list(real.parameters) == list(fake.parameters)


def test_parsed_cv_is_capped(monkeypatch):
    monkeypatch.setattr(people, "parse_cv", lambda data: "x" * 50_000)
    r = client.post("/profiles", data={"consent": True, "name": "Long CV"}, files={"cv": ("cv.pdf", b"%PDF", "application/pdf")})
    assert r.status_code == 200
    assert len(store.people[r.json()["profile_id"]].cv_text) == LIMITS["cv_text"]


def test_token_in_query_string_is_ignored():
    pid, headers = new_profile()
    token = headers["X-Edit-Token"]
    assert "private_goal" not in client.get(f"/profiles/{pid}/card", params={"token": token}).json()
    r = client.post(f"/profiles/{pid}/intro", params={"token": token}, files={"media": ("i.webm", b"x", "video/webm")})
    assert r.status_code == 403


def test_unreadable_recording_is_422_and_changes_nothing(monkeypatch):
    pid, headers = new_profile()
    before = (store.people[pid], store.cards[pid])

    def boom(data, mime):
        raise ValueError("bad audio")

    monkeypatch.setattr(interview, "intro_from_media", boom)
    r = client.post(f"/profiles/{pid}/intro", headers=headers, files={"media": ("i.webm", b"x", "video/webm")})
    assert r.status_code == 422 and "bad audio" not in r.text
    assert (store.people[pid], store.cards[pid]) == before


def test_card_failure_on_intro_is_502_and_changes_nothing(monkeypatch):
    pid, headers = new_profile()
    before = (store.people[pid], store.cards[pid])
    monkeypatch.setattr(interview, "intro_from_media", lambda d, m: IntroResult(transcript="hello", style="calm"))

    def boom(p):
        raise RuntimeError("claude down")

    monkeypatch.setattr(agents, "build_card", boom)
    r = client.post(f"/profiles/{pid}/intro", headers=headers, files={"media": ("i.webm", b"x", "video/webm")})
    assert r.status_code == 502 and "claude down" not in r.text
    assert (store.people[pid], store.cards[pid]) == before


def test_empty_second_intro_keeps_the_first(monkeypatch):
    pid, headers = new_profile()
    files = {"media": ("i.webm", b"x", "video/webm")}
    monkeypatch.setattr(interview, "intro_from_media", lambda d, m: IntroResult(transcript="I build fintech", style="direct"))
    assert client.post(f"/profiles/{pid}/intro", headers=headers, files=files).status_code == 200
    monkeypatch.setattr(interview, "intro_from_media", lambda d, m: IntroResult(transcript="", style=""))
    assert client.post(f"/profiles/{pid}/intro", headers=headers, files=files).status_code == 200
    assert store.people[pid].intro_transcript == "I build fintech"
    assert store.people[pid].intro_style == "direct"
