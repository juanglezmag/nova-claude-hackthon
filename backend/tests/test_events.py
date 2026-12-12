"""Part 4. Several events (backend/docs/events-admin-plan.md, PR 1): records, EVENTS, the /events/{slug} routes."""
import pytest
from fastapi.testclient import TestClient

from app.contracts import DEFAULT_EVENT
from app.main import app
from app.platform import events
from app.platform.store import store

client = TestClient(app)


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
    r = client.post(path, data={"name": name, "interests": "AI", "offers": "Python", "cv_text": "Engineer."})
    assert r.status_code == 200, r.text
    return r.json()["profile_id"]


def ids(path: str) -> set[str]:
    r = client.get(path)
    assert r.status_code == 200, r.text
    return {a["id"] for a in r.json()}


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
    assert client.post("/events/nope-nope/profiles", data={"name": "X"}).status_code == 404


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
    r = client.post("/events/ev-test/profiles", data={"name": "Late", "cv_text": "x"})
    assert r.status_code == 403 and r.json()["detail"]["code"] == "join_closed"
    assert client.get("/events/ev-test").json()["join_open"] is False


def test_delete_my_profile_drops_its_event_row(two_events):
    r = client.post("/events/ev-test/profiles", data={"name": "Gone Soon", "cv_text": "x"}).json()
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
    r = client.post("/events/ev-test/profiles", data={"name": " "})
    assert r.status_code == 403


def test_failed_card_leaves_no_event_row(two_events, monkeypatch):
    def boom(_p):
        raise RuntimeError("card failed")
    monkeypatch.setattr("app.agents.build_card", boom)
    before = set(store.event_of)
    r = client.post("/events/ev-test/profiles", data={"name": "No Card", "cv_text": "x"})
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
    assert not (default & {t1, t2, d1})


def test_room_screen_counts_only_the_default_event(two_events):
    from app.platform.live import live
    before = live.snapshot()["people"]
    join("ev-test", "Off Screen")
    assert live.snapshot()["people"] == before
    join(None, "On Screen")
    assert live.snapshot()["people"] == before + 1
