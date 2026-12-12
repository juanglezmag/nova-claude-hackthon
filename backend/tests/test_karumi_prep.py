"""K1: a Karumi stand's agent answers before the meeting. No network: karumi._post is faked."""
import json

import pytest

from app.platform import karumi
from app.platform.models import Intro
from app.platform.store import store
from datetime import datetime, timezone

SESSION = "https://karumi.ai/agent-demo/F9FlUYaTctq6xs/3871d3a4-605d-466c-b90f-ad70e5f06b1e"


def _reply(text):
    return {"jsonrpc": "2.0", "id": 1, "result": {"content": [{"type": "text", "text": text}]}}


def _intro(iid="i1", a="zq7", b="stand", status="accepted"):
    now = datetime.now(timezone.utc)
    i = Intro(id=iid, match_id="m", a_id=a, b_id=b, score=70, first_question="What data does the team ship?",
              from_id=a, to_id=b, status=status, created_at=now, decided_at=now)
    store.intros[iid] = i
    return i


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setenv("KARUMI_STAND_IDS", "stand")
    yield
    for k in ("i1", "i2"):
        store.intros.pop(k, None)


def test_clean_answer_drops_menu_links_and_keeps_session():
    raw = ("Karumi runs **live demos** of [your product](https://x).\n![s](https://img)\n\nWho are you?\n\n---\n"
           f"Message 1 of 40. Session: {SESSION}\n\n## Continue\n- [I'm a recruiter](https://karumi.ai/x)")
    text, session = karumi.clean_answer(raw)
    assert text == "Karumi runs live demos of your product. Who are you?"
    assert session == SESSION


def test_clean_answer_caps_length():
    text, _ = karumi.clean_answer("word " * 500)
    assert len(text) <= karumi.MAX_ANSWER + 1 and text.endswith("…")


def test_prepare_asks_in_one_session_with_role_only(monkeypatch):
    sent = []

    def fake(payload, timeout):
        sent.append(payload["params"]["arguments"])
        return _reply(f"Answer {len(sent)}.\n\n---\nSession: {SESSION}")
    monkeypatch.setattr(karumi, "_post", fake)
    _intro()
    karumi.prepare("i1")
    got = store.intros["i1"]
    assert got.prep_status == "done"
    assert [p.answer for p in got.prep] == ["Answer 1.", "Answer 2.", "Answer 3."]
    assert got.prep[0].question == "What data does the team ship?"      # the brief's first question goes first
    assert sent[0]["question"].startswith("I act for a job candidate")
    assert "session" not in sent[0] and all(s["session"] == SESSION for s in sent[1:])
    assert all("zq7" not in json.dumps(s) for s in sent)               # no id or name ever leaves


def test_first_question_only_when_candidate_is_a(monkeypatch):
    monkeypatch.setattr(karumi, "_post", lambda p, t: _reply("ok"))
    _intro(a="stand", b="zq7")                                         # first_question is for a_id, the stand here
    karumi.prepare("i1")
    assert [p.question for p in store.intros["i1"].prep] == list(karumi.DEFAULT_QUESTIONS)


def test_failure_marks_failed_and_never_raises(monkeypatch):
    def boom(payload, timeout):
        raise TimeoutError("slow")
    monkeypatch.setattr(karumi, "_post", boom)
    _intro()
    karumi.prepare("i1")
    assert store.intros["i1"].prep_status == "failed" and store.intros["i1"].prep == []


def test_error_result_counts_as_failure(monkeypatch):
    monkeypatch.setattr(karumi, "_post", lambda p, t: {"jsonrpc": "2.0", "id": 1, "result": {"isError": True, "content": []}})
    _intro()
    karumi.prepare("i1")
    assert store.intros["i1"].prep_status == "failed"


def test_off_without_stand_or_when_both_are_stands(monkeypatch):
    called = []
    monkeypatch.setattr(karumi, "_post", lambda p, t: called.append(1) or _reply("x"))
    _intro(iid="i1", a="zq7", b="other")
    karumi.prepare_soon("i1")
    karumi.prepare("i1")
    monkeypatch.setenv("KARUMI_STAND_IDS", "zq7,other")
    karumi.prepare("i1")
    assert called == [] and store.intros["i1"].prep_status == "none"


def test_not_before_double_yes(monkeypatch):
    called = []
    monkeypatch.setattr(karumi, "_post", lambda p, t: called.append(1) or _reply("x"))
    _intro(status="requested")
    karumi.prepare("i1")
    assert called == []


def test_double_yes_starts_prep_in_background(monkeypatch):
    from app.platform import intros
    started = []
    monkeypatch.setattr(karumi, "prepare", lambda iid: started.append(iid))
    _intro(iid="i2", status="requested")
    store.intros["i2"] = store.intros["i2"].model_copy(update={"from_id": "zq7", "to_id": "stand"})
    intros.accept("i2", "stand")
    import time
    for _ in range(50):
        if started:
            break
        time.sleep(0.01)
    assert started == ["i2"] and store.intros["i2"].prep_status == "pending"
