"""Part 4. Meetings after a double yes: propose when and where, the other side confirms; both see it in their intros."""
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.contracts import MatchResult, Person, Verdict
from app.main import app
from app.platform import auth
from app.platform.store import store

client = TestClient(app)
TOKENS: dict[str, str] = {}


@pytest.fixture(autouse=True)
def fresh_store(monkeypatch):
    for name in ("people", "results", "intros", "edit_tokens"):
        monkeypatch.setattr(store, name, {})
    TOKENS.clear()
    yield


def owner(pid):
    if pid not in TOKENS:
        TOKENS[pid] = auth.new_token(pid)
    return {"X-Edit-Token": TOKENS[pid]}


def person(pid, live=True):
    store.people[pid] = Person(id=pid, source="live" if live else "simulated", display_name=pid.title())
    if live:
        owner(pid)


def accepted_intro(a="ana", b="bruno", b_live=True) -> str:
    person(a)
    person(b, live=b_live)
    v = Verdict(a_id=a, b_id=b, value_for_a=4, value_for_b=4, dealbreaker_hit=False, evidence=["q"],
                first_question="What do you build?", reasons=["fit"])
    store.results[a] = [MatchResult(a_id=a, b_id=b, is_match=True, score=80, verdict=v, conversation_id="m1")]
    iid = client.post("/matches/m1/request", json={"by": a}, headers=owner(a)).json()["id"]
    if b_live:
        assert client.post(f"/intros/{iid}/accept", json={"by": b}, headers=owner(b)).status_code == 200
    return iid


def soon(hours=2) -> str:
    return (datetime.now(timezone.utc) + timedelta(hours=hours)).astimezone(timezone(timedelta(hours=1))).isoformat()


def propose(iid, by, at=None, place="Stand 12"):
    return client.post(f"/intros/{iid}/meeting", json={"by": by, "at": at or soon(), "place": place}, headers=owner(by))


def mine(pid):
    return {r["id"]: r for r in client.get(f"/profiles/{pid}/intros", headers=owner(pid)).json()}


def test_propose_then_the_other_side_confirms_and_both_see_it():
    iid = accepted_intro()
    r = propose(iid, "ana", place="  Coffee   bar ")
    assert r.status_code == 200, r.text
    assert r.json()["meeting"]["status"] == "proposed" and r.json()["meeting"]["proposed_by_you"] is True
    assert r.json()["meeting"]["place"] == "Coffee bar"
    seen = mine("bruno")[iid]["meeting"]
    assert seen["status"] == "proposed" and seen["proposed_by_you"] is False
    c = client.post(f"/intros/{iid}/meeting/confirm", json={"by": "bruno"}, headers=owner("bruno"))
    assert c.status_code == 200 and c.json()["meeting"]["status"] == "confirmed"
    assert mine("ana")[iid]["meeting"]["status"] == "confirmed"


def test_proposer_cannot_confirm_and_a_change_goes_back_to_proposed():
    iid = accepted_intro()
    propose(iid, "ana")
    r = client.post(f"/intros/{iid}/meeting/confirm", json={"by": "ana"}, headers=owner("ana"))
    assert r.status_code == 403 and r.json()["detail"]["code"] == "wrong_side"
    client.post(f"/intros/{iid}/meeting/confirm", json={"by": "bruno"}, headers=owner("bruno"))
    r = propose(iid, "bruno", place="Stand 3")
    assert r.json()["meeting"]["status"] == "proposed"
    assert mine("ana")[iid]["meeting"]["place"] == "Stand 3"


def test_fictional_attendee_confirms_at_once():
    iid = accepted_intro(b="sim1", b_live=False)
    assert propose(iid, "ana").json()["meeting"]["status"] == "confirmed"


def test_only_after_a_double_yes_and_only_the_two_people():
    for pid in ("ana", "bruno", "eve"):
        person(pid)
    v = Verdict(a_id="ana", b_id="bruno", value_for_a=4, value_for_b=4, dealbreaker_hit=False, evidence=["q"],
                first_question="?", reasons=["fit"])
    store.results["ana"] = [MatchResult(a_id="ana", b_id="bruno", is_match=True, score=80, verdict=v, conversation_id="m1")]
    iid = client.post("/matches/m1/request", json={"by": "ana"}, headers=owner("ana")).json()["id"]
    r = propose(iid, "ana")
    assert r.status_code == 409 and r.json()["detail"]["code"] == "not_accepted"
    client.post(f"/intros/{iid}/accept", json={"by": "bruno"}, headers=owner("bruno"))
    r = propose(iid, "eve")
    assert r.status_code == 404                                         # not theirs: same answer as unknown
    assert propose("nope", "ana").status_code == 404


def test_needs_the_token_of_by():
    iid = accepted_intro()
    r = client.post(f"/intros/{iid}/meeting", json={"by": "ana", "at": soon(), "place": "x"}, headers=owner("bruno"))
    assert r.status_code == 403


@pytest.mark.parametrize("at,place,code", [
    (None, "", "bad_place"),
    (None, "x" * 121, "bad_place"),
    ("2026-12-13T11:30:00", "Stand 1", "bad_time"),                    # no timezone
    ("2001-01-01T10:00:00+01:00", "Stand 1", "bad_time"),              # past
])
def test_bad_input(at, place, code):
    iid = accepted_intro()
    r = propose(iid, "ana", at=at, place=place)
    assert r.status_code == 422 and r.json()["detail"]["code"] == code


def test_confirm_without_proposal():
    iid = accepted_intro()
    r = client.post(f"/intros/{iid}/meeting/confirm", json={"by": "bruno"}, headers=owner("bruno"))
    assert r.status_code == 409 and r.json()["detail"]["code"] == "no_meeting"


def test_rows_without_a_meeting_say_so():
    iid = accepted_intro()
    assert mine("ana")[iid]["meeting"] is None


def confirm(iid, by, at=None):
    body = {"by": by} if at is None else {"by": by, "at": at}
    return client.post(f"/intros/{iid}/meeting/confirm", json=body, headers=owner(by))


def test_confirm_refuses_a_time_that_changed_meanwhile():
    iid = accepted_intro()
    seen = propose(iid, "ana", at=soon(2)).json()["meeting"]["at"]
    propose(iid, "ana", at=soon(5))                                   # Ana moves it while Bruno looks
    r = confirm(iid, "bruno", at=seen)
    assert r.status_code == 409 and r.json()["detail"]["code"] == "meeting_changed"
    assert mine("bruno")[iid]["meeting"]["status"] == "proposed"
    now_at = mine("bruno")[iid]["meeting"]["at"]
    assert confirm(iid, "bruno", at=now_at).json()["meeting"]["status"] == "confirmed"


def test_confirm_twice_is_fine_and_a_third_person_gets_404():
    iid = accepted_intro()
    propose(iid, "ana")
    assert confirm(iid, "bruno").status_code == 200
    assert confirm(iid, "bruno").json()["meeting"]["status"] == "confirmed"
    person("eve")
    assert confirm(iid, "eve").status_code == 404


def test_fictional_side_does_not_confirm_when_unowned_answer_is_none(monkeypatch):
    monkeypatch.setenv("UNOWNED_ANSWER", "none")
    person("ana")
    person("sim1", live=False)
    v = Verdict(a_id="ana", b_id="sim1", value_for_a=4, value_for_b=4, dealbreaker_hit=False, evidence=["q"],
                first_question="?", reasons=["fit"])
    store.results["ana"] = [MatchResult(a_id="ana", b_id="sim1", is_match=True, score=80, verdict=v, conversation_id="m1")]
    iid = client.post("/matches/m1/request", json={"by": "ana"}, headers=owner("ana")).json()["id"]
    store.intros[iid] = store.intros[iid].model_copy(update={"status": "accepted"})
    assert propose(iid, "ana").json()["meeting"]["status"] == "proposed"


def test_time_limits():
    iid = accepted_intro()
    far = (datetime.now(timezone.utc) + timedelta(days=61)).isoformat()
    just_past = (datetime.now(timezone.utc) - timedelta(minutes=30)).isoformat()
    assert propose(iid, "ana", at=far).json()["detail"]["code"] == "bad_time"
    assert propose(iid, "ana", at=just_past).status_code == 200


def test_deleting_the_other_profile_removes_the_meeting():
    iid = accepted_intro()
    propose(iid, "ana")
    assert client.delete("/profiles/bruno", headers=owner("bruno")).status_code == 204
    assert iid not in mine("ana")
