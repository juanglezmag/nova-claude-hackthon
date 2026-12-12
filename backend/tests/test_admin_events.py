"""Part 4. Event admin (backend/docs/events-admin-plan.md, PR 3): ADMIN_TOKEN, /admin/events, stats, stands."""
import json

import pytest
from fastapi.testclient import TestClient

from app.contracts import DEFAULT_EVENT, MatchResult, Person, Verdict, now
from app.main import app
from app.platform import admin as admin_mod
from app.platform import events
from app.platform.models import Intro, Meeting
from app.platform.store import store

client = TestClient(app)
TOKEN = "t" * 40
AUTH = {"Authorization": f"Bearer {TOKEN}"}


@pytest.fixture
def admin(monkeypatch):
    monkeypatch.setenv("ADMIN_TOKEN", TOKEN)
    monkeypatch.setenv("EVENTS", "ad-one:demo:One,ad-two:demo:Two")
    monkeypatch.setattr(admin_mod, "CACHE_TTL", 0)          # most tests change the store and read at once
    admin_mod._cache.clear()
    events.ensure()
    before = set(store.people)
    res, intros_ = set(store.results), set(store.intros)
    yield
    for pid in set(store.people) - before:
        for t in (store.event_of, store.edit_tokens, store.cards, store.people):
            t.pop(pid, None)
    for k in set(store.results) - res:
        del store.results[k]
    for k in set(store.intros) - intros_:
        del store.intros[k]
    for slug in list(store.events):
        if slug.startswith("ad-") or slug == "created-ev":
            del store.events[slug]


def join(slug: str, name: str) -> str:
    r = client.post(f"/events/{slug}/profiles", data={"consent": True, "name": name, "interests": "AI", "offers": "x", "cv_text": "Engineer."})
    assert r.status_code == 200, r.text
    return r.json()["profile_id"]


def result(cid: str, a: str, b: str, is_match: bool = True) -> MatchResult:
    v = Verdict(a_id=a, b_id=b, value_for_a=4, value_for_b=4, dealbreaker_hit=False, evidence=[], first_question="q",
                reasons=[], outcome="yes" if is_match else "no")
    return MatchResult(a_id=a, b_id=b, is_match=is_match, score=80, verdict=v, conversation_id=cid)


def intro(iid: str, a: str, b: str, meeting: bool = False) -> Intro:
    return Intro(id=iid, match_id="c", a_id=a, b_id=b, score=80, first_question="q", from_id=a, to_id=b,
                 status="accepted", created_at=now(), decided_at=now(),
                 meeting=Meeting(at=now(), place="Stand 1", proposed_by=a, status="proposed", updated_at=now()) if meeting else None)


def test_404_without_admin_token(monkeypatch):
    monkeypatch.delenv("ADMIN_TOKEN", raising=False)
    for method, path in (("get", "/admin/events"), ("post", "/admin/events"), ("patch", "/admin/events/x"),
                         ("get", "/admin/events/x/stands")):
        assert getattr(client, method)(path, headers=AUTH).status_code == 404


def test_401_with_bad_or_missing_token(admin):
    assert client.get("/admin/events").status_code == 401
    assert client.get("/admin/events", headers={"Authorization": "Bearer nope"}).status_code == 401
    assert client.get("/admin/events", headers={"Authorization": f"Basic {TOKEN}"}).status_code == 401
    assert client.get(f"/admin/events?token={TOKEN}").status_code == 401        # never from the URL
    assert client.get("/admin/events", headers=AUTH).status_code == 200


def test_create_duplicate_and_bad_slug(admin):
    body = {"slug": "created-ev", "name": "Created", "city": "Madrid", "kind": "test"}
    r = client.post("/admin/events", json=body, headers=AUTH)
    assert r.status_code == 201, r.text
    assert r.json()["id"] == "created-ev" and r.json()["kind"] == "test" and r.json()["seeded"] is False
    assert client.get("/events/created-ev").json()["name"] == "Created"
    assert client.post("/admin/events", json=body, headers=AUTH).status_code == 409
    assert client.post("/admin/events", json={**body, "slug": DEFAULT_EVENT.id}, headers=AUTH).status_code == 409
    for bad in ("Bad Slug", "ab", "-abc", "a" * 41, "a/b"):
        assert client.post("/admin/events", json={**body, "slug": bad}, headers=AUTH).status_code == 422, bad
    assert client.post("/admin/events", json={**body, "kind": "party"}, headers=AUTH).status_code == 422


def test_list_has_counts(admin):
    rows = {r["id"]: r for r in client.get("/admin/events", headers=AUTH).json()}
    assert {"ad-one", "ad-two", DEFAULT_EVENT.id} <= set(rows)
    assert rows["ad-one"]["counts"]["attendees"] == len(client.get("/events/ad-one/attendees").json())


def test_patch_join_open_name_and_stands(admin):
    pid = join("ad-one", "Ana Live")
    r = client.patch("/admin/events/ad-one", json={"join_open": False, "name": "Renamed"}, headers=AUTH)
    assert r.status_code == 200 and r.json()["join_open"] is False and r.json()["name"] == "Renamed"
    assert client.post("/events/ad-one/profiles", data={"consent": True, "name": "Late"}).status_code == 403
    r = client.patch("/admin/events/ad-one", json={"stands": [pid]}, headers=AUTH)
    assert r.status_code == 200 and r.json()["stands"] == [pid]
    assert store.events["ad-one"].stands == [pid] and store.events["ad-one"].join_open is False
    other = join("ad-two", "Bea Live")                                   # not in ad-one
    assert client.patch("/admin/events/ad-one", json={"stands": [other]}, headers=AUTH).status_code == 422
    assert client.patch("/admin/events/ad-one", json={"stands": ["nobody"]}, headers=AUTH).status_code == 422
    assert client.patch("/admin/events/ad-one", json={"stands": []}, headers=AUTH).json()["stands"] == []
    assert client.patch("/admin/events/nope-nope", json={"join_open": True}, headers=AUTH).status_code == 404


def test_stats_are_public_numbers_only(admin):
    a, b = join("ad-one", "Zorro Unico"), join("ad-one", "Quimera Rara")
    store.results[a] = [result("c-stats", a, b)]
    store.intros["i-stats"] = intro("i-stats", a, b, meeting=True)
    proposed = client.get("/events/ad-one/stats").json()
    assert proposed["double_yes"] == proposed["meetings"] == 0
    i = store.intros["i-stats"]
    store.intros[i.id] = i.model_copy(update={"meeting": i.meeting.model_copy(update={"status": "confirmed", "agreed": True})})
    r = client.get("/events/ad-one/stats")                              # no token
    assert r.status_code == 200
    s = r.json()
    assert set(s) == {"attendees", "attendees_live", "stands", "runs", "conversations", "matches", "double_yes", "meetings"}
    assert all(isinstance(v, int) for v in s.values())
    assert (s["attendees_live"], s["runs"], s["conversations"], s["matches"], s["double_yes"], s["meetings"]) == (2, 1, 1, 1, 1, 1)
    blob = json.dumps(s)
    for secret in (a, b, "Zorro", "Quimera", "c-stats", "i-stats"):
        assert secret not in blob
    assert client.get("/events/nope-nope/stats").status_code == 404


def test_stats_isolated_between_events(admin):
    baseline = client.get(f"/events/{DEFAULT_EVENT.id}/stats").json()
    a, b = join("ad-one", "Uno A"), join("ad-one", "Uno B")
    c = join("ad-two", "Dos A")
    store.results[a] = [result("c-iso", a, b)]
    store.intros["i-iso"] = intro("i-iso", a, b)
    one, two = client.get("/events/ad-one/stats").json(), client.get("/events/ad-two/stats").json()
    assert (one["conversations"], one["double_yes"]) == (1, 1)
    assert (two["conversations"], two["matches"], two["double_yes"], two["runs"]) == (0, 0, 0, 0)
    assert two["attendees_live"] == 1 and c in {x["id"] for x in client.get("/events/ad-two/attendees").json()}
    dflt = client.get(f"/events/{DEFAULT_EVENT.id}/stats").json()
    assert dflt == baseline


def test_is_stand_in_attendee_lists(admin):
    stand, other = join("ad-one", "Empresa Stand"), join("ad-one", "Persona")
    client.patch("/admin/events/ad-one", json={"stands": [stand]}, headers=AUTH)
    rows = {x["id"]: x for x in client.get("/events/ad-one/attendees").json()}
    assert rows[stand]["is_stand"] is True and rows[other]["is_stand"] is False
    assert all(isinstance(x["is_stand"], bool) for x in client.get("/event/attendees").json())
    assert all("is_stand" in x for x in client.get(f"/events/{DEFAULT_EVENT.id}/attendees").json())


def test_stand_counters_numbers_only(admin):
    stand = join("ad-one", "Empresa Stand")
    c1, c2 = join("ad-one", "Candidata Uno"), join("ad-one", "Candidato Dos")
    client.patch("/admin/events/ad-one", json={"stands": [stand]}, headers=AUTH)
    store.results[c1] = [result("s1", c1, stand)]
    store.results[c2] = [result("s2", c2, stand, is_match=False), result("s3", c2, c1)]   # s3 is not the stand's
    store.intros["i-s1"] = intro("i-s1", c1, stand)
    r = client.get("/admin/events/ad-one/stands", headers=AUTH)
    assert r.status_code == 200
    assert r.json() == [{"person_id": stand, "name": "Empresa Stand", "conversations": 2, "matches": 1, "double_yes": 1, "company": "", "in_nova": False,
                         "role": ""}]
    blob = json.dumps(r.json())
    assert "Candidata" not in blob and "Candidato" not in blob and c1 not in blob and c2 not in blob
    assert client.get("/admin/events/ad-two/stands", headers=AUTH).json() == []
    assert client.get("/admin/events/ad-one/stands").status_code == 401


def test_default_stands_are_the_vault_recruiters_in_the_pool(admin):
    from app.matching.vault import RECRUITERS
    added = [r for r in sorted(RECRUITERS)[:2] if r not in store.people]
    for r in added:                                     # the test pool may hold no seed: put two recruiters in it
        store.people[r] = Person(id=r, source="dataset", display_name=f"Recruiter {r}")
    try:
        _default_stands(RECRUITERS)
    finally:
        for r in added:
            del store.people[r]


def _default_stands(RECRUITERS):
    expected = sorted(r for r in RECRUITERS if r in store.people)
    assert expected                                     # the seed has them; an empty list would pass this test for nothing
    assert [x["person_id"] for x in client.get("/admin/events/ad-one/stands", headers=AUTH).json()] == expected
    test_ev = client.post("/admin/events", json={"slug": "ad-quiet", "name": "Quiet", "kind": "test"}, headers=AUTH)
    assert test_ev.status_code == 201 and test_ev.json()["stands"] == []


def test_401_on_post_and_patch_without_token(admin):
    assert client.post("/admin/events", json={"slug": "ad-nope", "name": "N"}).status_code == 401
    assert client.patch("/admin/events/ad-one", json={"join_open": False}).status_code == 401
    assert "ad-nope" not in store.events and store.events["ad-one"].join_open is True


def test_stands_cap_and_repeated_ids(admin):
    pid = join("ad-one", "Solo Stand")
    r = client.patch("/admin/events/ad-one", json={"stands": [pid, pid, pid]}, headers=AUTH)
    assert r.status_code == 200 and r.json()["stands"] == [pid]
    assert client.patch("/admin/events/ad-one", json={"stands": [f"x{i}" for i in range(31)]}, headers=AUTH).status_code == 422
    assert store.events["ad-one"].stands == [pid]


def test_stands_of_unknown_event_is_404(admin):
    assert client.get("/admin/events/nope-nope/stands", headers=AUTH).status_code == 404


def test_old_record_without_stands_still_loads():
    rec = events.EventRecord.model_validate({"event": DEFAULT_EVENT.model_dump(), "kind": "demo", "join_open": True,
                                             "seeded": True, "created_at": now().isoformat()})
    assert rec.stands is None


def test_a_pair_that_ran_from_both_sides_counts_once(admin):
    a, b = join("ad-one", "Par A"), join("ad-one", "Par B")
    store.results[a] = [result("c-ab", a, b, is_match=False)]
    store.results[b] = [result("c-ba", b, a, is_match=True)]
    s = client.get("/events/ad-one/stats").json()
    assert (s["runs"], s["conversations"], s["matches"]) == (2, 1, 1)


def test_counters_are_cached_for_a_few_seconds(admin, monkeypatch):
    monkeypatch.setattr(admin_mod, "CACHE_TTL", 60)
    admin_mod._cache.clear()
    before = client.get("/events/ad-one/stats").json()
    join("ad-one", "Nueva Persona")
    assert client.get("/events/ad-one/stats").json() == before           # still the cached answer
    admin_mod._cache.clear()
    assert client.get("/events/ad-one/stats").json()["attendees"] == before["attendees"] + 1
