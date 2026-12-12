"""K1: a Karumi stand's agent answers before the meeting. No network: karumi._post is faked."""
import json
import time
from datetime import datetime, timedelta, timezone

import pytest

from app.platform import intros, karumi
from app.platform.models import Intro, Meeting
from app.platform.store import store

SESSION = "https://karumi.ai/agent-demo/F9FlUYaTctq6xs/3871d3a4-605d-466c-b90f-ad70e5f06b1e"
SECRET = "wants to leave Acme quietly, minimum 90k"


def _reply(text):
    return {"jsonrpc": "2.0", "id": 1, "result": {"content": [{"type": "text", "text": text}]}}


def _intro(iid="i1", a="zq7", b="stand", status="accepted", **kw):
    now = datetime.now(timezone.utc)
    i = Intro(id=iid, match_id="m", a_id=a, b_id=b, score=70, first_question=f"Ask about {SECRET}",
              from_id=a, to_id=b, status=status, created_at=now, decided_at=now, **kw)
    store.intros[iid] = i
    return i


def _wait(cond):
    for _ in range(200):
        if cond():
            return True
        time.sleep(0.01)
    return False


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


def test_prepare_asks_fixed_questions_in_one_session_and_sends_nothing_private(monkeypatch):
    sent = []

    def fake(payload, timeout):
        sent.append(payload["params"]["arguments"])
        return _reply(f"Answer {len(sent)}.\n\n---\nSession: {SESSION}")
    monkeypatch.setattr(karumi, "_post", fake)
    store.people.pop("zq7", None)
    _intro()
    karumi.prepare("i1")
    got = store.intros["i1"]
    assert got.prep_status == "done"
    assert [p.answer for p in got.prep] == ["Answer 1.", "Answer 2.", "Answer 3."]
    assert [p.question for p in got.prep] == list(karumi.QUESTIONS)
    assert sent[0]["question"].startswith(karumi.ROLE)
    assert "session" not in sent[0] and all(s["session"] == SESSION for s in sent[1:])
    out = json.dumps(sent)
    assert "zq7" not in out and "Acme" not in out and "90k" not in out      # no id, no card, no match text


def test_partial_failure_keeps_what_came_back(monkeypatch):
    calls = []

    def fake(payload, timeout):
        calls.append(1)
        if len(calls) == 2:
            raise TimeoutError("slow")
        return _reply(f"A{len(calls)}\n---\nSession: {SESSION}")
    monkeypatch.setattr(karumi, "_post", fake)
    _intro()
    karumi.prepare("i1")
    got = store.intros["i1"]
    assert got.prep_status == "done" and [p.answer for p in got.prep] == ["A1"] and len(calls) == 2


def test_total_failure_marks_failed_and_never_raises(monkeypatch):
    monkeypatch.setattr(karumi, "_post", lambda p, t: (_ for _ in ()).throw(TimeoutError("slow")))
    _intro()
    karumi.prepare("i1")
    assert store.intros["i1"].prep_status == "failed" and store.intros["i1"].prep == []


def test_error_result_counts_as_failure(monkeypatch):
    monkeypatch.setattr(karumi, "_post", lambda p, t: {"jsonrpc": "2.0", "id": 1, "result": {"isError": True, "content": []}})
    _intro()
    karumi.prepare("i1")
    assert store.intros["i1"].prep_status == "failed"


def test_store_failure_in_the_thread_never_raises(monkeypatch):
    monkeypatch.setattr(karumi, "_post", lambda p, t: _reply("ok"))
    _intro()

    def broken(*a, **k):
        raise OSError("disk full")
    monkeypatch.setattr(intros, "update_prep", broken)
    karumi.prepare("i1")                                                 # must not raise


def test_deadline_stops_asking(monkeypatch):
    monkeypatch.setattr(karumi, "DEADLINE_S", 0.5)
    calls = []

    def slow(payload, timeout):
        calls.append(timeout)
        time.sleep(0.4)
        return _reply("x")
    monkeypatch.setattr(karumi, "_post", slow)
    _intro()
    karumi.prepare("i1")
    assert len(calls) < len(karumi.QUESTIONS) and all(t <= 0.5 for t in calls)


def test_meeting_set_during_prep_is_kept(monkeypatch):
    now = datetime.now(timezone.utc)

    def fake(payload, timeout):                                          # a meeting lands while Karumi answers
        cur = store.intros["i1"]
        m = Meeting(at=now + timedelta(hours=1), place="Stand 12", proposed_by="zq7", status="proposed", updated_at=now)
        intros.update_prep("i1")                                         # no-op write under the same lock
        store.intros["i1"] = cur.model_copy(update={"meeting": m})
        return _reply("ok")
    monkeypatch.setattr(karumi, "_post", fake)
    _intro()
    karumi.prepare("i1")
    got = store.intros["i1"]
    assert got.meeting is not None and got.meeting.place == "Stand 12" and got.prep_status == "done"


def test_off_without_stand_or_when_both_are_stands(monkeypatch):
    called = []
    monkeypatch.setattr(karumi, "_post", lambda p, t: called.append(1) or _reply("x"))
    _intro(a="zq7", b="other")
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


def test_accept_runs_prep_end_to_end(monkeypatch):
    monkeypatch.setattr(karumi, "_post", lambda p, t: _reply(f"ok\n---\nSession: {SESSION}"))
    _intro(iid="i2", status="requested")
    out = intros.accept("i2", "stand")
    assert out.status == "accepted"
    assert _wait(lambda: store.intros["i2"].prep_status == "done")
    assert len(store.intros["i2"].prep) == 3


def test_accept_survives_a_broken_prep_start(monkeypatch):
    def boom(iid):
        raise RuntimeError("cannot start thread")
    monkeypatch.setattr(karumi, "prepare_soon", boom)
    _intro(iid="i2", status="requested")
    assert intros.accept("i2", "stand").status == "accepted"


def test_row_shows_prep_only_when_there_is_some_and_stale_pending_reads_failed():
    from app.main import _row
    _intro()
    assert "prep" not in _row(store.intros["i1"], "zq7")
    old = datetime.now(timezone.utc) - timedelta(seconds=karumi.STALE_S + 5)
    store.intros["i1"] = store.intros["i1"].model_copy(update={"prep_status": "pending", "decided_at": old})
    row = _row(store.intros["i1"], "zq7")
    assert row["prep_status"] == "failed" and row["prep"] == []


def test_old_rows_without_prep_fields_load():
    raw = {"id": "x", "match_id": "m", "a_id": "a", "b_id": "b", "score": 1, "first_question": "", "from_id": "a",
           "to_id": "b", "status": "accepted", "created_at": "2026-12-12T10:00:00Z"}
    i = Intro.model_validate(raw)
    assert i.prep == [] and i.prep_status == "none"


class _Resp:
    def __init__(self, chunks, ctype="application/json", status=200):
        self.chunks, self.headers, self.status = chunks, {"content-type": ctype}, status

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def raise_for_status(self):
        if self.status >= 400:
            raise RuntimeError(f"http {self.status}")

    def iter_bytes(self):
        yield from self.chunks


def test_post_reads_json_and_sse(monkeypatch):
    body = json.dumps(_reply("hi")).encode()
    monkeypatch.setattr(karumi.httpx, "stream", lambda *a, **k: _Resp([body[:10], body[10:]]))
    assert karumi._post({}, 5)["result"]["content"][0]["text"] == "hi"
    sse = b"event: message\ndata: " + body + b"\n\n"
    monkeypatch.setattr(karumi.httpx, "stream", lambda *a, **k: _Resp([sse], "text/event-stream"))
    assert karumi._post({}, 5)["result"]["content"][0]["text"] == "hi"


def test_post_refuses_large_answers_and_http_errors(monkeypatch):
    monkeypatch.setattr(karumi.httpx, "stream", lambda *a, **k: _Resp([b"x" * (karumi.MAX_BYTES + 1)]))
    with pytest.raises(RuntimeError):
        karumi._post({}, 5)
    monkeypatch.setattr(karumi.httpx, "stream", lambda *a, **k: _Resp([b"{}"], status=503))
    with pytest.raises(RuntimeError):
        karumi._post({}, 5)
