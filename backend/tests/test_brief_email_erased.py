"""Part 4 (#166): no brief email to a profile erased mid-run, and no erased person named in someone else's brief."""
from app.contracts import MatchResult, Person, Verdict
from app.platform import pipeline, tombstone
from app.platform.store import store


def _r(a, b):
    v = Verdict(a_id=a, b_id=b, value_for_a=4, value_for_b=4, dealbreaker_hit=False, evidence=[], first_question="q",
                reasons=[], outcome="yes")
    return MatchResult(a_id=a, b_id=b, is_match=True, score=80, verdict=v, conversation_id=f"c-{b}")


def test_no_email_when_erased_and_erased_people_left_out(monkeypatch):
    store.people["zqe1"] = Person(id="zqe1", display_name="Ana", source="live", email="ana@example.com")
    sent = []
    monkeypatch.setattr(pipeline.people, "build_brief", lambda pid, res, ppl, out: [r.b_id for r in res])
    monkeypatch.setattr(pipeline.people, "send_brief", lambda p, brief: sent.append(brief) or True)
    erased = {"zqe2"}
    monkeypatch.setattr(tombstone, "is_erased", lambda pid: pid in erased)
    try:
        assert pipeline._email_brief("zqe1", [_r("zqe1", "zqe2"), _r("zqe1", "zqe3")], []) is True
        assert sent == [["zqe3"]]
        erased.add("zqe1")
        assert pipeline._email_brief("zqe1", [_r("zqe1", "zqe3")], []) is None
        assert len(sent) == 1
    finally:
        store.people.pop("zqe1", None)
