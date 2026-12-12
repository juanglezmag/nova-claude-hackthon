"""Part 4, #267: a run keeps only the matches Part 3's top_matches picks (3 per run); the rest stay as non-matches."""
from fastapi.testclient import TestClient

from app import matching
from app.contracts import MatchResult
from app.main import app
from app.platform.store import store
from tests.test_mocks import create_profile, parse_sse

client = TestClient(app)


def test_a_run_never_ends_with_more_matches_than_the_cap(monkeypatch):
    real = matching.decide

    def always(v, conversation_id):                       # every conversation a match, with different scores
        r = real(v, conversation_id)
        return MatchResult(**{**r.model_dump(), "is_match": True, "score": 50 + len(conversation_id) % 40})

    monkeypatch.setattr(matching, "decide", always)
    real_top = matching.top_matches
    monkeypatch.setattr(matching, "top_matches", lambda rs: real_top(rs, k=1))   # the fakes shortlist only a few
    cap = 1
    pid, _ = create_profile(name="Cap Test")
    events = parse_sse(client.get(f"/profiles/{pid}/run").text)
    assert sum(1 for n, d in events if n == "result" and d["is_match"]) > cap                # the setup
    done = [d for n, d in events if n == "done"][0]
    assert done["matches"] == cap
    saved = store.results[pid]
    assert sum(r.is_match for r in saved) == cap
    assert saved[0].is_match and saved[0].score == max(r.score for r in saved)            # the best one is kept
    assert len(saved) > cap                                  # the rest are kept, not dropped
