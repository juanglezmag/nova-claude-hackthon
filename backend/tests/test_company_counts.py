"""Part 4, F3 (#285): per company counts for the projected screen: numbers and company names only."""
from fastapi.testclient import TestClient

from app.contracts import MatchResult, Verdict
from app.main import app
from app.platform import events
from app.platform.models import StandInfo
from app.platform.store import store

client = TestClient(app)


def test_counts_per_company_without_candidate_data(monkeypatch):
    rows = client.get("/event/attendees").json()
    s1, s2 = rows[0]["id"], rows[1]["id"]
    c1, c2 = (client.post("/events/nova-claude-hackathon/profiles", data={"name": n, "cv_text": "Engineer."})
              .json()["profile_id"] for n in ("Cand One", "Cand Two"))
    rec = events.get("nova-claude-hackathon")
    monkeypatch.setattr(events, "stand_ids", lambda r: [s1, s2])
    monkeypatch.setattr(rec, "stand_info", {s1: StandInfo(company="Karumi"), s2: StandInfo(company="Karumi")})
    def v(a, b):
        return Verdict(a_id=a, b_id=b, value_for_a=3, value_for_b=3, dealbreaker_hit=False, evidence=[],
                       first_question="", reasons=[])

    fake = {c1: [MatchResult(conversation_id="x1", a_id=c1, b_id=s1, is_match=True, score=80, verdict=v(c1, s1)),
                 MatchResult(conversation_id="x2", a_id=c1, b_id=s2, is_match=False, score=40, verdict=v(c1, s2))],
            c2: [MatchResult(conversation_id="x3", a_id=c2, b_id=s1, is_match=True, score=70, verdict=v(c2, s1))]}
    monkeypatch.setattr(store, "results", fake)
    monkeypatch.setattr(store, "intros", {})          # C10: earlier runs in the shared store book meetings with stands
    got = client.get("/events/nova-claude-hackathon/companies").json()
    assert got == [{"company": "Karumi", "agents": 2, "candidates": 2, "matches": 2, "double_yes": 0, "meetings": 0}]
    text = str(got)
    assert c1 not in text and c2 not in text and s1 not in text


def test_unknown_event_is_404():
    assert client.get("/events/nope-nope/companies").status_code == 404
