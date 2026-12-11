"""Part 4. seed() reuses saved cards and does not stop on a card that fails.
Card cache: a card is reused only while its inputs are unchanged (person data, agents and own code,
contracts.py, fakes.py, MODEL_*/ANTHROPIC_MODEL* env). A failed rebuild removes the old card.
Nova profiles: the same profile in two runs builds its card once."""
from __future__ import annotations

import pytest

from app import agents, people
from app.contracts import AgentCard, Person
from app.platform import cache, pipeline
from app.platform.store import Store


def _p(i: int, **kw) -> Person:
    return Person(id=f"s{i}", source="dataset", display_name=f"S{i}", interests=["ai"], **kw)


def _clear_fingerprints() -> None:
    """Drop every memoised hash in the cache module, so a test that edits files sees the edit."""
    for name in dir(cache):
        fn = getattr(cache, name)
        if callable(getattr(fn, "cache_clear", None)):
            fn.cache_clear()


@pytest.fixture
def env(tmp_path, monkeypatch):
    s = Store(str(tmp_path / "app.db"))
    monkeypatch.setattr(pipeline, "store", s)
    monkeypatch.setattr(cache, "store", s)
    attendees = [_p(1), _p(2), _p(3)]
    calls: list[str] = []

    def build(p):
        calls.append(p.id)
        if p.id in fail:
            raise RuntimeError("boom")
        return AgentCard(person_id=p.id, summary=p.display_name + (p.headline or ""), wants=["a"], offers=["b"])

    fail: set[str] = set()
    monkeypatch.setattr(agents, "build_card", build)
    monkeypatch.setattr(people, "load_event_attendees", lambda eid: list(attendees))
    return s, attendees, calls, fail


def test_second_seed_builds_nothing(env):
    s, _, calls, _f = env
    pipeline.seed()
    assert pipeline.seed_state["cards_built"] == 3 and len(s.cards) == 3
    calls.clear()
    pipeline.seed()
    assert calls == [] and pipeline.seed_state["cards_built"] == 0
    assert pipeline.seed_state["cards_reused"] == 3


def test_restart_on_same_file_builds_nothing(env, tmp_path, monkeypatch):
    s, _, calls, _f = env
    pipeline.seed()
    s.db.close()
    s2 = Store(str(tmp_path / "app.db"))
    monkeypatch.setattr(pipeline, "store", s2)
    monkeypatch.setattr(cache, "store", s2)
    calls.clear()
    pipeline.seed()
    assert calls == [] and pipeline.seed_state["cards_built"] == 0 and len(s2.cards) == 3


def test_changed_person_rebuilds_only_theirs(env):
    s, attendees, calls, _f = env
    pipeline.seed()
    attendees[1] = _p(2, headline=" new")
    calls.clear()
    pipeline.seed()
    assert calls == ["s2"] and pipeline.seed_state["cards_built"] == 1
    assert s.cards["s2"].summary == "S2 new"


def test_failing_card_does_not_stop_boot(env):
    s, _, calls, fail = env
    fail.add("s2")
    pipeline.seed()
    assert set(s.cards) == {"s1", "s3"} and pipeline.seed_state["cards_built"] == 2
    assert len(pipeline.seed_state["errors"]) == 1 and "s2" in pipeline.seed_state["errors"][0]
    fail.clear()
    pipeline.seed()                                      # next boot retries only the failed one
    assert set(s.cards) == {"s1", "s2", "s3"} and pipeline.seed_state["cards_built"] == 1
    assert pipeline.seed_state["errors"] == []


def test_failed_rebuild_removes_the_old_card(env):
    """Someone who already had a card and whose data changed, but whose new card fails: the old card must not stay."""
    s, attendees, _calls, fail = env
    pipeline.seed()
    attendees[1] = _p(2, headline=" new")                # data changed, so the saved card no longer matches
    fail.add("s2")
    pipeline.seed()
    assert "s2" not in s.cards
    assert set(s.cards) == {"s1", "s3"}
    assert len(pipeline.seed_state["errors"]) == 1 and "s2" in pipeline.seed_state["errors"][0]


@pytest.mark.parametrize("var", ["MODEL_PROBE", "ANTHROPIC_MODEL_PROBE"])
def test_model_env_change_rebuilds_every_card(env, monkeypatch, var):
    s, _, calls, _f = env
    monkeypatch.delenv(var, raising=False)
    pipeline.seed()
    monkeypatch.setenv(var, "another-model")
    calls.clear()
    pipeline.seed()
    assert sorted(calls) == ["s1", "s2", "s3"]
    assert pipeline.seed_state["cards_built"] == 3 and pipeline.seed_state["cards_reused"] == 0


@pytest.fixture
def fresh_fingerprints():
    _clear_fingerprints()
    yield
    _clear_fingerprints()


@pytest.fixture
def app_dir(tmp_path, monkeypatch, fresh_fingerprints):
    """A copy of the app folder layout, so the test can edit the files that feed the cache key."""
    root = tmp_path / "app"
    (root / "agents").mkdir(parents=True)
    (root / "platform").mkdir()
    (root / "agents" / "card.py").write_text("X = 1\n")
    (root / "contracts.py").write_text("C = 1\n")
    (root / "platform" / "fakes.py").write_text("F = 1\n")
    monkeypatch.setattr(cache, "APP_DIR", root)
    return root


@pytest.mark.parametrize("rel", ["agents/card.py", "contracts.py", "platform/fakes.py"])
def test_editing_a_code_file_changes_the_cache_key(app_dir, rel):
    before = cache.person_hash(_p(1))
    (app_dir / rel).write_text("changed = 2\n")
    _clear_fingerprints()
    assert cache.person_hash(_p(1)) != before


def test_a_nova_profile_never_gets_a_card_in_any_run(tmp_path, monkeypatch):
    s = Store(str(tmp_path / "app.db"))
    monkeypatch.setattr(pipeline, "store", s)
    monkeypatch.setattr(cache, "store", s)
    s.cards["me"] = AgentCard(person_id="me", summary="me", wants=["ai"], offers=["pm"])
    nova = Person(id="nova-1", source="nova", display_name="N", interests=["ai"])
    calls: list[str] = []

    def build(p):
        calls.append(p.id)
        return AgentCard(person_id=p.id, summary="n", wants=["x"], offers=["y"])

    monkeypatch.setattr(agents, "build_card", build)
    monkeypatch.setattr(people, "search_nova", lambda query, limit=5: [nova])
    pipeline.run("me", k=5, with_nova=True)
    pipeline.run("me", k=5, with_nova=True)
    assert calls.count("nova-1") == 0                 # build plan section 0: no agent for real Nova people
    assert "nova-1" not in s.cards and "nova-1" not in s.people


def test_data_going_back_gets_the_card_for_that_data(env):
    """A -> B -> A: the card stored must be A's (from the cache), not B's left in store.cards."""
    s, attendees, calls, _f = env
    pipeline.seed()
    attendees[0] = _p(1, headline=" v2")
    pipeline.seed()
    assert s.cards["s1"].summary == "S1 v2"
    attendees[0] = _p(1)
    calls.clear()
    pipeline.seed()
    assert calls == []                       # A's card comes from the cache
    assert s.cards["s1"].summary == "S1"


def test_seed_people_ask_from_networking_hours():
    from app.people.seed import to_person
    p = to_person({"id": "x1", "nombre_ficticio": "A", "p16_horas_mes_networking": 5}, [])
    assert p.extra["ask"] == ["Dedico unas 5 horas al mes a networking."]
    assert "ask" not in to_person({"id": "x2", "nombre_ficticio": "B"}, []).extra
