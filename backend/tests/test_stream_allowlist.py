"""The live stream carries only the public verdict fields (Part 3 decision on #47, PR #60): never evidence quotes or
whether a dealbreaker was hit, live or replayed. /matches keeps the full MatchResult (owner only with PR #76)."""
from app import matching
from app.contracts import Verdict
from app.platform import pipeline
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
SECRET = "SECRET-QUOTE-from-the-private-goal"


def test_verdict_and_result_events_never_carry_evidence_or_dealbreakers(monkeypatch):
    real = matching.judge

    def judge(conv, a, b):
        v = real(conv, a, b)
        return v.model_copy(update={"evidence": [SECRET], "dealbreaker_hit": False})

    monkeypatch.setattr(matching, "judge", judge)
    pid = client.post("/profiles", data={"consent": True, "name": "Allow", "interests": "cofounder", "cv_text": "PM"}).json()["profile_id"]
    events = []
    pipeline.run(pid, emit=events.append, k=3, with_nova=False)
    streamed = [e for e in events if e.type in ("verdict", "result")]
    assert streamed
    for e in streamed:
        assert SECRET not in str(e.data)
        v = e.data if e.type == "verdict" else e.data["verdict"]
        assert "evidence" not in v and "dealbreaker_hit" not in v
        assert set(v) - {"with"} <= set(pipeline.VERDICT_PUBLIC)
        assert {"a_id", "b_id", "reasons", "first_question"} <= set(v)
    r = next(e for e in streamed if e.type == "result").data
    assert {"is_match", "score", "conversation_id", "with"} <= set(r)


def test_public_verdict_keeps_outcome_when_the_contract_has_it():
    v = Verdict(a_id="a", b_id="b", value_for_a=4, value_for_b=3, dealbreaker_hit=True, evidence=["q"],
                first_question="fq", reasons=["r"])
    d = pipeline._public_verdict(v)
    assert d == {k: x for k, x in v.model_dump().items() if k in pipeline.VERDICT_PUBLIC}
    assert "evidence" not in d and "dealbreaker_hit" not in d
    assert ("outcome" in d) == ("outcome" in v.model_dump())          # passes before and after the contract adds it


def test_replay_of_a_run_saved_with_full_verdicts_is_filtered():
    import json
    import uuid

    from app.contracts import now
    from app.platform import runs as runlog
    from app.platform.store import store
    rid = "run_old_" + uuid.uuid4().hex[:6]
    runlog.begin(store.db, rid, "me", 5, False)
    full = {"a_id": "a", "b_id": "b", "value_for_a": 4, "value_for_b": 4, "dealbreaker_hit": True,
            "evidence": [SECRET], "first_question": "fq", "reasons": ["r"]}
    rows = [("verdict", {**full, "with": "b"}),
            ("result", {"a_id": "a", "b_id": "b", "is_match": True, "score": 80, "conversation_id": "c", "verdict": full}),
            ("done", {"matches": 1, "errors": 0})]
    for seq, (t_, d) in enumerate(rows, 1):
        store.db.x("INSERT INTO run_events(run_id, seq, type, data, at) VALUES(?,?,?,?,?)",
                   (rid, seq, t_, json.dumps(d), now().isoformat()))
    store.db.x("UPDATE runs SET status='done', finished_at=? WHERE id=?", (now().isoformat(), rid))
    text = client.get(f"/runs/{rid}/stream").text
    assert "event: verdict" in text and "event: result" in text
    assert SECRET not in text and "dealbreaker_hit" not in text


def test_live_stream_over_http_carries_no_evidence(monkeypatch):
    real = matching.judge
    monkeypatch.setattr(matching, "judge", lambda c, a, b: real(c, a, b).model_copy(update={"evidence": [SECRET]}))
    pid = client.post("/profiles", data={"consent": True, "name": "Http", "interests": "cofounder", "cv_text": "PM"}).json()["profile_id"]
    text = client.get(f"/profiles/{pid}/run").text
    assert "event: result" in text and SECRET not in text and "dealbreaker_hit" not in text
