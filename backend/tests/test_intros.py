"""Double-yes introductions: request, crossed request, accept, decline, caps, errors, listing.

Intro ids come from the request response; accept and decline take that id. Each test gets fresh
store dicts through monkeypatch, so no state leaks between tests. Matches are built by hand:
the pipeline stubs never produce is_match=True.
"""
import threading
import time

import pytest
from fastapi.testclient import TestClient

from app.contracts import MatchResult, Person, Verdict
from app.main import app
from app.platform import auth, intros
from app.platform.store import store

client = TestClient(app)

BASE_KEYS = {"id", "other_id", "other_name", "direction", "status", "created_at", "decided_at"}
NAMES = {"A": "Ana", "B": "Bruno"}
HEADLINES = {"A": "Ana headline", "B": "Bruno headline"}


@pytest.fixture(autouse=True)
def fresh_store(monkeypatch):
    monkeypatch.setattr(store, "people", {})
    monkeypatch.setattr(store, "results", {})
    monkeypatch.setattr(store, "intros", {})
    monkeypatch.setattr(store, "edit_tokens", {})
    TOKENS.clear()
    yield


TOKENS: dict[str, str] = {}


def as_owner(pid):
    """The X-Edit-Token header of pid, as its own browser would send it."""
    if pid not in TOKENS:
        TOKENS[pid] = auth.new_token(pid)
    return {"X-Edit-Token": TOKENS[pid]}


def add_person(pid, name=None, headline=None):
    p = Person(id=pid, source="nova", display_name=name or pid,
               headline=headline if headline is not None else f"{pid} headline")
    store.people[pid] = p
    as_owner(pid)                                   # a live profile: someone holds its token
    return p


def make_match(mid, a, b, is_match=True, score=80, question=None):
    verdict = Verdict(a_id=a, b_id=b, value_for_a=4, value_for_b=4, dealbreaker_hit=False,
                      evidence=["quote"], first_question=question or f"What do you build, {b}?", reasons=["fit"])
    return MatchResult(a_id=a, b_id=b, is_match=is_match, score=score, verdict=verdict, conversation_id=mid)


def add_match(mid, a, b, is_match=True, score=80, question=None):
    for pid in (a, b):
        if pid not in store.people:
            add_person(pid)
    m = make_match(mid, a, b, is_match, score, question)
    store.results.setdefault(a, []).append(m)
    return m


def ask(mid, by):
    return client.post(f"/matches/{mid}/request", json={"by": by}, headers=as_owner(by))


def answer(iid, action, by):
    return client.post(f"/intros/{iid}/{action}", json={"by": by}, headers=as_owner(by))


def listing(pid):
    return {row["id"]: row for row in client.get(f"/profiles/{pid}/intros", headers=as_owner(pid)).json()}


def setup_cap_target(n):
    """Person C (named Carla) and n people A1..An, each with a match m1..mn against C."""
    add_person("C", name="Carla")
    for i in range(1, n + 1):
        add_person(f"A{i}")
        add_match(f"m{i}", f"A{i}", "C")


def fill_cap_of_c():
    ids = []
    for i in range(1, 5):
        r = ask(f"m{i}", f"A{i}")
        assert r.status_code == 200
        ids.append(r.json()["id"])
    return ids


# --- double yes and listing visibility -------------------------------------

@pytest.mark.parametrize("requester, responder", [("A", "B"), ("B", "A")])
def test_double_yes_listing_for_both_sides(requester, responder):
    # Match a_id is always A; the parametrize flips who asks, so both sides of the match are covered.
    add_person("A", name=NAMES["A"], headline=HEADLINES["A"])
    add_person("B", name=NAMES["B"], headline=HEADLINES["B"])
    add_match("m1", "A", "B", score=87, question="What do you build, B?")

    r = ask("m1", requester)
    assert r.status_code == 200
    assert r.json()["status"] == "requested"
    iid = r.json()["id"]

    # Before acceptance: the sender sees match_id; the receiver does not. No headline, score or question.
    pre_sent = listing(requester)[iid]
    pre_recv = listing(responder)[iid]
    assert pre_sent["direction"] == "sent" and pre_sent["status"] == "requested"
    assert pre_recv["direction"] == "received" and pre_recv["status"] == "requested"
    assert set(pre_sent) == BASE_KEYS | {"match_id"}
    assert set(pre_recv) == BASE_KEYS
    assert pre_sent["other_name"] == NAMES[responder]
    assert pre_recv["other_name"] == NAMES[requester]

    r = answer(iid, "accept", responder)
    assert r.status_code == 200
    assert r.json()["status"] == "accepted"

    # After acceptance: both see match_id, headline and score of the other person.
    # first_question only goes to the side that is a_id of the match (A).
    for pid in ("A", "B"):
        other = "B" if pid == "A" else "A"
        row = listing(pid)[iid]
        assert row["status"] == "accepted"
        assert row["direction"] == ("sent" if pid == requester else "received")
        assert row["other_id"] == other
        assert row["other_name"] == NAMES[other]
        assert row["match_id"] == "m1"
        assert row["headline"] == HEADLINES[other]
        assert row["score"] == 87
        if pid == "A":
            assert row["first_question"] == "What do you build, B?"
            assert set(row) == BASE_KEYS | {"match_id", "headline", "score", "first_question", "revealed_by_you", "revealed_by_them", "can_reveal", "meeting"}
        else:
            assert "first_question" not in row
            assert set(row) == BASE_KEYS | {"match_id", "headline", "score", "revealed_by_you", "revealed_by_them", "can_reveal", "meeting"}


def test_empty_headline_is_returned_as_empty_string():
    add_person("A", name="Ana")
    add_person("B", name="Bruno", headline="")
    add_match("m1", "A", "B")
    iid = ask("m1", "A").json()["id"]
    assert answer(iid, "accept", "B").status_code == 200
    row = listing("A")[iid]
    assert "headline" in row
    assert row["headline"] == ""


def test_listing_of_unknown_person_is_empty():
    assert client.get("/profiles/nobody/intros", headers=as_owner("nobody")).json() == []


# --- crossed requests --------------------------------------------------------

def test_crossed_request_accepts_existing_intro():
    add_person("A", name="Ana")
    add_person("B", name="Bruno")
    add_match("m1", "A", "B")
    add_match("m2", "B", "A")

    iid = ask("m1", "A").json()["id"]
    r = ask("m2", "B")
    assert r.status_code == 200
    assert r.json()["id"] == iid
    assert r.json()["status"] == "accepted"
    assert len(store.intros) == 1
    assert listing("A")[iid]["status"] == "accepted"
    assert listing("B")[iid]["status"] == "accepted"


def test_crossed_request_ignores_cap_of_the_receiver():
    # A already has 4 pending requests received from X1..X4. The crossed request still goes through.
    add_person("A", name="Ana")
    add_person("B", name="Bruno")
    for i in range(1, 5):
        add_person(f"X{i}")
        add_match(f"x{i}", f"X{i}", "A")
        assert ask(f"x{i}", f"X{i}").status_code == 200
    add_match("m1", "A", "B")
    add_match("m2", "B", "A")

    iid = ask("m1", "A").json()["id"]
    r = ask("m2", "B")
    assert r.status_code == 200
    assert r.json()["status"] == "accepted"
    assert r.json()["id"] == iid
    assert len(store.intros) == 5

    # Sanity: a fresh request to A from someone else is still blocked by the cap.
    add_person("X5", name="Xavier")
    add_match("x5", "X5", "A")
    r = ask("x5", "X5")
    assert r.status_code == 409
    assert r.json()["detail"]["code"] == "cap_reached"


def test_repeat_after_crossed_request_returns_the_same_accepted_intro():
    add_match("m1", "A", "B")
    add_match("m2", "B", "A")
    iid = ask("m1", "A").json()["id"]
    ask("m2", "B")
    r = ask("m2", "A")                                   # C10: an accepted pair answers with its intro, never a second one
    assert r.status_code == 200
    assert r.json()["id"] == iid and r.json()["status"] == "accepted"
    assert len(store.intros) == 1


@pytest.mark.parametrize("mid, by", [("m1", "A"), ("m2", "B")])
def test_declined_pair_cannot_ask_again_from_either_side(mid, by):
    add_match("m1", "A", "B")
    add_match("m2", "B", "A")
    iid = ask("m1", "A").json()["id"]
    assert answer(iid, "decline", "B").status_code == 200

    r = ask(mid, by)
    assert r.status_code == 409
    assert r.json()["detail"]["code"] == "already_requested"


# --- cap of pending requests per person --------------------------------------

def test_cap_of_four_pending_then_fifth_rejected_with_name():
    setup_cap_target(5)
    fill_cap_of_c()

    r = ask("m5", "A5")
    assert r.status_code == 409
    detail = r.json()["detail"]
    assert detail["code"] == "cap_reached"
    assert "Carla" in detail["message"]


def test_fifth_request_passes_after_decline():
    setup_cap_target(5)
    ids = fill_cap_of_c()
    assert ask("m5", "A5").status_code == 409

    assert answer(ids[0], "decline", "C").status_code == 200
    assert ask("m5", "A5").status_code == 200


def test_accepted_request_does_not_count_as_pending():
    setup_cap_target(5)
    ids = fill_cap_of_c()

    assert answer(ids[0], "accept", "C").status_code == 200
    assert ask("m5", "A5").status_code == 200


def test_concurrent_requests_respect_cap_exactly(monkeypatch):
    add_person("C", name="Carla")
    for i in range(8):
        add_person(f"A{i}")
        add_match(f"m{i}", f"A{i}", "C")

    original = intros._pending_received

    def yielding_pending(to_id):
        time.sleep(0)  # yields the thread between the count and the insert; not a timed wait
        return original(to_id)

    monkeypatch.setattr(intros, "_pending_received", yielding_pending)

    barrier = threading.Barrier(8)
    outcomes = []
    lock = threading.Lock()

    def worker(i):
        barrier.wait()
        try:
            intros.request(f"m{i}", f"A{i}")
            result = "ok"
        except intros.IntroError as e:
            result = e.code
        with lock:
            outcomes.append(result)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=10)

    assert not any(t.is_alive() for t in threads)
    assert len(outcomes) == 8
    assert outcomes.count("ok") == 4
    assert outcomes.count("cap_reached") == 4


# --- decisions and errors ----------------------------------------------------

def test_intro_survives_new_execution_of_the_pipeline():
    add_person("A", name="Ana")
    add_person("B", name="Bruno")
    add_person("C", name="Carla")
    add_match("m1", "A", "B", score=87, question="What do you build, B?")
    add_match("m3", "A", "C", score=70, question="Where are you based, C?")

    iid1 = ask("m1", "A").json()["id"]
    assert answer(iid1, "accept", "B").status_code == 200
    iid3 = ask("m3", "A").json()["id"]

    # A new run replaces A's results with a different conversation for the same pair.
    store.results["A"] = [make_match("m1b", "A", "B", score=55, question="A new question?")]

    a = listing("A")
    assert a[iid1]["match_id"] == "m1"
    assert a[iid1]["score"] == 87
    assert a[iid1]["first_question"] == "What do you build, B?"
    assert a[iid3]["status"] == "requested"

    # A pending request can still be accepted, and it shows the stored data.
    r = answer(iid3, "accept", "C")
    assert r.status_code == 200
    assert listing("C")[iid3]["score"] == 70
    assert listing("C")[iid3]["status"] == "accepted"

    # The new conversation gives back the pair's intro (C10): never a second one, and its stored data is kept.
    r = ask("m1b", "A")
    assert r.status_code == 200
    assert r.json()["id"] == iid1 and r.json()["score"] == 87


def test_unknown_match_is_404_not_found():
    r = ask("nope", "A")
    assert r.status_code == 404
    assert r.json()["detail"]["code"] == "not_found"


def test_non_party_is_403_not_party():
    add_match("m1", "A", "B")
    r = ask("m1", "Z")
    assert r.status_code == 403
    assert r.json()["detail"]["code"] == "not_party"


def test_empty_by_on_request_is_403_not_party():
    add_match("m1", "A", "B")
    r = ask("m1", "")
    assert r.status_code == 403
    assert r.json()["detail"]["code"] == "not_party"


def test_non_match_pair_is_409_not_a_match():
    add_match("m1", "A", "B", is_match=False)
    r = ask("m1", "A")
    assert r.status_code == 409
    assert r.json()["detail"]["code"] == "not_a_match"


def test_double_request_same_match_is_409_already_requested():
    add_match("m1", "A", "B")
    assert ask("m1", "A").status_code == 200
    r = ask("m1", "A")
    assert r.status_code == 409
    assert r.json()["detail"]["code"] == "already_requested"


def test_requester_cannot_accept_or_decline_own_intro():
    add_match("m1", "A", "B")
    iid = ask("m1", "A").json()["id"]
    for action in ("accept", "decline"):
        r = answer(iid, action, "A")
        assert r.status_code == 403
        assert r.json()["detail"]["code"] == "wrong_side"


def test_empty_by_on_answer_is_403_wrong_side():
    add_match("m1", "A", "B")
    iid = ask("m1", "A").json()["id"]
    r = answer(iid, "accept", "")
    assert r.status_code == 403
    assert r.json()["detail"]["code"] == "wrong_side"


def test_accept_after_decline_is_409_not_pending():
    add_match("m1", "A", "B")
    iid = ask("m1", "A").json()["id"]
    assert answer(iid, "decline", "B").status_code == 200
    r = answer(iid, "accept", "B")
    assert r.status_code == 409
    assert r.json()["detail"]["code"] == "not_pending"


def test_accept_unknown_intro_is_404():
    r = answer("nope", "accept", "B")
    assert r.status_code == 404
    assert r.json()["detail"]["code"] == "not_found"


def test_decline_without_request_is_404():
    r = answer("nope", "decline", "B")
    assert r.status_code == 404
    assert r.json()["detail"]["code"] == "not_found"


def test_body_without_by_is_422():
    add_match("m1", "A", "B")
    assert client.post("/matches/m1/request", json={}).status_code == 422
    assert client.post("/intros/x/accept", json={}).status_code == 422
    assert client.post("/intros/x/decline", json={}).status_code == 422


# --- action responses match the caller's listing row -------------------------

FORBIDDEN_BEFORE_ACCEPT = {"headline", "score", "first_question"}


def test_request_response_equals_requester_row_and_carries_match_id():
    add_match("m1", "A", "B", score=87)
    body = ask("m1", "A").json()
    row = listing("A")[body["id"]]
    assert body == row
    assert "match_id" in body and body["match_id"] == "m1"
    assert not (FORBIDDEN_BEFORE_ACCEPT & set(body))


def test_decline_response_equals_decliner_row_without_match_data():
    add_match("m1", "A", "B", score=87)
    iid = ask("m1", "A").json()["id"]
    body = answer(iid, "decline", "B").json()
    assert body == listing("B")[iid]
    assert body["status"] == "declined"
    assert not ({"match_id", "first_question", "score"} & set(body))


@pytest.mark.parametrize("requester, accepter", [("B", "A"), ("A", "B")])
def test_accept_response_equals_accepter_row(requester, accepter):
    add_person("A", name=NAMES["A"], headline=HEADLINES["A"])
    add_person("B", name=NAMES["B"], headline=HEADLINES["B"])
    add_match("m1", "A", "B", score=87, question="What do you build, B?")
    iid = ask("m1", requester).json()["id"]
    body = answer(iid, "accept", accepter).json()
    assert body == listing(accepter)[iid]
    assert body["status"] == "accepted"
    assert body["match_id"] == "m1"
    assert body["score"] == 87
    assert body["headline"] == HEADLINES[requester]
    # first_question only for the side that is a_id of the match (A), whoever accepted.
    if accepter == "A":
        assert body["first_question"] == "What do you build, B?"
    else:
        assert "first_question" not in body


def test_crossed_request_response_equals_row_of_the_requester():
    add_match("m1", "A", "B", score=87)
    add_match("m2", "B", "A", score=87)
    iid = ask("m1", "A").json()["id"]
    body = ask("m2", "B").json()
    assert body["id"] == iid
    assert body == listing("B")[iid]
    assert listing("A")[iid]["status"] == "accepted"
    assert "first_question" not in body  # B is b_id of m1, so no question for B


def test_cap_message_uses_id_when_display_name_is_empty():
    store.people["CID42"] = Person(id="CID42", source="nova", display_name="", headline="")
    as_owner("CID42")                              # a live profile, so the cap applies
    for i in range(1, 6):
        add_person(f"A{i}")
        add_match(f"m{i}", f"A{i}", "CID42")
    for i in range(1, 5):
        assert ask(f"m{i}", f"A{i}").status_code == 200
    r = ask("m5", "A5")
    assert r.status_code == 409
    detail = r.json()["detail"]
    assert detail["code"] == "cap_reached"
    assert detail["message"].startswith("CID42 already has")


# Acting for someone else needs their edit token

def test_nobody_can_ask_accept_decline_or_list_for_someone_else():
    add_match("m1", "A", "B")
    as_owner("A"), as_owner("B")
    assert client.post("/matches/m1/request", json={"by": "A"}).status_code == 403                       # no token
    assert client.post("/matches/m1/request", json={"by": "A"}, headers=as_owner("B")).status_code == 403  # B's token
    iid = ask("m1", "A").json()["id"]
    for action in ("accept", "decline"):
        assert client.post(f"/intros/{iid}/{action}", json={"by": "B"}).status_code == 403
        assert client.post(f"/intros/{iid}/{action}", json={"by": "B"}, headers=as_owner("A")).status_code == 403
    assert client.get("/profiles/B/intros").status_code == 403
    assert client.get("/profiles/B/intros", headers=as_owner("A")).status_code == 403
    assert listing("B")[iid]["status"] == "requested"                                  # nothing changed


def test_a_profile_without_a_token_can_never_act():
    add_match("m1", "A", "B")
    assert client.post("/matches/m1/request", json={"by": "A"}, headers={"X-Edit-Token": "guess"}).status_code == 403


# Attendees nobody signs in for (seeded, simulated): their agent answers

def add_unowned(pid):
    store.people[pid] = Person(id=pid, source="dataset", display_name=pid)


def test_request_to_an_unowned_attendee_is_accepted_by_their_agent_at_once():
    add_person("A")
    add_unowned("S")
    add_match("m1", "A", "S")
    r = ask("m1", "A")
    assert r.status_code == 200 and r.json()["status"] == "accepted"
    assert listing("A")[r.json()["id"]]["first_question"]                 # A is a_id: gets the opening question


def test_unowned_attendees_never_fill_the_cap(monkeypatch):
    add_unowned("S")
    for i in range(1, 7):
        add_person(f"A{i}")
        add_match(f"m{i}", f"A{i}", "S")
        assert ask(f"m{i}", f"A{i}").json()["status"] == "accepted"


def test_unowned_answer_none_leaves_the_request_pending(monkeypatch):
    monkeypatch.setenv("UNOWNED_ANSWER", "none")
    add_person("A")
    add_unowned("S")
    add_match("m1", "A", "S")
    iid = ask("m1", "A").json()["id"]
    assert listing("A")[iid]["status"] == "requested"
    assert client.post(f"/intros/{iid}/accept", json={"by": "S"}).status_code == 403   # nobody can answer for S


def test_matches_are_owner_only():
    add_match("m1", "A", "B")
    assert client.get("/profiles/A/matches").status_code == 403
    assert client.get("/profiles/A/matches", headers=as_owner("B")).status_code == 403
    assert [m["conversation_id"] for m in client.get("/profiles/A/matches", headers=as_owner("A")).json()] == ["m1"]


def test_403_never_says_whether_the_profile_exists():
    a = client.get("/profiles/A/intros")
    add_person("A")
    b = client.get("/profiles/A/intros")
    assert a.status_code == b.status_code == 403 and a.json() == b.json()
    assert a.json()["detail"]["code"] == "not_owner"


def test_unowned_answer_none_keeps_the_cap_and_nobody_can_free_it(monkeypatch):
    monkeypatch.setenv("UNOWNED_ANSWER", "none")
    add_unowned("S")
    for i in range(1, 6):
        add_person(f"A{i}")
        add_match(f"m{i}", f"A{i}", "S")
    assert all(ask(f"m{i}", f"A{i}").status_code == 200 for i in range(1, 5))
    assert ask("m5", "A5").json()["detail"]["code"] == "cap_reached"
