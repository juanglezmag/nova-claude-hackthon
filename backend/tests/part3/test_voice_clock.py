"""The worker's hard cap counts from the interview's start, sent in the dispatch metadata (#99 review)."""
import json

import pytest

from app.interview.worker import main as worker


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
