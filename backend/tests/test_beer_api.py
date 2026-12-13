"""BEER2 (#337). Two owned profiles, no external services."""
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.contracts import Conversation, MatchResult, Person, Verdict
from app.main import app
from app.platform import auth, events, intros
from app.platform.models import is_double_yes
from app.platform.store import store

client = TestClient(app)
tokens = {}
NOW = datetime(2026, 12, 13, 16, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def setup(monkeypatch, run_auth):
    from app.platform import tombstone
    tombstone._reset()                         # the erase test tombstones B
    monkeypatch.setenv("MOCK_LLM", "1")
    monkeypatch.setenv("UNOWNED_ANSWER", "accept")
    monkeypatch.setattr(intros, "_now", lambda: NOW)
    for name in ("people", "conversations", "results", "intros", "edit_tokens", "cards", "highlights", "event_of"):
        monkeypatch.setattr(store, name, {})
    from app.contracts import AgentCard
    for pid in "ABC":
        store.people[pid] = Person(id=pid, source="live", display_name=pid, headline="Developer")
        store.cards[pid] = AgentCard(person_id=pid, summary="", wants=[], offers=[], interests=[f"Juggles {pid}"])
        tokens[pid] = auth.new_token(pid)
    add("one")


def add(cid, other="B", blocked=False, matched=False):
    store.conversations[cid] = Conversation(id=cid, a_id="A", b_id=other, turns=[])
    v = Verdict(a_id="A", b_id=other, value_for_a=2, value_for_b=2, dealbreaker_hit=blocked,
                evidence=[], first_question="", reasons=[])
    r = MatchResult(a_id="A", b_id=other, conversation_id=cid, score=40, is_match=matched, verdict=v)
    store.results.setdefault("A", []).append(r)
    return r


def headers(pid):
    return {"X-Edit-Token": tokens[pid]}


def cards(pid):
    return client.get(f"/profiles/{pid}/beer", headers=headers(pid)).json()


def post(path, pid="A"):
    return client.post(path, headers=headers(pid), json={"by": pid})


def test_visibility(monkeypatch):
    add("two", matched=True)
    add("blocked", blocked=True)
    add("stand", "C")
    monkeypatch.setattr(events, "stand_ids", lambda rec: ["C"])
    assert [(c["conversation_id"], c["matched"]) for c in cards("B")] == [("two", True), ("one", False)]
    assert cards("C") == []
    assert client.get("/profiles/A/beer", headers=headers("B")).status_code == 403
    assert post("/conversations/one/cheers", "C").status_code == 403
    for cid in ("stand", "blocked"):
        assert post(f"/conversations/{cid}/cheers").status_code == 404


def test_double_yes_and_cancel():
    add("two")
    i = post("/conversations/one/cheers").json()
    assert i["kind"] == "beer" and i["status"] == "requested"
    assert cards("A")[0]["cheers"] == "sent"
    got = cards("B")[0]                         # BEER6: B sees A's card at once, with the id to answer it
    assert got["cheers"] == "received" and got["meeting"] is None and got["intro_id"] == i["id"]
    path = "/intros/" + i["id"]
    assert post(path + "/accept").status_code == 403
    assert post("/conversations/one/cheers", "B").json()["meeting"]["place"] == intros.BAR   # B's own Cheers: double yes
    assert cards("A")[0]["cheers"] == cards("B")[0]["cheers"] == "accepted"
    assert not is_double_yes(store.intros[i["id"]])
    assert post(path + "/meeting/cancel").status_code == 200
    assert post("/conversations/two/cheers", "B").json()["meeting"]["status"] == "cancelled"
    assert len(store.intros) == 1


def test_decline():
    i = intros.cheers("one", "A")
    assert post(f"/intros/{i.id}/decline", "B").status_code == 200
    assert intros.cheers("one", "A").status == "declined"
    assert cards("A")[0]["cheers"] == "sent"                       # BEER6: "Not now" is not told to the sender
    mine = client.get("/profiles/A/intros", headers=headers("A")).json()[0]
    assert (mine["status"], mine["decided_at"]) == ("requested", None)
    assert cards("B")[0]["cheers"] == "declined"                   # the receiver keeps their own answer


def test_the_receiver_sending_their_own_card_swaps_them():
    post("/conversations/one/cheers")
    assert cards("B")[0]["cheers"] == "received"
    assert post("/conversations/one/cheers", "B").json()["status"] == "accepted"
    assert cards("A")[0]["cheers"] == cards("B")[0]["cheers"] == "accepted"


def test_mcp_marks_a_beer_card():
    from app.platform import mcp_server
    post("/conversations/one/cheers")
    row = next(r for r in client.get("/profiles/B/intros", headers=headers("B")).json())
    assert mcp_server._intro_item(row)["kind"] == "beer"


def test_seeded():
    del store.edit_tokens["B"]
    store.people["B"].source = "dataset"
    assert intros.cheers("one", "A").meeting.status == "confirmed"
    store.people["A"].source = "dataset"
    assert not intros.beer_results("A")


def test_professional_priority_and_gap(monkeypatch):
    monkeypatch.setattr(intros, "_says_yes_alone", lambda *args: False)
    pro = intros.book(add("pro", matched=True), "A")
    opening = NOW + timedelta(hours=3)
    intros.propose_meeting(pro.id, "B", opening - timedelta(minutes=14), "Stand 1")
    beer = intros.accept(intros.cheers("one", "A").id, "B")
    assert beer.meeting.at == opening + timedelta(minutes=30)
    assert intros.book(store.results["A"][-1], "A").id == pro.id
    intros.propose_meeting(pro.id, "A", beer.meeting.at, "Stand 2")
    assert store.intros[beer.id].meeting.at == opening
    assert store.intros[pro.id].meeting.at == beer.meeting.at


def test_late_event_and_full_bar(monkeypatch):
    rec = events.get(events.event_of("A")).model_copy(deep=True)
    rec.event.ends = "2026-12-13T21:40:00+01:00"
    monkeypatch.setattr(events, "get", lambda slug: rec)
    beer = intros.accept(intros.cheers("one", "A").id, "B")
    assert beer.meeting.at == NOW + timedelta(hours=4, minutes=45)
    add("other", "C")
    pending = intros.cheers("other", "A")
    with pytest.raises(intros.IntroError, match="No free time"):
        intros.accept(pending.id, "C")
    assert store.intros[pending.id].status == "requested"



def test_erase_drops_highlights(monkeypatch):
    from app.platform import erase
    monkeypatch.setattr(erase, "_part3", lambda pid: None)
    cards("A")
    assert "one" in store.highlights
    erase.erase_profile("B")
    assert "one" not in store.highlights


def test_card_shows_public_interests_only():
    from app.contracts import AgentCard
    store.cards["B"] = AgentCard(person_id="B", summary="", wants=[], offers=[], interests=["Escalada", "Masa madre"],
                                 private_goal="Cambiar de trabajo", ask=["Salario"], dealbreakers=["Cripto"])
    card = cards("A")[0]
    assert card["interests"] == ["Escalada", "Masa madre"]
    assert not {"Cambiar de trabajo", "Salario", "Cripto"} & set(str(card).split("'"))


def test_a_card_sent_to_you_shows_in_requests_and_sending_yours_back_swaps_them():
    i = post("/conversations/one/cheers").json()
    seen = client.get("/profiles/B/intros", headers=headers("B")).json()
    assert [(r["kind"], r["direction"], r["status"]) for r in seen] == [("beer", "received", "requested")]
    assert [r["kind"] for r in client.get("/profiles/A/intros", headers=headers("A")).json()] == ["beer"]
    assert post(f"/intros/{i['id']}/accept", "B").json()["meeting"]["place"] == intros.BAR      # "Send yours back"
    assert cards("A")[0]["cheers"] == cards("B")[0]["cheers"] == "accepted"


def test_dull_conversations_are_hidden_unless_there_is_a_cheers():
    from app.contracts import AgentCard
    for pid in "AB":
        store.cards[pid] = AgentCard(person_id=pid, summary="", wants=[], offers=[])
    assert cards("A") == []
    post("/conversations/one/cheers")
    assert [c["cheers"] for c in cards("A")] == ["sent"]
