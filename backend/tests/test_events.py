"""Part 4. Several events (backend/docs/events-admin-plan.md, PR 1): records, EVENTS, the /events/{slug} routes."""
import pytest
from fastapi.testclient import TestClient

from app.contracts import DEFAULT_EVENT
from app.main import app
from app.platform import events
from app.platform.store import store

client = TestClient(app)
TOKENS: dict[str, str] = {}                         # edit token of each profile a test created


@pytest.fixture
def two_events(monkeypatch):
    """A test event (not seeded) and a demo event (seeded), as EVENTS would create them on start."""
    monkeypatch.setenv("EVENTS", "ev-test:test:Test room,ev-demo:demo:Live demo")
    events.ensure()
    before = set(store.people)
    yield
    for pid in set(store.people) - before:          # no profiles or event rows left for the next tests
        store.event_of.pop(pid, None)
        store.edit_tokens.pop(pid, None)
        store.cards.pop(pid, None)
        store.people.pop(pid, None)
    for slug in ("ev-test", "ev-demo"):
        store.events.pop(slug, None)


def join(slug: str | None, name: str) -> str:
    path = f"/events/{slug}/profiles" if slug else "/profiles"
    r = client.post(path, data={"consent": True, "name": name, "interests": "AI", "offers": "Python", "cv_text": "Engineer."})
    assert r.status_code == 200, r.text
    TOKENS[r.json()["profile_id"]] = r.json()["edit_token"]
    return r.json()["profile_id"]


def ids(path: str) -> set[str]:
    r = client.get(path)
    assert r.status_code == 200, r.text
    return {a["id"] for a in r.json()}


@pytest.mark.parametrize("slug", [None, "ev-test"])
def test_form_requires_consent_before_publishing_a_card(two_events, slug):
    from app.platform import auth
    path = f"/events/{slug}/profiles" if slug else "/profiles"
    before = set(store.people)
    for fields in ({}, {"consent": False}):
        response = client.post(path, data={"name": "Ana", "cv_text": "Engineer.", **fields})
        assert response.status_code == 422 and "consent" in response.text
        assert set(store.people) == before
    pid = join(slug, "Ana")
    assert store.people[pid].consent_at is not None
    assert store.people[pid].extra["consent_version"] == auth.CONSENT_VERSION


@pytest.mark.parametrize("route", ["agent", "instinct"])
def test_agent_signup_keeps_the_chosen_event_and_consent(two_events, route):
    import json
    from app.people import agent_page
    from app.platform import auth

    shell = client.post(f"/profiles/{route}?event=ev-test", json={"consent": True}).json()
    pid = shell["profile_id"]
    headers = {"X-Edit-Token": shell["edit_token"]}
    body = {"display_name": "Ana", "headline": "Design", "summary": "UX", "wants": ["AI"], "offers": ["UI"]}
    try:
        agent_page.consent_given(pid)  # losing volatile flags on a restart cannot grant consent
        original_time = auth.signup_consent(pid)
        response = client.post(f"/profiles/{pid}/agent-profile", json=body, headers=headers)
        if route == "instinct":
            assert original_time is None and response.status_code == 422 and pid not in store.people
            response = client.post(f"/profiles/{pid}/paste", json={"text": json.dumps(body), "consent": True},
                                   headers=headers)
        else:
            assert original_time is not None and auth.signup_consent(pid) == original_time
        assert response.status_code == 200, response.text
        assert pid in ids("/events/ev-test/attendees") and pid not in ids("/event/attendees")
        assert store.people[pid].consent_at is not None
        assert store.people[pid].extra["consent_version"] == auth.CONSENT_VERSION
        assert not store.db.q("SELECT id FROM agent_signups WHERE id=?", (pid,))
    finally:
        client.delete(f"/profiles/{pid}", headers=headers)


def test_default_event_always_exists_and_old_routes_keep_working():
    assert DEFAULT_EVENT.id in store.events
    assert client.get("/event").json()["id"] == DEFAULT_EVENT.id
    r = client.get(f"/events/{DEFAULT_EVENT.id}").json()
    assert r["name"] == DEFAULT_EVENT.name and r["join_open"] is True
    assert r["attendee_count"] == len(client.get("/event/attendees").json())


def test_parse_env_skips_bad_items_and_repeats():
    recs = events.parse_env("ok-one:test:One, BAD:demo, x:demo, ok-two:party, ok-one:demo, ok-three, "
                            f"{DEFAULT_EVENT.id}:demo")
    assert [(r.event.id, r.kind, r.seeded) for r in recs] == [("ok-one", "test", False), ("ok-three", "demo", True)]
    assert recs[0].event.name == "One" and recs[1].event.name == "ok-three"


def test_ensure_keeps_an_event_an_organiser_changed(two_events, monkeypatch):
    rec = store.events["ev-demo"]
    store.events["ev-demo"] = rec.model_copy(update={"join_open": False})
    events.ensure()
    assert store.events["ev-demo"].join_open is False


def test_unknown_or_malformed_slug_is_the_same_404():
    for slug in ("nope-nope", "UPPER", "a", "with_underscore"):
        r = client.get(f"/events/{slug}")
        assert r.status_code == 404, slug
        assert r.json()["detail"]["code"] == "unknown_event"
    assert client.post("/events/nope-nope/profiles", data={"consent": True, "name": "X"}).status_code == 404


def test_a_live_profile_is_only_in_the_event_it_joined(two_events):
    t = join("ev-test", "Tess Test")
    d = join("ev-demo", "Dana Demo")
    o = join(None, "Old Route")
    assert ids("/events/ev-test/attendees") == {t}                 # test event: not seeded, only who joined it
    demo = ids("/events/ev-demo/attendees")
    assert d in demo and t not in demo and o not in demo           # demo event: seed plus who joined it
    default = ids("/event/attendees")
    assert o in default and t not in default and d not in default  # POST /profiles still joins the default event
    assert client.get("/events/ev-test").json()["attendee_count"] == 1


def test_seeded_people_are_in_demo_and_default_but_never_nova(two_events):
    seeded = {p.id for p in store.people.values() if p.source in ("dataset", "simulated")}
    assert seeded and seeded <= ids("/events/ev-demo/attendees")
    assert seeded <= ids("/event/attendees")
    nova = {p.id for p in store.people.values() if p.source == "nova"}
    assert not (nova & ids("/events/ev-demo/attendees"))


def test_closed_event_refuses_sign_ups(two_events):
    store.events["ev-test"] = store.events["ev-test"].model_copy(update={"join_open": False})
    r = client.post("/events/ev-test/profiles", data={"consent": True, "name": "Late", "cv_text": "x"})
    assert r.status_code == 403 and r.json()["detail"]["code"] == "join_closed"
    assert client.get("/events/ev-test").json()["join_open"] is False


def test_delete_my_profile_drops_its_event_row(two_events):
    r = client.post("/events/ev-test/profiles", data={"consent": True, "name": "Gone Soon", "cv_text": "x"}).json()
    pid, token = r["profile_id"], r["edit_token"]
    assert store.event_of[pid] == "ev-test"
    assert client.delete(f"/profiles/{pid}", headers={"X-Edit-Token": token}).status_code == 204
    assert pid not in store.event_of
    assert pid not in ids("/events/ev-test/attendees")


def test_slug_must_match_whole_string():
    assert events.valid_slug("abc") and not events.valid_slug("abc\n") and not events.valid_slug("-abc")


def test_old_route_writes_no_event_row(two_events):
    pid = join(None, "Default Joiner")
    assert pid not in store.event_of


def test_closed_event_answers_403_before_checking_the_form(two_events):
    store.events["ev-test"] = store.events["ev-test"].model_copy(update={"join_open": False})
    r = client.post("/events/ev-test/profiles", data={"consent": True, "name": " "})
    assert r.status_code == 403


def test_failed_card_leaves_no_event_row(two_events, monkeypatch):
    def boom(_p):
        raise RuntimeError("card failed")
    monkeypatch.setattr("app.agents.build_card", boom)
    before = set(store.event_of)
    r = client.post("/events/ev-test/profiles", data={"consent": True, "name": "No Card", "cv_text": "x"})
    assert r.status_code == 502
    assert set(store.event_of) == before


def test_default_event_follows_the_contract_and_keeps_join_open(monkeypatch):
    rec = store.events[DEFAULT_EVENT.id]
    store.events[DEFAULT_EVENT.id] = rec.model_copy(update={"join_open": False, "event": rec.event.model_copy(update={"name": "Old"})})
    try:
        events.ensure()
        now_ = store.events[DEFAULT_EVENT.id]
        assert now_.event == DEFAULT_EVENT and now_.join_open is False
    finally:
        store.events[DEFAULT_EVENT.id] = rec


def test_profile_of_a_vanished_event_falls_back_to_default(two_events):
    pid = join("ev-test", "Orphan Soon")
    store.events.pop("ev-test")
    assert pid in ids("/event/attendees")


# ---- PR 2: runs and the room screen stay inside one event -----------------------------------------------------------

def candidates_of(pid: str) -> set[str]:
    from app.platform import pipeline
    seen: list = []
    pipeline.run(pid, emit=seen.append, k=50, with_nova=False)
    sl = next(e for e in seen if e.type == "shortlist")
    return {c["person_id"] for c in sl.data["candidates"]}


def test_a_run_only_meets_people_from_its_own_event(two_events):
    t1, t2 = join("ev-test", "Test One"), join("ev-test", "Test Two")
    d1 = join("ev-demo", "Demo One")
    o1 = join(None, "Default One")
    seeded = {p.id for p in store.people.values() if p.source in ("dataset", "simulated")}
    assert candidates_of(t1) == {t2}                                  # test event: no seed, only its own people
    demo = candidates_of(d1)
    assert demo <= seeded and not (demo & {t1, t2, o1})               # demo event: the seed, nobody from elsewhere
    default = candidates_of(o1)
    assert default & seeded and not (default & {t1, t2, d1})   # the seed is there, nobody from elsewhere


def test_room_screen_counts_only_the_default_event(two_events):
    from app.platform.live import live
    before = live.snapshot()["people"]
    join("ev-test", "Off Screen")
    assert live.snapshot()["people"] == before
    join(None, "On Screen")
    assert live.snapshot()["people"] == before + 1


def _match(a: str, b: str, mid: str):
    from app.contracts import MatchResult, Verdict
    v = Verdict(a_id=a, b_id=b, value_for_a=4, value_for_b=4, dealbreaker_hit=False, evidence=["q"],
                first_question="What now?", reasons=["fit"])
    store.results.setdefault(a, []).append(MatchResult(a_id=a, b_id=b, is_match=True, score=80, verdict=v,
                                                       conversation_id=mid))


def test_an_old_match_across_events_cannot_become_an_intro(two_events):
    t1, d1 = join("ev-test", "Test Asker"), join("ev-demo", "Demo Target")
    _match(t1, d1, "m-across")                     # a result left from before runs were scoped
    try:
        r = client.post("/matches/m-across/request", json={"by": t1}, headers={"X-Edit-Token": _token(t1)})
        assert r.status_code == 404, r.text
    finally:
        store.results.pop(t1, None)


def test_a_match_inside_one_event_still_becomes_an_intro(two_events):
    t1, t2 = join("ev-test", "Test Asker"), join("ev-test", "Test Target")
    _match(t1, t2, "m-inside")
    try:
        r = client.post("/matches/m-inside/request", json={"by": t1}, headers={"X-Edit-Token": _token(t1)})
        assert r.status_code == 200, r.text
    finally:
        store.results.pop(t1, None)
        for iid in [i for i, x in store.intros.items() if t1 in (x.from_id, x.to_id)]:
            store.intros.pop(iid, None)


def _token(pid: str) -> str:
    return TOKENS[pid]


def test_other_events_leave_the_room_screen_alone(two_events, monkeypatch):
    """Joins, run events, active runs and double yeses from a test event do not move the room screen."""
    from app.platform import intros
    from app.platform.live import live
    from app.platform.runs import RunState, runs
    t1, t2 = join("ev-test", "Quiet One"), join("ev-test", "Quiet Two")
    before = live.snapshot()
    ticker = len(before["ticker"])
    from app.contracts import RunEvent
    state = RunState("run_offscreen", t1)
    state.emit(RunEvent(type="turn", data={"with": t2, "speaker": t1, "text": "hi"}))
    state.emit(RunEvent(type="result", data={"with": t2, "is_match": False}))
    intros._double_yes(t1)
    after = live.snapshot()
    for key in ("people", "talking", "conversations_done", "said_no", "double_yes"):
        assert after[key] == before[key], key
    assert len(after["ticker"]) == ticker              # not even "someone just joined"
    assert runs.active_count(room_only=True) <= runs.active_count()
