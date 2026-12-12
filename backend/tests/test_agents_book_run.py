"""Part 4. C10 (#297) through the real API with the fake parts: a run never sends requests."""
from fastapi.testclient import TestClient

from app.main import app
from app.platform import auth
from app.platform.store import store
from tests.test_mocks import create_profile, parse_sse, token_header

client = TestClient(app)


def test_a_run_and_rerun_recommend_without_creating_requests():
    pid, tok = create_profile(name="Agents Book")
    events = parse_sse(client.get(f"/profiles/{pid}/run").text)
    assert events[-1][0] == "done"
    matched = {d["b_id"] for n, d in events if n == "result" and d["is_match"]}
    assert matched, "the fake judge should produce at least one match"
    mine = client.get(f"/profiles/{pid}/intros", headers=token_header(tok)).json()
    assert mine == []
    assert matched <= {r.b_id for r in store.results[pid] if r.is_match}
    count = len(store.intros)
    parse_sse(client.get(f"/profiles/{pid}/run?new=1").text)
    again = client.get(f"/profiles/{pid}/intros", headers=token_header(tok)).json()
    assert len(store.intros) == count and {r["id"] for r in again} == {r["id"] for r in mine}


def test_a_seeded_runner_books_nobody():
    """#309 review (Zheng): scripts/warm.sh runs the seeded attendees before the doors open. Nobody owns them, so their
    runs match but never book a table or a stand's slot."""
    from app.platform import pipeline
    seeded = next(pid for pid, p in store.people.items() if p.source != "live" and not auth.has_owner(pid)
                  and pid in store.cards)
    before = {i.id for i in store.intros.values() if seeded in (i.from_id, i.to_id)}
    got = []
    pipeline.run(seeded, got.append, k=3, with_nova=False)
    assert any(e.type == "result" and e.data["is_match"] for e in got)
    assert {i.id for i in store.intros.values() if seeded in (i.from_id, i.to_id)} == before
