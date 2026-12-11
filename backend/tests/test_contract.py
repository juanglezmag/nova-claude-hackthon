"""The whole backend must run end to end with stubs. Keep this green when replacing a stub."""
from fastapi.testclient import TestClient

from app.contracts import Verdict
from app.main import app
from app.matching import decide

client = TestClient(app)


def test_health():
    assert client.get("/health").json()["ok"]


def test_end_to_end_with_stubs():
    r = client.post("/profiles", data={"name": "Test", "interests": "find a cofounder", "offers": "product advice", "cv_text": "PM"})
    pid = r.json()["profile_id"]
    body = client.get(f"/profiles/{pid}/run").text
    for ev in ("shortlist", "turn", "verdict", "result", "done"):
        assert f"event: {ev}" in body
    assert len(client.get(f"/profiles/{pid}/matches").json()) >= 1


def test_decide_rule():
    base = dict(a_id="a", b_id="b", evidence=[], first_question="q", reasons=[])
    assert decide(Verdict(value_for_a=4, value_for_b=4, dealbreaker_hit=False, **base), "c").is_match
    assert not decide(Verdict(value_for_a=5, value_for_b=1, dealbreaker_hit=False, **base), "c").is_match
    assert not decide(Verdict(value_for_a=5, value_for_b=5, dealbreaker_hit=True, **base), "c").is_match


def test_intro_updates_card():
    created = client.post("/profiles", data={"name": "V", "cv_text": "x"}).json()
    pid, token = created["profile_id"], created["edit_token"]
    r = client.post(f"/profiles/{pid}/intro", files={"media": ("intro.webm", b"fake", "video/webm")},
                    headers={"X-Edit-Token": token})
    assert r.status_code == 200 and "card" in r.json()
