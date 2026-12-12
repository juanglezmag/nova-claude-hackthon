"""Part 4. C10 (#297): legacy suggestions and explicit stand requests."""
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app import people
from app.contracts import MatchResult, Person, Verdict
from app.main import app
from app.platform import auth, intros, recruiters
from app.platform.store import store

client = TestClient(app)
T: dict[str, str] = {}


@pytest.fixture(autouse=True)
def world(monkeypatch):
    for name in ("people", "results", "intros", "edit_tokens"):
        monkeypatch.setattr(store, name, {})
    monkeypatch.setattr(intros, "_now", lambda: datetime(2026, 12, 12, 10, tzinfo=timezone.utc))
    T.clear()
    sent: list[str] = []
    monkeypatch.setattr(people, "notify_match", lambda intro: sent.append(intro.id), raising=False)
    monkeypatch.setattr(intros.karumi, "prepare_soon", lambda iid: None)
    monkeypatch.setattr(intros.events, "stand_ids", lambda rec: [p for p in store.people if p.startswith("S")])
    yield sent


@pytest.fixture
def sent(world):
    return world


def h(pid):
    if pid not in T:
        T[pid] = auth.new_token(pid)
    return {"X-Edit-Token": T[pid]}


def person(pid, live=True):
    store.people[pid] = Person(id=pid, source="live" if live else "simulated", display_name=pid.title())
    if live:
        h(pid)


def match(a, b, cid=None, yes=True, score=80) -> MatchResult:
    v = Verdict(a_id=a, b_id=b, value_for_a=4, value_for_b=4, dealbreaker_hit=False, evidence=["q"],
                first_question=f"What do you build, {b}?", reasons=["fit"])
    return MatchResult(a_id=a, b_id=b, is_match=yes, score=score, verdict=v, conversation_id=cid or f"c-{a}-{b}")


def run(pid, results):
    """Exercise the old automatic booking helper separately from the interactive pipeline."""
    store.results[pid] = results
    return intros.book_matches(pid, results)


def rows(pid):
    return {r["other_id"]: r for r in client.get(f"/profiles/{pid}/intros", headers=h(pid)).json()}


def test_legacy_simulated_booking_does_not_notify_or_count(sent):
    person("ana")
    person("sim", live=False)
    assert run("ana", [match("ana", "sim"), match("ana", "x", yes=False)]) == 1
    [i] = store.intros.values()
    assert i.status == "accepted" and i.from_id == "ana" and i.to_id == "sim"
    assert i.meeting is not None and i.meeting.by_agents and i.meeting.proposed_by == "ana"
    assert i.meeting.status == "confirmed"                        # nobody behind the other side: confirmed as today
    row = rows("ana")["sim"]
    assert row["status"] == "accepted" and row["meeting"]["status"] == "confirmed" and row["meeting"]["by_agents"]
    assert row["simulated"] and not row["can_reveal"]
    assert not intros.is_double_yes(i) and not sent


def test_with_an_owner_on_the_other_side_it_waits_for_their_confirm_and_the_email_waits_too(sent):
    person("ana")
    person("bruno")
    run("ana", [match("ana", "bruno")])
    [i] = store.intros.values()
    assert i.status == "accepted" and i.meeting.status == "proposed"
    assert rows("bruno")["ana"]["meeting"]["proposed_by_you"] is False
    assert sent == []                                             # no email before the meeting is confirmed
    r = client.post(f"/intros/{i.id}/reveal", json={"by": "ana", "revealed_item_ids": []}, headers=h("ana"))
    assert r.status_code == 409 and r.json()["detail"]["code"] == "no_meeting"     # no contact before it either
    assert client.post(f"/intros/{i.id}/meeting/confirm", json={"by": "bruno"}, headers=h("bruno")).status_code == 200
    assert store.intros[i.id].meeting.status == "confirmed"
    assert sent == [i.id]


@pytest.mark.parametrize("who", ["ana", "bruno"])
def test_either_side_can_say_it_cannot_and_the_meeting_is_cancelled(who, sent):
    person("ana")
    person("bruno")
    run("ana", [match("ana", "bruno")])
    [i] = store.intros.values()
    r = client.post(f"/intros/{i.id}/meeting/cancel", json={"by": who}, headers=h(who))
    assert r.status_code == 200 and r.json()["meeting"]["status"] == "cancelled"
    assert client.post(f"/intros/{i.id}/meeting/confirm", json={"by": "bruno"}, headers=h("bruno")).status_code == 409
    assert client.post(f"/intros/{i.id}/meeting/cancel", json={"by": who}).status_code == 403    # owner only
    run("ana", [match("ana", "bruno")])                           # a new run does not book over a person's no
    assert store.intros[i.id].meeting.status == "cancelled" and len(store.intros) == 1
    assert sent == []


def test_repeating_the_run_never_adds_an_intro_or_a_meeting():
    person("ana")
    person("sim", live=False)
    run("ana", [match("ana", "sim")])
    first = next(iter(store.intros.values()))
    run("ana", [match("ana", "sim", cid="c-again", score=60)])
    store.results["sim"] = [match("sim", "ana", cid="c-other-side")]
    intros.book_matches("sim", store.results["sim"])               # the other side's run of the same pair
    assert list(store.intros) == [first.id]
    assert store.intros[first.id].meeting == first.meeting


def test_two_meetings_never_share_a_place_and_a_slot():
    person("ana")
    others = [f"sim{n}" for n in range(9)]                         # more than the spots of one slot
    for o in others:
        person(o)
    run("ana", [match("ana", o) for o in others])
    person("bea")
    run("bea", [match("bea", "sim0")])
    slots = [(i.meeting.place, i.meeting.at) for i in store.intros.values()]
    assert len(slots) == 10 and len(set(slots)) == 10


def test_a_cancelled_meeting_frees_its_slot():
    person("ana")
    person("bruno")
    person("sim", live=False)
    run("ana", [match("ana", "bruno")])
    [i] = store.intros.values()
    client.post(f"/intros/{i.id}/meeting/cancel", json={"by": "bruno"}, headers=h("bruno"))
    run("ana", [match("ana", "bruno"), match("ana", "sim")])
    booked = next(x for x in store.intros.values() if x.to_id == "sim")
    assert (booked.meeting.place, booked.meeting.at) == (i.meeting.place, i.meeting.at)


def test_legacy_matching_a_stand_never_confirms_or_emails(sent):
    person("ana")
    person("S1")
    run("ana", [match("ana", "S1")])
    [i] = store.intros.values()
    assert i.meeting.status == "proposed" and sent == []


def test_preview_is_read_only_and_an_unstaffed_stand_cannot_accept(sent):
    person("ana")
    person("S1", live=False)
    path = "/stands/S1/meeting"
    r = client.get(path, params={"by": "ana"}, headers=h("ana"))
    assert r.status_code == 200 and not r.json()["staffed"]
    assert not store.intros
    slot = r.json()
    r = client.post(path, json={"by": "ana", "at": slot["at"], "target": slot["target"]}, headers=h("ana"))
    assert r.status_code == 409 and r.json()["detail"]["code"] == "demo_stand"
    assert not store.intros and not sent


def test_booking_a_person_without_a_match_is_409(sent):
    person("ana")
    person("bruno")
    r = client.get("/stands/bruno/meeting?by=ana", headers=h("ana"))
    assert r.status_code == 409 and r.json()["detail"]["code"] == "not_a_stand"
    assert client.get("/stands/S9/meeting?by=ana", headers=h("ana")).status_code == 404
    assert client.get("/stands/ana/meeting?by=ana", headers=h("ana")).status_code == 409
    assert store.intros == {} and sent == []


def test_booking_a_stand_needs_the_owner_and_a_reviewed_time():
    person("ana")
    person("S1", live=False)
    assert client.get("/stands/S1/meeting?by=ana").status_code == 403
    assert client.post("/stands/S1/meeting", json={"by": "ana"}, headers=h("ana")).status_code == 422


def test_slots_skip_night_hours_and_do_not_outlive_the_fair(monkeypatch):
    person("ana")
    person("S1", live=False)
    monkeypatch.setenv("STAND_OPEN_HOUR", "9")
    monkeypatch.setenv("STAND_CLOSE_HOUR", "19")
    monkeypatch.setattr(intros, "_now", lambda: datetime(2026, 12, 12, 20, tzinfo=timezone.utc))
    slot = intros.preview_stand("S1", "ana")
    assert slot["at"] == datetime(2026, 12, 13, 8, tzinfo=timezone.utc)
    monkeypatch.setattr(intros, "_now", lambda: datetime(2026, 12, 13, 17, tzinfo=timezone.utc))
    with pytest.raises(intros.IntroError) as e:
        intros.preview_stand("S1", "ana")
    assert e.value.code == "no_slot" and not store.intros


def test_one_person_is_never_booked_twice_within_30_minutes():
    person("ana")
    others = [f"sim{n}" for n in range(5)]
    for o in others:
        person(o)
    run("ana", [match("ana", o) for o in others])
    person("bea")
    run("bea", [match("bea", "sim0")])                             # sim0 already meets ana
    for who in ("ana", "sim0"):
        times = sorted(i.meeting.at for i in store.intros.values() if who in (i.from_id, i.to_id))
        assert all((b - a).total_seconds() >= 30 * 60 for a, b in zip(times, times[1:])), times


# ---- #309 review (Part 4): consent, erase, cap, email once, team route reason, counts, MCP answer ------------------

def _request(a, b):
    from datetime import datetime, timezone
    from app.platform.models import Intro
    now = datetime.now(timezone.utc)
    i = Intro(id=f"rq-{a}-{b}", match_id=f"c-{a}-{b}", a_id=a, b_id=b, score=70, first_question="", from_id=a, to_id=b,
              status="requested", created_at=now)
    store.intros[i.id] = i
    return i


def test_review_my_own_request_is_not_promoted_by_my_rerun(sent):
    person("A"), person("B")
    _request("A", "B")
    run("A", [match("A", "B")])
    assert store.intros["rq-A-B"].status == "requested" and store.intros["rq-A-B"].meeting is None
    run("B", [match("B", "A", cid="c-A-B")])                       # the receiver's own run: a crossed yes
    assert store.intros["rq-A-B"].status == "accepted"


def test_review_no_booking_for_an_erased_person(sent, monkeypatch):
    from app.platform import tombstone
    person("A"), person("B")
    monkeypatch.setattr(tombstone, "is_erased", lambda pid: pid == "B")   # erased between the run's check and booking
    assert run("A", [match("A", "B")]) == 0 and not store.intros


def test_review_booking_respects_the_pending_cap(sent):
    person("B")
    for k in range(intros.MAX_PENDING):
        person(f"A{k}")
        run(f"A{k}", [match(f"A{k}", "B")])
    person("Z")
    assert run("Z", [match("Z", "B")]) == 0                         # B already has 4 meetings to answer


def test_review_match_email_goes_once_even_after_cancel_and_rebook(sent, monkeypatch):
    monkeypatch.setattr(recruiters, "answers", lambda *_: True)
    person("A"), person("S1")
    i = intros.book_stand("S1", "A")
    assert not sent
    intros.confirm_meeting(i.id, "S1")
    intros.cancel_meeting(i.id, "A")
    intros.book_stand("S1", "A")
    intros.confirm_meeting(i.id, "S1")
    assert sent == [i.id]


def test_review_double_yes_waits_for_the_person_to_confirm(sent):
    from app.platform import admin as admin_mod
    person("A"), person("B")
    run("A", [match("A", "B")])
    i = next(iter(store.intros.values()))
    assert i.meeting.status == "proposed" and admin_mod._double_yes(admin_mod._intro_event(i)) == []
    intros.confirm_meeting(i.id, "B")
    assert len(admin_mod._double_yes(admin_mod._intro_event(i))) == 1


def test_review_route_reason_is_shown_only_to_the_candidate(sent):
    person("A"), person("S1"), person("S2")
    run_ = [match("A", "S1")]
    store.results["A"] = run_
    intros.book(run_[0], "A", route=("S2", "Prosper sends you to Engineering because you said X in private"))
    assert "route_reason" in rows("A")["S2"]
    assert "route_reason" not in rows("S2")["A"]


def test_review_double_yes_is_announced_once_on_any_path(sent, monkeypatch):
    from datetime import timedelta
    signals = []
    monkeypatch.setattr(intros, "_double_yes", lambda by, iid=None: signals.append(iid))
    person("A"), person("B")
    run("A", [match("A", "B")])
    i = next(iter(store.intros.values()))
    assert signals == []                                             # only the agents agreed so far
    intros.propose_meeting(i.id, "B", i.meeting.at + timedelta(hours=1), "Stand 2")   # B moves the time
    intros.confirm_meeting(i.id, "A")
    intros.confirm_meeting(i.id, "A")
    assert signals == [i.id]


def test_review_staffed_stands_have_a_higher_cap(sent, monkeypatch):
    monkeypatch.setattr(recruiters, "answers", lambda *_: True)
    person("S1")
    for k in range(intros.MAX_PENDING + 2):
        person(f"A{k}")
        assert run(f"A{k}", [match(f"A{k}", "S1")]) == 1


def test_review_book_stand_for_a_gone_person_is_not_called_declined(sent):
    person("S1")
    with pytest.raises(intros.IntroError) as e:
        intros.book_stand("S1", "ghost")
    assert e.value.code != "declined"


def test_review_a_time_proposed_to_a_stand_waits_for_a_reply(sent, monkeypatch):
    monkeypatch.setattr(recruiters, "answers", lambda *_: True)
    from datetime import timedelta
    signals = []
    monkeypatch.setattr(intros, "_double_yes", lambda by, iid=None: signals.append(iid))
    person("A"), person("S1")
    i = intros.book_stand("S1", "A")
    intros.propose_meeting(i.id, "A", i.meeting.at + timedelta(hours=1), "Stand 2")
    assert signals == []
    intros.confirm_meeting(i.id, "S1")
    assert signals == [i.id]


def _off_grid_meeting(a, b, at, place):
    from app.platform.models import Intro, Meeting
    now = datetime.now(timezone.utc)
    i = Intro(id=f"m-{a}-{b}", match_id="x", a_id=a, b_id=b, score=80, first_question="", from_id=a, to_id=b,
              status="accepted", created_at=now, decided_at=now,
              meeting=Meeting(at=at, place=place, proposed_by=a, status="confirmed", updated_at=now))
    store.intros[i.id] = i


def _first_slot(monkeypatch):
    from app.people.meeting import spots_for, suggest_meeting
    now = datetime(2026, 12, 13, 9, 0, tzinfo=timezone.utc)
    monkeypatch.setattr(intros, "_now", lambda: now)
    for p in ("ana", "sim", "x", "y"):
        person(p, live=False)
    return datetime.fromisoformat(suggest_meeting("probe", now, [], spots_for())["at"]).astimezone(timezone.utc), spots_for()


def test_a_table_held_off_the_grid_is_not_booked_on_top(monkeypatch):
    """#309 review (Codex): x and y typed 12:01 at table 1. The agents' 12:00 slot at that table overlaps it."""
    first, spots = _first_slot(monkeypatch)
    _off_grid_meeting("x", "y", first + timedelta(minutes=1), spots[0])
    run("ana", [match("ana", "sim")])
    [i] = [i for i in store.intros.values() if i.from_id == "ana"]
    assert (i.meeting.place, i.meeting.at) != (spots[0], first)
    assert not (i.meeting.place == spots[0] and abs(i.meeting.at - (first + timedelta(minutes=1))) < timedelta(minutes=15))


def test_a_person_with_an_off_grid_meeting_gets_no_slot_within_30_minutes(monkeypatch):
    first, spots = _first_slot(monkeypatch)
    _off_grid_meeting("ana", "x", first + timedelta(minutes=1), spots[1])  # ana typed 12:01 elsewhere
    run("ana", [match("ana", "sim")])
    [i] = [i for i in store.intros.values() if i.to_id == "sim"]
    assert i.meeting.at - (first + timedelta(minutes=1)) >= timedelta(minutes=30)
