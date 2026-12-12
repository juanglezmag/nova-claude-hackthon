import json

import httpx
import pytest

from app.interview import script
from app.interview.worker import main as worker


def api_with(handler):
    return worker.ApiClient("http://api", "wtok", httpx.Client(transport=httpx.MockTransport(handler)), backoff=0)


def test_parse_dispatch_metadata():
    assert worker.parse_dispatch_metadata(json.dumps({"interview_id": "abc", "language": "en"})) == ("abc", "en")
    assert worker.parse_dispatch_metadata('{"interview_id": "abc", "language": "fr"}') == ("abc", "es")
    for bad in (None, "", "nope", "{}", '{"interview_id": 3}', "[1]"):
        with pytest.raises(ValueError):
            worker.parse_dispatch_metadata(bad)


def test_instructions_reuse_the_shared_script():
    text = worker.build_instructions("en")
    assert script.script_prompt("en", "voice") in text
    assert "end_interview" in text and "voice.v1" not in text  # the header comment is stripped
    assert "AI assistant" in text
    greeting = worker.greeting_instructions("es")
    assert script.OPENING["es"] in greeting and "AI assistant" in greeting and "Spanish" in greeting


def test_end_interview_waits_for_topics_then_allows():
    n = len(script.REQUIRED)
    assert worker.end_interview_reply(0, 10, n - 1) == (False, worker.NOT_YET)
    ok, text = worker.end_interview_reply(0, 10, n, "es")
    assert ok and "goodbye in Spanish" in text and script.CLOSING["en"] not in text
    assert "goodbye in English" in worker.end_interview_reply(0, 10, n, "en")[1]
    assert worker.end_interview_reply(0, script.HARD_CAP_SECONDS, 0)[0] is True  # silent person: hard cap


def test_post_turn_sends_token_and_body():
    seen = []

    def handler(req):
        seen.append(req)
        return httpx.Response(204)

    assert api_with(handler).post_turn("i1", "user", "hello") is True
    r = seen[0]
    assert r.url.path == "/interviews/i1/transcript" and r.headers["x-worker-token"] == "wtok"
    assert json.loads(r.content) == {"role": "user", "text": "hello"}


def test_post_turn_skips_blank_and_survives_failures(caplog):
    def boom(req):
        raise httpx.ConnectError("down secret-text")

    assert api_with(lambda r: httpx.Response(204)).post_turn("i1", "user", "  ") is False
    assert api_with(boom).post_turn("i1", "user", "my secret answer") is False
    assert api_with(lambda r: httpx.Response(422)).post_turn("i1", "agent", "x") is False
    assert "secret" not in caplog.text  # never log turn text or exception messages


def test_state_counts_user_turns_and_ends_once_allowed():
    calls = []
    state = worker.InterviewState("i1", "en", api_with(lambda r: (calls.append(r), httpx.Response(204))[1]),
                                  started_at=0)
    for _ in range(len(script.REQUIRED) - 1):
        state.record("user", "answer")
        state.record("agent", "question")
    state.record("user", "   ")  # blank does not count
    assert state.try_end(now=5) == worker.NOT_YET and state.ended is False
    state.record("user", "last answer")
    assert "goodbye in English" in state.try_end(now=5) and state.ended is True
    assert len(calls) == 2 * (len(script.REQUIRED) - 1) + 1  # blank turn was not posted



def test_instructions_strip_only_a_leading_comment(monkeypatch, tmp_path):
    f = tmp_path / "v.md"
    f.write_text("<!-- header -->\nRule one <!-- keep -->\n", encoding="utf-8")
    monkeypatch.setattr(worker, "VOICE_RULES", f)
    text = worker.build_instructions("en")
    assert "header" not in text and "Rule one <!-- keep -->" in text


def test_hard_cap_due():
    assert not worker.hard_cap_due(100, 100 + script.HARD_CAP_SECONDS - 1)
    assert worker.hard_cap_due(100, 100 + script.HARD_CAP_SECONDS)


def test_worker_refuses_to_start_without_token(monkeypatch):
    monkeypatch.delenv("WORKER_TOKEN", raising=False)
    with pytest.raises(SystemExit, match="WORKER_TOKEN"):
        worker.require_worker_token()
    with pytest.raises(SystemExit):
        worker.ApiClient("http://api")
    with pytest.raises(ValueError):
        worker.ApiClient("http://api", "")


def test_post_turn_retries_once_on_5xx_and_on_transport_error():
    codes = iter([503, 204])
    assert api_with(lambda r: httpx.Response(next(codes))).post_turn("i1", "user", "a") is True

    n = {"c": 0}

    def down(req):
        n["c"] += 1
        raise httpx.ConnectError("x")

    assert api_with(down).post_turn("i1", "user", "a") is False
    assert n["c"] == 2  # one retry, then give up

    always = {"c": 0}

    def err(req):
        always["c"] += 1
        return httpx.Response(500)

    assert api_with(err).post_turn("i1", "user", "a") is False and always["c"] == 2


@pytest.mark.parametrize("code", [401, 404])
def test_post_turn_fatal_on_401_404_without_retry(code, caplog):
    n = {"c": 0}

    def handler(req):
        n["c"] += 1
        return httpx.Response(code)

    with pytest.raises(worker.FatalTranscriptError):
        api_with(handler).post_turn("i1", "user", "private words")
    assert n["c"] == 1 and "private words" not in caplog.text


def test_state_marks_failed_on_fatal_error():
    state = worker.InterviewState("i1", "es", api_with(lambda r: httpx.Response(401)), started_at=0)
    assert state.record("user", "hola") is False and state.failed is True


def test_should_leave_on_disconnect_only_for_the_interviewed_person():
    assert worker.should_leave_on_disconnect("person-P1", "person-P1") is True
    assert worker.should_leave_on_disconnect("observer", "person-P1") is False
    assert worker.should_leave_on_disconnect(None, "person-P1") is False
    assert worker.should_leave_on_disconnect("", "") is False


def test_dispatch_started_at_counts_from_interview_start():
    now = 1_000_000.0
    assert worker.dispatch_started_at(json.dumps({"interview_id": "a", "started_at": now - 120}), now) == now - 120


@pytest.mark.parametrize("raw", [None, "", "not json", "[]", '{"interview_id": "a"}', '{"started_at": "soon"}',
                                 '{"started_at": true}', '{"started_at": -5}', '{"started_at": null}'])
def test_dispatch_started_at_falls_back_to_now(raw):
    assert worker.dispatch_started_at(raw, 1_000_000.0) == 1_000_000.0


def test_dispatch_started_at_never_in_the_future():
    """Clock skew between API and worker must not stretch the hard cap."""
    assert worker.dispatch_started_at('{"started_at": 1000060.0}', 1_000_000.0) == 1_000_000.0


def test_hard_cap_from_dispatch_start_matches_api_can_end():
    now = 1_000_000.0
    started = worker.dispatch_started_at(json.dumps({"started_at": now - worker.script.HARD_CAP_SECONDS}), now)
    assert worker.hard_cap_due(started, now) and worker.script.can_end(started, now, 0)
