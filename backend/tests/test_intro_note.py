"""B8: after a double yes each side may leave a free-text way to be reached (note, 300 characters). Only the other
side reads it; it goes with the profile when it is deleted. Received pending requests carry the match id."""
import pytest
from fastapi.testclient import TestClient

from app.contracts import MatchResult, Person, Verdict
from app.main import app
from app.matching import vault
from app.platform import auth, tombstone
from app.platform import intros as intros_mod
from app.platform.store import store

client = TestClient(app)
T: dict[str, str] = {}


def h(pid):
    if pid not in T:
        T[pid] = auth.new_token(pid)
    return {"X-Edit-Token": T[pid]}


@pytest.fixture(autouse=True)
def world(monkeypatch):
    monkeypatch.setattr(store, "people", {})
    monkeypatch.setattr(store, "results", {})
    monkeypatch.setattr(store, "intros", {})
    monkeypatch.setattr(store, "edit_tokens", {})
    monkeypatch.delenv("PART3_STATE", raising=False)
    T.clear()
    vault._reset()
    tombstone._reset()
    for pid in ("A", "B", "C"):
        store.people[pid] = Person(id=pid, source="live", display_name=pid)
        h(pid)
    v = Verdict(a_id="A", b_id="B", value_for_a=4, value_for_b=4, dealbreaker_hit=False, evidence=[], first_question="q", reasons=["r"])
    store.results["A"] = [MatchResult(a_id="A", b_id="B", is_match=True, score=80, verdict=v, conversation_id="m1")]
    yield
    vault._reset()
    tombstone._reset()


def _intro(accept=True):
    iid = client.post("/matches/m1/request", json={"by": "A"}, headers=h("A")).json()["id"]
    if accept:
        assert client.post(f"/intros/{iid}/accept", json={"by": "B"}, headers=h("B")).status_code == 200
    return iid


def _note(iid, by, note):
    return client.post(f"/intros/{iid}/reveal", json={"by": by, "note": note}, headers=h(by))


def _row(pid, iid):
    return {r["id"]: r for r in client.get(f"/profiles/{pid}/intros", headers=h(pid)).json()}[iid]


def test_note_only_after_both_said_yes():
    iid = _intro(accept=False)
    for by in ("A", "B"):
        r = _note(iid, by, "me@x.com")
        assert r.status_code == 409, r.text
        assert r.json()["detail"]["code"] == "not_accepted"
    assert not store.intros[iid].notes


def test_only_the_two_parties_can_leave_a_note():
    iid = _intro()
    assert _note(iid, "C", "me@x.com").status_code in (403, 404)
    assert client.post(f"/intros/{iid}/reveal", json={"by": "B", "note": "x"}, headers=h("A")).status_code == 403
    assert not store.intros[iid].notes


def test_limit_is_300_characters_after_trimming():
    iid = _intro()
    assert _note(iid, "A", "x" * 301).status_code == 422
    assert _note(iid, "A", "  " + "x" * 300 + "\n\n ").status_code == 200
    assert _note(iid, "A", ("x" * 150 + "\n") * 2 + "y").status_code == 422
    assert intros_mod.NOTE_MAX == 300


def test_line_breaks_collapse_and_empty_clears():
    iid = _intro()
    assert _note(iid, "A", "  a@x.com \n\n\t LinkedIn/a  ").status_code == 200
    assert _row("B", iid)["note_from_them"] == "a@x.com LinkedIn/a"
    assert _note(iid, "A", "   ").status_code == 200
    assert _row("B", iid)["note_from_them"] is None


def test_only_the_other_side_sees_it_and_each_has_their_own():
    iid = _intro()
    assert _note(iid, "A", "a@x.com").status_code == 200
    assert _note(iid, "B", "Stand 12").status_code == 200
    a, b = _row("A", iid), _row("B", iid)
    assert (a["note_by_you"], a["note_from_them"]) == ("a@x.com", "Stand 12")
    assert (b["note_by_you"], b["note_from_them"]) == ("Stand 12", "a@x.com")


def test_note_does_not_clear_revealed_items():
    iid = _intro()
    assert _note(iid, "A", "a@x.com").status_code == 200
    assert _row("A", iid)["revealed_by_you"] == []


def test_deleting_a_profile_deletes_the_notes():
    iid = _intro()
    assert _note(iid, "B", "Stand 12").status_code == 200
    assert client.delete("/profiles/A", headers=h("A")).status_code in (200, 204)
    assert iid not in store.intros
    assert "Stand 12" not in str([i.model_dump() for i in store.intros.values()])


def test_received_pending_request_carries_the_match_id():
    iid = _intro(accept=False)
    row = _row("B", iid)
    assert row["direction"] == "received" and row["status"] == "requested"
    assert row["match_id"] == "m1"
    store.intros[iid] = store.intros[iid].model_copy(update={"a_id": "X", "b_id": "Y"})   # B is not in that match
    assert "match_id" not in _row("B", iid)
