"""Part 4. Company route (#214): at a fair the candidate talks only to each company's hiring agent, which routes them to a
team agent; the meeting (C10) is booked with that team. Stubs only: no Claude, no Nova."""
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app import people
from app.contracts import AgentCard, Conversation, MatchResult, Person, Turn, Verdict
from app.main import app
from app.platform import auth, company_route, events, intros, pipeline
from app.platform.models import EventRecord, StandInfo
from app.platform.store import store

client = TestClient(app)
SLUG = "route-fair"
KH, KE, PH, PE, PX, NH = "KH", "KE", "PH", "PE", "PX", "NH"
NAMES = {KH: "Karumi · Hiring", KE: "Karumi · Engineering", PH: "Prosper AI · Hiring", PE: "Prosper AI · Engineering",
         PX: "Prosper AI · Product", NH: "Nova · Talent"}
OFFERS = {KH: ["Open roles: Product Engineer", "Teams we pass you to: Karumi · Engineering (agents in production)"],
          PH: ["Teams we pass you to: Prosper AI · Engineering, Prosper AI · Product"],
          KE: ["Hard technical problems"], PE: ["Voice agents"], PX: ["Roadmaps"], NH: ["No open roles today"]}
COMPANY = {KH: "Karumi", KE: "Karumi", PH: "Prosper", PE: "Prosper", PX: "Prosper", NH: "Nova"}


@pytest.fixture(autouse=True)
def fair(monkeypatch):
    for name in ("people", "results", "intros", "edit_tokens", "conversations", "event_of", "events"):
        monkeypatch.setattr(store, name, {})
    monkeypatch.setattr(people, "notify_match", lambda intro: None, raising=False)
    monkeypatch.setattr(intros.karumi, "prepare_soon", lambda iid: None)
    rec = EventRecord(event=events.DEFAULT_EVENT.model_copy(update={"id": SLUG, "name": "Route fair"}), stands=list(NAMES), seeded=False,
                      stand_info={s: StandInfo(company=c) for s, c in COMPANY.items()}, created_at=datetime.now(timezone.utc))
    store.events[SLUG] = rec
    for pid, name in NAMES.items():
        store.people[pid] = Person(id=pid, source="live", display_name=name, offers=OFFERS[pid])
        store.event_of[pid] = SLUG
    store.people["me"] = Person(id="me", source="live", display_name="Cand")
    store.event_of["me"] = SLUG
    return rec


def card(pid):
    return AgentCard(person_id=pid, summary=pid, wants=["x"], offers=OFFERS.get(pid, ["y"]))


def match(other, cid, yes=True):
    v = Verdict(a_id="me", b_id=other, value_for_a=4, value_for_b=4, dealbreaker_hit=False, evidence=[],
                first_question="What do you build?", reasons=["fit"])
    return MatchResult(a_id="me", b_id=other, is_match=yes, score=80, verdict=v, conversation_id=cid)


def conv(cid, other, *texts):
    turns = [Turn(speaker=other if i % 2 else "me", text=t) for i, t in enumerate(texts)]
    store.conversations[cid] = Conversation(id=cid, a_id="me", b_id=other, turns=turns)


def end_of_run(results):
    """What pipeline.finish does: save, then book the matches with their routes."""
    store.results["me"] = results
    matched = [r for r in results if r.is_match]
    return intros.book_matches("me", matched, pipeline._routes("me", matched))


def test_roles_come_from_the_hiring_agents_offers(fair):
    comps = {c.key: c for c in company_route.companies(fair, fair.stands)}
    assert (comps["karumi"].fronts, comps["karumi"].teams) == ([KH], [KE])
    assert (comps["prosper"].fronts, comps["prosper"].teams) == ([PH], [PE, PX])
    assert (comps["nova"].fronts, comps["nova"].teams) == ([NH], [])
    assert company_route.team_ids(fair) == {KE, PE, PX}


def test_the_candidate_talks_only_to_hiring_agents(fair):
    pool = [card(p) for p in NAMES]
    assert pipeline._event_stands("me", pool) == [KH, PH, NH]
    assert pipeline._team_agents("me") == {KE, PE, PX}
    assert pipeline._event_stands(KH, pool) == [] and pipeline._team_agents(KH) == set()     # a stand gets no stands


def test_company_without_named_teams_keeps_one_stand(fair):
    store.people[KH] = store.people[KH].model_copy(update={"offers": ["Open roles: Product Engineer"]})
    assert pipeline._event_stands("me", [card(p) for p in NAMES]) == [KH, PH, NH]   # KE is a second front, not talked to
    assert KE not in pipeline._team_agents("me")


def test_hiring_agent_naming_engineering_books_the_team_agent(fair):
    conv("c1", PH, "Hi", "Nice to meet you.", "I built a voice bot.",
         "Great fit. We pass you to Engineering: they own the voice agents you built on. Talk soon.")
    assert end_of_run([match(PH, "c1")]) == 1
    [i] = store.intros.values()
    assert (i.from_id, i.to_id, i.routed_from) == ("me", PE, PH)
    assert i.status == "accepted" and i.meeting is not None and i.meeting.status == "confirmed"
    assert i.route_reason == "We pass you to Engineering: they own the voice agents you built on."
    assert (i.a_id, i.b_id) == ("me", PE)


def test_full_name_wins_and_latest_turn_decides(fair):
    conv("c1", PH, "Hi", "Engineering is busy; maybe Prosper AI · Product.", "ok",
         "On reflection, Prosper AI · Engineering is the team for you.")
    end_of_run([match(PH, "c1")])
    [i] = store.intros.values()
    assert i.to_id == PE and "Prosper AI · Engineering" in i.route_reason


def test_no_name_and_one_team_goes_to_that_team(fair):
    conv("c1", KH, "Hi", "We like what you built.")
    end_of_run([match(KH, "c1")])
    [i] = store.intros.values()
    assert (i.to_id, i.routed_from, i.route_reason) == (KE, KH, "")


def test_no_name_and_several_teams_stays_with_hiring(fair):
    conv("c1", PH, "Hi", "We like what you built.")
    end_of_run([match(PH, "c1")])
    [i] = store.intros.values()
    assert (i.to_id, i.routed_from) == (PH, "")


def test_no_team_stays_with_hiring(fair):
    conv("c1", NH, "Hi", "Engineering? We have no open roles.")
    end_of_run([match(NH, "c1")])
    [i] = store.intros.values()
    assert (i.to_id, i.routed_from) == (NH, "")


def test_no_match_books_nothing(fair):
    conv("c1", KH, "Hi", "Karumi · Engineering would not fit, sorry.")
    assert end_of_run([match(KH, "c1", yes=False)]) == 0
    assert store.intros == {}


def test_rerun_does_not_duplicate_even_if_the_named_team_changes(fair):
    conv("c1", PH, "Hi", "Prosper AI · Engineering is your team.")
    end_of_run([match(PH, "c1")])
    conv("c2", PH, "Hi", "Prosper AI · Product is your team.")
    end_of_run([match(PH, "c2")])
    [i] = store.intros.values()
    assert i.to_id == PE


def test_intro_row_says_who_routed_and_why(fair):
    tok = auth.new_token("me")
    conv("c1", KH, "Hi", "You ship fast. Karumi · Engineering will take it from here.")
    end_of_run([match(KH, "c1")])
    [row] = client.get("/profiles/me/intros", headers={"X-Edit-Token": tok}).json()
    assert row["other_id"] == KE and row["other_name"] == "Karumi · Engineering"
    assert row["routed_from"] == KH and row["routed_from_name"] == "Karumi · Hiring"
    assert row["route_reason"] == "Karumi · Engineering will take it from here."
    assert row["meeting"]["by_agents"] is True


def test_full_run_talks_to_hiring_and_books_the_team(fair):
    """pipeline.run with the offline fakes (conftest): the fake hiring agent repeats its offers, which name its team."""
    for pid in [*NAMES, "me"]:
        store.cards[pid] = card(pid)
    from app.platform import auth
    auth.new_token("me")                                          # a real person runs: only their runs book (#313)
    try:
        got = []
        pipeline.run("me", got.append, k=5, with_nova=False)
        talked = {e.data["with"] for e in got if e.type == "result"}
        assert talked == {KH, PH, NH}
        booked = {i.to_id: i for i in store.intros.values()}
        assert booked[KE].routed_from == KH and "Karumi · Engineering" in booked[KE].route_reason
        assert booked[PE].routed_from == PH                       # the fake names both; the first named wins
        assert booked[NH].routed_from == ""
        n = len(store.intros)
        pipeline.run("me", lambda e: None, k=5, with_nova=False)
        assert len(store.intros) == n
    finally:
        for pid in [*NAMES, "me"]:
            store.cards.pop(pid, None)


def test_the_company_agents_file_gives_each_company_its_hiring_front_and_teams(fair):
    """docs/company-agents/company_agents.json, as the script puts it on the stands: roles come out as written there."""
    import json
    import pathlib

    root = pathlib.Path(__file__).resolve().parents[2]                 # same as tests/test_company_agents.py
    data = json.loads((root / "docs" / "company-agents" / "company_agents.json").read_text())["companies"]
    store.people.clear()
    ids, role = [], {}
    for comp in data:
        for n, ag in enumerate(comp["agents"]):
            pid = f"{comp['company'][:3]}{n}"
            store.people[pid] = Person(id=pid, source="live", display_name=ag["display_name"], offers=ag["offers"],
                                       extra={"company": comp["company"]})
            ids.append(pid)
            role[pid] = ag["role"]
    rec = fair.model_copy(update={"stands": ids, "stand_info": {}})
    for c in company_route.companies(rec, ids):
        assert [role[p] for p in c.fronts] == ["hiring"] and c.teams and all(role[t] == "team" for t in c.teams)
