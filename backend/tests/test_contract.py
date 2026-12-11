"""The whole backend must run end to end with stubs. Keep this green when replacing a stub."""
from fastapi.testclient import TestClient

from app.contracts import Verdict
from app.main import app
from app.matching import decide

client = TestClient(app)


def test_health():
    assert client.get("/health").json()["ok"]


def test_end_to_end_with_stubs():
    r = client.post("/events/nova-claude-hackathon/profiles",
                    data={"name": "Test", "email": "test@example.org", "goals": "find a cofounder", "offers": "product advice", "cv_text": "PM", "consent": "true"})
    pid = r.json()["profile_id"]
    run_id = client.post(f"/profiles/{pid}/runs").json()["run_id"]
    body = client.get(f"/runs/{run_id}/stream").text
    for ev in ("shortlist", "turn", "verdict", "result", "done"):
        assert f"event: {ev}" in body


def test_decide_rule():
    base = dict(a_id="a", b_id="b", evidence=[], first_question="q", reasons=[])
    assert decide(Verdict(value_for_a=4, value_for_b=4, dealbreaker_hit=False, **base), "c").is_match
    assert not decide(Verdict(value_for_a=5, value_for_b=1, dealbreaker_hit=False, **base), "c").is_match
    assert not decide(Verdict(value_for_a=5, value_for_b=5, dealbreaker_hit=True, **base), "c").is_match


def test_intro_updates_card():
    pid = client.post("/events/nova-claude-hackathon/profiles", data={"name": "V", "email": "v@example.org", "cv_text": "x", "consent": "true"}).json()["profile_id"]
    r = client.post(f"/profiles/{pid}/intro", files={"media": ("intro.webm", b"fake", "video/webm")})
    assert r.status_code == 200 and "agent" in r.json()
