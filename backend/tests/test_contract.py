"""The whole backend must run end to end with stubs. Keep this green when replacing a stub."""
from fastapi.testclient import TestClient

import pytest
from pydantic import ValidationError

from app.contracts import Brief, BriefItem, OutsideItem, Person, Verdict
from app.main import app
from app.matching import decide

client = TestClient(app)


def test_health():
    assert client.get("/health").json()["ok"]


def test_end_to_end_with_stubs():
    r = client.post("/profiles", data={"consent": True, "name": "Test", "interests": "find a cofounder", "offers": "product advice", "cv_text": "PM"})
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
    created = client.post("/profiles", data={"consent": True, "name": "V", "cv_text": "x"}).json()
    pid, token = created["profile_id"], created["edit_token"]
    r = client.post(f"/profiles/{pid}/intro", files={"media": ("intro.webm", b"fake", "video/webm")},
                    headers={"X-Edit-Token": token})
    assert r.status_code == 200 and "card" in r.json()


def test_old_person_and_verdict_still_validate():
    p = Person(id="p1", source="dataset", display_name="Ana")
    assert p.email == "" and p.consent_at is None
    v = Verdict(a_id="a", b_id="b", value_for_a=3, value_for_b=3, dealbreaker_hit=False,
                evidence=[], first_question="q", reasons=[])
    assert v.outcome == "no"
    assert Verdict.model_validate(v.model_dump(exclude={"outcome"})).outcome == "no"


def test_simulated_source_and_outcome_values():
    assert Person(id="s1", source="simulated", display_name="Sim").source == "simulated"
    with pytest.raises(ValidationError):
        Verdict(a_id="a", b_id="b", value_for_a=3, value_for_b=3, dealbreaker_hit=False,
                evidence=[], first_question="q", reasons=[], outcome="maybe")


def test_brief_models_validate():
    item = BriefItem(person_id="b", display_name="Bea", headline="CTO", source="live", score=82,
                     why=["both build agents"], first_question="q", conversation_id="c1")
    brief = Brief(person_id="a", items=[item])
    assert brief.outside == []
    brief = Brief(person_id="a", items=[item],
                  outside=[OutsideItem(person_id="n1", display_name="Nora", why=["hires ML"])])
    assert Brief.model_validate(brief.model_dump()) == brief
    with pytest.raises(ValidationError):
        BriefItem(**{**item.model_dump(), "score": 101})
