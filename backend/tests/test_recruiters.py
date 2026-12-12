"""Part 4. Recruiter login: company codes, sign-in, and an inbox that shows one company's own requests only."""
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.contracts import MatchResult, Person, Verdict, now
from app.main import app
from app.platform import admin as admin_mod
from app.platform import auth, events, intros, recruiters
from app.platform.models import EventRecord, StandInfo
from app.platform.store import store

client = TestClient(app)
AUTH = {"Authorization": "Bearer " + "t" * 40}
SLUG = "rec-fair"
CODES = f"/admin/events/{SLUG}/recruiter-codes"
TOKENS: dict[str, str] = {}


def person(pid: str, name: str, slug: str = SLUG, headline: str = "") -> None:
    store.people[pid] = Person(id=pid, source="live", display_name=name, headline=headline)
    store.event_of[pid] = slug
    TOKENS[pid] = auth.new_token(pid)


@pytest.fixture(autouse=True)
def fair(monkeypatch):
    monkeypatch.setenv("ADMIN_TOKEN", "t" * 40)
    monkeypatch.setattr(admin_mod, "CACHE_TTL", 0)
    tables = ("people", "event_of", "edit_tokens", "results", "intros", "events", "recruiter_codes", "recruiter_sessions")
    before = {t: set(getattr(store, t)) for t in tables}
    recruiters._wrong.clear()
    base = events.record(events.DEFAULT_EVENT.id).event
    for slug in (SLUG, "rec-other"):
        store.events[slug] = EventRecord(event=base.model_copy(update={"id": slug, "name": "Fair"}), created_at=now())
    for pid, name in (("LkH", "Karumi · Hiring"), ("LkE", "Karumi · Engineering"), ("LpH", "Prosper AI · Hiring")):
        person(pid, name)
    store.events[SLUG] = store.events[SLUG].model_copy(update={
        "stands": ["LkH", "LkE", "LpH"],
        "stand_info": {"LkH": StandInfo(company="Karumi"), "LkE": StandInfo(company="karumi ")}})
    store.people["Ssim"] = Person(id="Ssim", source="simulated", display_name="Sam Lee")
    person("Lana", "Ana Ruiz", headline="Data engineer")
    person("Lbea", "Bea Gil")
    main_event = store.events.get(events.DEFAULT_EVENT.id)
    yield
    if main_event is not None:
        store.events[events.DEFAULT_EVENT.id] = main_event
    for t, keys in before.items():
        table = getattr(store, t)
        for k in set(table) - keys:
            table.pop(k, None)
    recruiters._wrong.clear()


def match(a: str, b: str, cid: str | None = None) -> str:
    cid = cid or f"c-{a}-{b}"
    v = Verdict(a_id=a, b_id=b, value_for_a=4, value_for_b=4, dealbreaker_hit=False, evidence=["a private quote"],
                first_question="q", reasons=["Both build data tools", "Madrid", "third"], outcome="yes")
    store.results[a] = [*store.results.get(a, []),
                        MatchResult(a_id=a, b_id=b, is_match=True, score=80, verdict=v, conversation_id=cid)]
    return cid


def ask(who: str, stand: str) -> str:
    return intros.request(match(who, stand), who).id


def code(company: str = "Karumi") -> str:
    r = client.post(CODES, json={"company": company}, headers=AUTH)
    assert r.status_code == 201, r.text
    return r.json()["code"]


def sign_in(c: str, name: str = "Ana P") -> dict:
    r = client.post("/recruiter/login", json={"code": c, "name": name})
    assert r.status_code == 200, r.text
    return {"X-Recruiter-Token": r.json()["token"]}


def inbox(h: dict) -> dict:
    r = client.get("/recruiter/inbox", headers=h)
    assert r.status_code == 200, r.text
    return r.json()


# ---- codes ----

def test_codes_need_the_organiser():
    assert client.get(CODES).status_code == 401
    assert client.post(CODES, json={"company": "Karumi"}).status_code == 401
    assert client.delete(CODES, params={"company": "Karumi"}).status_code == 401


def test_companies_are_grouped_and_a_code_is_shown_once():
    rows = {r["company"]: r for r in client.get(CODES, headers=AUTH).json()}
    assert rows["Karumi"]["stands"] == ["Karumi · Hiring", "Karumi · Engineering"]       # "karumi " is the same company
    assert "Prosper AI" in rows and not rows["Karumi"]["has_code"]                       # from the stand's own name
    c = code()
    assert c.startswith("KARUMI-") and len(c) == len("KARUMI-7F4K-92QX")
    after = client.get(CODES, headers=AUTH)
    assert c not in after.text and {r["company"]: r["has_code"] for r in after.json()}["Karumi"]
    assert all(c not in k and c not in v.model_dump_json() for k, v in store.recruiter_codes.items())


def test_no_code_for_a_company_without_a_stand():
    assert client.post(CODES, json={"company": "Globex"}, headers=AUTH).status_code == 422


def test_code_is_forgiving_about_case_spaces_and_dashes():
    c = code()
    assert inbox(sign_in(f"  {c.lower().replace('-', ' ')} "))["company"] == "Karumi"


def test_a_new_code_stops_the_old_one_and_signs_the_team_out():
    old = code()
    h = sign_in(old)
    new = code()
    assert client.get("/recruiter/inbox", headers=h).status_code == 401
    assert client.post("/recruiter/login", json={"code": old, "name": "Ana"}).status_code == 401
    h2 = sign_in(new)
    assert client.delete(CODES, params={"company": "Karumi"}, headers=AUTH).status_code == 204
    assert client.get("/recruiter/inbox", headers=h2).status_code == 401
    assert not store.recruiter_sessions


# ---- sign-in ----

def test_wrong_code_name_and_missing_token():
    c = code()
    assert client.post("/recruiter/login", json={"code": "KARUMI-AAAA-AAAA", "name": "Ana"}).status_code == 401
    assert client.post("/recruiter/login", json={"code": c, "name": "   "}).status_code == 422
    assert client.get("/recruiter/inbox").status_code == 401
    assert client.get("/recruiter/inbox", headers={"X-Recruiter-Token": "nope"}).status_code == 401


def test_the_stand_key_is_not_a_recruiter_token_and_the_other_way_round():
    h = sign_in(code())
    assert client.get("/recruiter/inbox", headers={"X-Recruiter-Token": TOKENS["LkH"]}).status_code == 401
    t = h["X-Recruiter-Token"]
    assert client.delete("/profiles/LkH", headers={"X-Edit-Token": t}).status_code == 403
    assert client.get("/profiles/LkH/intros", headers={"X-Edit-Token": t}).status_code == 403


def test_too_many_wrong_codes_pause_sign_in_but_not_the_signed_in(monkeypatch):
    monkeypatch.setattr(recruiters, "WRONG_MAX", 3)
    c = code()
    h = sign_in(c)
    for _ in range(3):
        assert client.post("/recruiter/login", json={"code": "X-1", "name": "Ana"}).status_code == 401
    assert client.post("/recruiter/login", json={"code": c, "name": "Ana"}).status_code == 429
    assert client.get("/recruiter/inbox", headers=h).status_code == 200
    monkeypatch.setattr(recruiters, "WRONG_WINDOW_S", -1.0)
    sign_in(c)


def test_sign_in_ends_after_its_days_and_on_logout():
    c = code()
    h = sign_in(c)
    key = next(iter(store.recruiter_sessions))
    s = store.recruiter_sessions[key]
    store.recruiter_sessions[key] = s.model_copy(update={"created_at": now() - recruiters.SESSION_TTL - timedelta(minutes=1)})
    assert client.get("/recruiter/inbox", headers=h).status_code == 401
    h2 = sign_in(c)
    assert len(store.recruiter_sessions) == 1                                            # the old one was cleared
    assert client.post("/recruiter/logout", headers=h2).status_code == 204
    assert client.get("/recruiter/inbox", headers=h2).status_code == 401


# ---- inbox ----

def test_inbox_has_both_stands_of_the_company_and_nobody_elses():
    a, b = ask("Lana", "LkH"), ask("Lbea", "LkE")
    other = ask("Lana", "LpH")
    match("Lbea", "LkH")                                                                 # a match who never asked
    match("LpH", "LkE")                                                                  # a stand is not a candidate
    box = inbox(sign_in(code()))
    assert [r["id"] for r in box["requests"]] == [a, b]
    assert [s["id"] for s in box["stands"]] == ["LkH", "LkE"] and box["candidates_talked"] == 2
    row = box["requests"][0]
    assert (row["name"], row["headline"], row["score"], row["status"]) == ("Ana Ruiz", "Data engineer", 80, "requested")
    assert row["why"] == ["Both build data tools", "Madrid"] and row["can_answer"]
    assert "private quote" not in str(box) and "Lana" not in str(row)                     # no evidence, no profile id
    h = sign_in(code("Prosper AI"))
    assert [r["id"] for r in inbox(h)["requests"]] == [other]
    for path in (f"/recruiter/intros/{a}/accept", f"/recruiter/intros/{a}/decline", f"/recruiter/intros/{a}/meeting/confirm"):
        assert client.post(path, json={}, headers=h).status_code == 404
    assert client.post(f"/recruiter/intros/{a}/meeting", json={"at": now().isoformat(), "place": "x"}, headers=h).status_code == 404
    assert store.intros[a].status == "requested"


def test_first_answer_counts_and_the_candidate_sees_who():
    iid = ask("Lana", "LkH")
    c = code()
    ana, leo = sign_in(c, "Ana P"), sign_in(c, "Leo <b>M</b>")
    r = client.post(f"/recruiter/intros/{iid}/accept", headers=ana)
    assert r.status_code == 200 and r.json()["answered_by"] == "Ana P"
    assert client.post(f"/recruiter/intros/{iid}/decline", headers=leo).status_code == 409
    assert inbox(leo)["requests"][0]["answered_by"] == "Ana P"
    mine = client.get("/profiles/Lana/intros", headers={"X-Edit-Token": TOKENS["Lana"]}).json()[0]
    assert mine["status"] == "accepted" and mine["answered_by"] == "Ana P"
    team = next(x for x in client.get(CODES, headers=AUTH).json() if x["company"] == "Karumi")["team"]
    assert team[0] == "Ana P" and "<" not in str(team)


def test_decline_is_not_signed_for_the_candidate():
    iid = ask("Lana", "LkH")
    assert client.post(f"/recruiter/intros/{iid}/decline", headers=sign_in(code())).json()["status"] == "declined"
    mine = client.get("/profiles/Lana/intros", headers={"X-Edit-Token": TOKENS["Lana"]}).json()[0]
    assert mine["status"] == "declined" and "answered_by" not in mine


def test_meeting_both_ways():
    iid = ask("Lana", "LkH")
    h = sign_in(code())
    at = (now() + timedelta(hours=2)).isoformat()
    body = {"at": at, "place": "Stand 4"}
    assert client.post(f"/recruiter/intros/{iid}/meeting", json=body, headers=h).status_code == 409    # before the yes
    client.post(f"/recruiter/intros/{iid}/accept", headers=h)
    r = client.post(f"/recruiter/intros/{iid}/meeting", json=body, headers=h)
    assert r.json()["meeting"]["status"] == "proposed" and r.json()["meeting"]["proposed_by_you"]
    own = {"X-Edit-Token": TOKENS["Lana"]}
    assert client.post(f"/intros/{iid}/meeting", json={**body, "by": "Lana", "place": "Stand 5"}, headers=own).status_code == 200
    r = client.post(f"/recruiter/intros/{iid}/meeting/confirm", json={"at": at}, headers=h)
    assert r.json()["meeting"] == {**r.json()["meeting"], "status": "confirmed", "place": "Stand 5", "proposed_by_you": False}


def test_a_removed_stand_leaves_the_inbox_at_once():
    iid = ask("Lana", "LkH")
    h = sign_in(code())
    store.events[SLUG] = store.events[SLUG].model_copy(update={"stands": ["LkE"]})
    assert inbox(h)["requests"] == []
    assert client.post(f"/recruiter/intros/{iid}/accept", headers=h).status_code == 404


# ---- who answers for a stand ----

def test_a_fictional_stand_says_yes_alone_until_its_company_has_a_code():
    main = events.DEFAULT_EVENT.id                       # fictional attendees only take requests at the default event
    store.events[main] = events.record(main).model_copy(update={"stands": ["Ssim"], "stand_info": {"Ssim": StandInfo(company="Acme")}})
    person("Lzoe", "Zoe", slug=main)
    person("Lkim", "Kim", slug=main)
    assert store.intros[ask("Lzoe", "Ssim")].status == "accepted"
    r = client.post(f"/admin/events/{main}/recruiter-codes", json={"company": "acme"}, headers=AUTH)
    h = sign_in(r.json()["code"])
    iid = ask("Lkim", "Ssim")
    assert store.intros[iid].status == "requested"
    client.post(f"/recruiter/intros/{iid}/accept", headers=h)
    assert intros.propose_meeting(iid, "Lkim", now() + timedelta(hours=1), "Stand 1").meeting.status == "proposed"
    assert len(inbox(h)["requests"]) == 2                # the team also sees the yes given before it had a code


def test_a_stand_takes_more_requests_than_a_person():
    for n in range(intros.MAX_PENDING + 2):
        person(f"Lq{n}", f"Q {n}")
        ask(f"Lq{n}", "LkH")
    for n in range(intros.MAX_PENDING):
        ask(f"Lq{n}", "Lana")
    with pytest.raises(intros.IntroError) as e:
        ask(f"Lq{intros.MAX_PENDING}", "Lana")
    assert e.value.code == "cap_reached"


def test_erasing_a_candidate_removes_them_from_the_inbox():
    ask("Lana", "LkH")
    h = sign_in(code())
    assert client.delete("/profiles/Lana", headers={"X-Edit-Token": TOKENS["Lana"]}).status_code == 204
    assert inbox(h)["requests"] == []
