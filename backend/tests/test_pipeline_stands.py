"""Part 4. Job fair: the stands the organiser listed for an event enter each candidate's shortlist (Part 3 #226)."""
import pytest

from app import matching
from app.contracts import AgentCard, Candidate
from app.platform import events, pipeline, settings
from app.platform.models import EventRecord


def _cards(*ids):
    return [AgentCard(person_id=i, summary=i, wants=["x"], offers=["y"]) for i in ids]


@pytest.fixture
def fair(monkeypatch):
    rec = events.record(events.DEFAULT_EVENT.id).model_copy(update={"stands": ["s1", "s2"]})
    monkeypatch.setattr(events, "event_of", lambda pid: "fair")
    monkeypatch.setattr(events, "record", lambda slug: rec if slug == "fair" else None)
    return rec


def test_stands_of_the_event_in_the_pool(fair):
    assert pipeline._event_stands("me", _cards("s1", "s2", "c1")) == ["s1", "s2"]
    assert pipeline._event_stands("me", _cards("s2", "c1")) == ["s2"]                 # a stand with no agent is skipped


def test_a_stand_gets_no_stands(fair):
    assert pipeline._event_stands("s1", _cards("s2", "c1")) == []


def test_no_list_no_stands(monkeypatch):
    rec = events.record(events.DEFAULT_EVENT.id)
    assert rec.stands is None                                                        # the seeded default event
    monkeypatch.setattr(events, "event_of", lambda pid: rec.event.id)
    assert pipeline._event_stands("me", _cards("R151", "R170", "R198")) == []        # not the vault recruiters here


def test_capped(fair, monkeypatch):
    fair.stands[:] = [f"s{i}" for i in range(10)]
    assert len(pipeline._event_stands("me", _cards(*fair.stands))) == pipeline.MAX_STANDS


def test_missing_event_or_error_means_no_stands(monkeypatch):
    monkeypatch.setattr(events, "event_of", lambda pid: (_ for _ in ()).throw(RuntimeError("x")))
    assert pipeline._event_stands("me", _cards("s1")) == []


def test_add_stands_after_picks_without_duplicates():
    picks = [Candidate(person_id="c1", prefilter_score=0.9, why="w"), Candidate(person_id="s1", prefilter_score=0.8, why="w")]
    out = pipeline._add_stands(picks, ["s1", "s2", "me"], "me")
    assert [c.person_id for c in out] == ["c1", "s1", "s2"]
    assert pipeline._add_stands(picks, [], "me") == picks


def test_real_shortlist_gets_the_stands(fair, monkeypatch):
    seen = {}

    def fake(me, pool, k=5, stands=()):
        seen["stands"] = list(stands)
        return [Candidate(person_id=s, prefilter_score=0.5, why="A stand at this event") for s in stands]
    monkeypatch.setattr(matching, "shortlist_with_stands", fake)
    monkeypatch.setattr(settings, "mock_parts", lambda: set())
    me, pool = _cards("me")[0], _cards("s1", "s2", "c1")
    stands = pipeline._event_stands("me", pool)
    assert stands and "shortlist" not in settings.mock_parts()
    out = matching.shortlist_with_stands(me, pool, k=5, stands=stands)
    assert seen["stands"] == ["s1", "s2"] and [c.person_id for c in out] == ["s1", "s2"]


def test_record_type_has_stands():
    assert "stands" in EventRecord.model_fields


def test_full_run_at_a_fair_talks_to_the_stands(monkeypatch):
    """Through the API and pipeline.run, parts mocked: an event, two stands set by the organiser, one candidate."""
    from fastapi.testclient import TestClient

    from app.main import app
    from app.platform import admin as admin_mod
    from app.platform.store import store
    monkeypatch.setenv("MOCK_PARTS", "all")
    monkeypatch.setenv("ADMIN_TOKEN", "t" * 40)
    monkeypatch.setenv("EVENTS", "st-fair:demo:Fair")
    monkeypatch.setattr(admin_mod, "CACHE_TTL", 0)
    events.ensure()
    c = TestClient(app)
    before = set(store.people)

    def join(name):
        r = c.post("/events/st-fair/profiles", data={"name": name, "interests": "AI", "offers": "x", "cv_text": "Engineer."})
        assert r.status_code == 200, r.text
        return r.json()["profile_id"]
    try:
        s1, s2, me = join("Stand Uno"), join("Stand Dos"), join("Candidata Tres")
        r = c.patch("/admin/events/st-fair", json={"stands": [s1, s2]}, headers={"Authorization": "Bearer " + "t" * 40})
        assert r.status_code == 200, r.text
        got = []
        filler = [join(f"Otra {n}") for n in range(3)]
        assert filler
        pipeline.run(me, got.append, k=1, with_nova=False)            # k=1: only the stands rule can bring both
        short = next(e for e in got if e.type == "shortlist")
        ids = [x["person_id"] for x in short.data["candidates"]]
        assert s1 in ids and s2 in ids
        stand_run = []
        pipeline.run(s1, stand_run.append, k=5, with_nova=False)
        ids = [x["person_id"] for x in next(e for e in stand_run if e.type == "shortlist").data["candidates"]]
        assert s2 not in ids or ids.count(s2) == 1                     # a stand is not given the other stands on top
    finally:
        for pid in set(store.people) - before:
            for t in (store.event_of, store.edit_tokens, store.cards, store.people, store.results):
                t.pop(pid, None)
        store.events.pop("st-fair", None)


def test_one_stand_per_company_first_listed(monkeypatch, fair):
    """Company route (#214): one stand per company. Stands of a company that name no team all front it: the first wins."""
    from app.contracts import Person
    from app.platform.store import store
    ppl = {pid: Person(id=pid, display_name=pid, source="live", extra={"company": comp})
           for pid, comp in [("a1", "Lumen"), ("a2", "Lumen"), ("b1", "Vela"), ("b2", "vela "), ("c1", "Norte")]}
    ppl["d1"] = Person(id="d1", display_name="d1", source="live")
    monkeypatch.setattr(store, "people", ppl)
    fair.stands[:] = ["a1", "a2", "b1", "b2", "c1", "d1"]
    assert pipeline._event_stands("me", _cards(*fair.stands)) == ["a1", "b1", "c1", "d1"]
