"""Part 4, F3 (#285): per company counts for the projected screen: numbers and organiser company names only."""
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

import app.platform.admin as admin_mod
from app.contracts import MatchResult, Verdict
from app.main import app
from app.platform import events
from app.platform.models import StandInfo
from app.platform.store import store

client = TestClient(app)
URL = "/events/nova-claude-hackathon/companies"


def _mr(a, b, yes, cid):
    v = Verdict(a_id=a, b_id=b, value_for_a=3, value_for_b=3, dealbreaker_hit=False, evidence=[], first_question="",
                reasons=[])
    return MatchResult(conversation_id=cid, a_id=a, b_id=b, is_match=yes, score=80 if yes else 40, verdict=v)


@pytest.fixture
def fair(monkeypatch):
    monkeypatch.setattr(admin_mod, "CACHE_TTL", 0)
    rows = client.get("/event/attendees").json()
    k1, k2, p1 = rows[0]["id"], rows[1]["id"], rows[2]["id"]          # Karumi has two agents, Prosper one
    c1, c2 = (client.post("/events/nova-claude-hackathon/profiles", data={"consent": True, "name": n, "cv_text": "Engineer."})
              .json()["profile_id"] for n in ("Cand One", "Cand Two"))
    rec = events.get("nova-claude-hackathon")
    monkeypatch.setattr(store, "intros", {})          # C10: earlier runs in the shared store book meetings with stands
    monkeypatch.setattr(events, "stand_ids", lambda r: [k1, k2, p1])
    monkeypatch.setattr(rec, "stand_info", {k1: StandInfo(company="Karumi"), k2: StandInfo(company="Karumi"),
                                             p1: StandInfo(company="Prosper")})
    return SimpleNamespace(k1=k1, k2=k2, p1=p1, c1=c1, c2=c2)


def _by_company():
    return {r["company"]: r for r in client.get(URL).json()}


def test_candidates_count_once_and_stands_never_count(monkeypatch, fair):
    f = fair
    monkeypatch.setattr(store, "results", {
        f.c1: [_mr(f.c1, f.k1, True, "x1"), _mr(f.c1, f.k2, False, "x2"), _mr(f.c1, f.p1, True, "x3")],
        f.c2: [_mr(f.c2, f.k1, True, "x4")],
        f.k1: [_mr(f.k1, f.c1, True, "x5"),                    # the same pair run from the stand's side
               _mr(f.k1, f.p1, True, "x6")],                   # stand to stand: never a candidate
    })
    got = _by_company()
    assert got["Karumi"] == {"company": "Karumi", "agents": 2, "candidates": 2, "matches": 2, "double_yes": 0,
                             "meetings": 0}
    assert got["Prosper"]["candidates"] == 1 and got["Prosper"]["matches"] == 1
    assert list(got) == ["Karumi", "Prosper"]                  # busiest first


def test_double_yes_and_meetings(monkeypatch, fair):
    f = fair
    monkeypatch.setattr(store, "results", {f.c1: [_mr(f.c1, f.k1, True, "x1")]})
    intro = SimpleNamespace(status="accepted", from_id=f.c1, to_id=f.k1,
                            meeting=SimpleNamespace(status="confirmed", by_agents=True))
    monkeypatch.setattr(admin_mod, "_double_yes", lambda slug: [intro])
    got = _by_company()
    assert (got["Karumi"]["double_yes"], got["Karumi"]["meetings"]) == (1, 1)
    assert got["Prosper"]["double_yes"] == 0


def test_no_names_and_no_stand_without_a_company(monkeypatch, fair):
    f = fair
    rec = events.get("nova-claude-hackathon")
    monkeypatch.setattr(rec, "stand_info", {f.k1: StandInfo(company="Karumi")})     # k2 and p1 have no company
    monkeypatch.setattr(store, "results", {f.c1: [_mr(f.c1, f.k1, True, "x1"), _mr(f.c1, f.p1, True, "x2")]})
    text = client.get(URL).text
    assert [r["company"] for r in client.get(URL).json()] == ["Karumi"]
    for secret in ("Cand One", "Cand Two", f.c1, f.c2, f.k1, f.p1, store.people[f.p1].display_name):
        assert secret not in text


def test_empty_without_stands(monkeypatch):
    monkeypatch.setattr(admin_mod, "CACHE_TTL", 0)
    monkeypatch.setattr(events, "stand_ids", lambda r: [])
    assert client.get(URL).json() == []


def test_unknown_event_is_404():
    assert client.get("/events/nope-nope/companies").status_code == 404
