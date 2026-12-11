import json

import httpx
import pytest

from app.interview import script
from app.interview.worker import main as worker


def api_with(handler):
    return worker.ApiClient("http://api", "wtok", httpx.Client(transport=httpx.MockTransport(handler)))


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
    assert script.OPENING["es"] in worker.greeting_instructions("es")


def test_end_interview_waits_for_topics_then_allows():
    n = len(script.REQUIRED)
    assert worker.end_interview_reply(0, 10, n - 1) == (False, worker.NOT_YET)
    assert worker.end_interview_reply(0, 10, n)[0] is True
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
    assert api_with(lambda r: httpx.Response(401)).post_turn("i1", "agent", "x") is False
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
    assert state.try_end(now=5) == script.CLOSING["en"] and state.ended is True
    assert len(calls) == 2 * (len(script.REQUIRED) - 1) + 1  # blank turn was not posted

