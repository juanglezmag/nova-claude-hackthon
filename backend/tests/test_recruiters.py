"""Part 4. Recruiter login: company codes, sign-in, and an inbox that shows one company's own requests only."""
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from app.contracts import MatchResult, Person, Verdict, now
from app.interview.card import CardItem, InterviewCard
from app.main import app
from app.matching import vault
from app.platform import admin as admin_mod
from app.platform import auth, events, intros, mcp_server, recruiters, tombstone
from app.platform.models import EventRecord, StandInfo
from app.platform.store import store

client = TestClient(app)
AUTH = {"Authorization": "Bearer " + "t" * 40}
SLUG = "rec-fair"
CODES = f"/admin/events/{SLUG}/recruiter-codes"
TOKENS: dict[str, str] = {}
FAIR_NOW = datetime.fromisoformat("2026-12-12T10:00:00+01:00")


def person(pid: str, name: str, slug: str = SLUG, headline: str = "") -> None:
    store.people[pid] = Person(id=pid, source="live", display_name=name, headline=headline)
    store.event_of[pid] = slug
    TOKENS[pid] = auth.new_token(pid)


@pytest.fixture(autouse=True)
def fair(monkeypatch):
    monkeypatch.setenv("ADMIN_TOKEN", "t" * 40)
    monkeypatch.setattr(intros, "_now", lambda: FAIR_NOW)
    monkeypatch.setenv("STAND_OPEN_HOUR", "9")
    monkeypatch.setenv("STAND_CLOSE_HOUR", "19")
    monkeypatch.setattr(admin_mod, "CACHE_TTL", 0)
    tables = ("people", "event_of", "edit_tokens", "results", "intros", "events", "recruiter_codes", "recruiter_sessions")
    before = {t: set(getattr(store, t)) for t in tables}
    tombstone._reset()
    recruiters._wrong.clear()
    recruiters.forget_indexes()
    vault._reset()
    base = events.record(events.DEFAULT_EVENT.id).event
    for slug in (SLUG, "rec-other"):
        store.events[slug] = EventRecord(event=base.model_copy(update={"id": slug, "name": "Fair"}), created_at=now())
    for pid, name in (("LkH", "Karumi · Hiring"), ("LkE", "Karumi · Engineering"), ("LpH", "Prosper AI · Hiring")):
        person(pid, name)
    store.events[SLUG] = store.events[SLUG].model_copy(update={
        "stands": ["LkH", "LkE", "LpH"],
        "stand_info": {"LkH": StandInfo(company="Karumi"), "LkE": StandInfo(company="karumi "),
                       "LpH": StandInfo(company="Prosper AI")}})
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
    tombstone._reset()
    recruiters._wrong.clear()
    recruiters.forget_indexes()
    vault._reset()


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
    assert "Prosper AI" in rows and not rows["Karumi"]["has_code"]
    c = code()
    assert c.startswith("KARUMI-") and len(c) == len("KARUMI-7F4K-92QX-M3TB")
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


def test_wrong_codes_are_counted_per_address_and_never_block_a_right_one(monkeypatch):
    monkeypatch.setattr(recruiters, "WRONG_MAX", 3)
    c = code()

    def wrong(address: str) -> int:                       # the first entry is the caller's own claim: it must not count
        h = {"X-Forwarded-For": f"9.9.9.{wrong.n}, {address}"}
        wrong.n += 1
        return client.post("/recruiter/login", json={"code": "X-1", "name": "Ana"}, headers=h).status_code

    wrong.n = 0
    assert [wrong("1.1.1.1") for _ in range(5)] == [401, 401, 401, 429, 429]
    assert wrong("2.2.2.2") == 401                        # someone else's typo is just a typo
    r = client.post("/recruiter/login", json={"code": c, "name": "Ana"}, headers={"X-Forwarded-For": "1.1.1.1"})
    assert r.status_code == 200                           # same address, right code: in
    monkeypatch.setattr(recruiters, "WRONG_WINDOW_S", -1.0)
    assert wrong("1.1.1.1") == 401                        # the minute passed


def test_the_wrong_code_count_stays_small(monkeypatch):
    monkeypatch.setattr(recruiters, "WRONG_ADDRESSES", 5)
    for n in range(12):
        client.post("/recruiter/login", json={"code": "X-1", "name": "Ana"}, headers={"X-Forwarded-For": f"1.1.1.{n}"})
    assert list(recruiters._wrong) == [f"1.1.1.{n}" for n in range(7, 12)]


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
    here = sign_in(code())
    h = sign_in(code("Prosper AI"))
    a, b = ask("Lana", "LkH"), ask("Lbea", "LkE")
    other = ask("Lana", "LpH")
    match("Lbea", "LkH")                                                                 # a match who never asked
    match("LpH", "LkE")                                                                  # a stand is not a candidate
    box = inbox(here)
    assert [r["id"] for r in box["requests"]] == [a, b]
    assert [s["id"] for s in box["stands"]] == ["LkH", "LkE"] and box["candidates_talked"] == 2
    row = box["requests"][0]
    assert (row["name"], row["headline"], row["score"], row["status"]) == ("Ana Ruiz", "Data engineer", 80, "requested")
    assert row["why"] == ["Both build data tools", "Madrid"] and row["can_answer"]
    assert "private quote" not in str(box) and "Lana" not in str(row)                     # no evidence, no profile id
    assert [r["id"] for r in inbox(h)["requests"]] == [other]
    for path in (f"/recruiter/intros/{a}/accept", f"/recruiter/intros/{a}/decline", f"/recruiter/intros/{a}/meeting/confirm"):
        assert client.post(path, json={}, headers=h).status_code == 404
    assert client.post(f"/recruiter/intros/{a}/meeting", json={"at": now().isoformat(), "place": "x"}, headers=h).status_code == 404
    assert store.intros[a].status == "requested"


def test_first_answer_counts_and_the_candidate_sees_who():
    c = code()
    iid = ask("Lana", "LkH")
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
    h = sign_in(code())
    iid = ask("Lana", "LkH")
    assert client.post(f"/recruiter/intros/{iid}/decline", headers=h).json()["status"] == "declined"
    mine = client.get("/profiles/Lana/intros", headers={"X-Edit-Token": TOKENS["Lana"]}).json()[0]
    assert mine["status"] == "declined" and "answered_by" not in mine


def test_meeting_both_ways():
    h = sign_in(code())
    iid = ask("Lana", "LkH")
    at = (FAIR_NOW + timedelta(hours=2)).isoformat()
    body = {"at": at, "place": "Stand 4"}
    assert client.post(f"/recruiter/intros/{iid}/meeting", json=body, headers=h).status_code == 409    # before the yes
    client.post(f"/recruiter/intros/{iid}/accept", headers=h)
    r = client.post(f"/recruiter/intros/{iid}/meeting", json=body, headers=h)
    assert r.json()["meeting"]["status"] == "proposed" and r.json()["meeting"]["proposed_by_you"]
    own = {"X-Edit-Token": TOKENS["Lana"]}
    assert client.post(f"/intros/{iid}/meeting", json={**body, "by": "Lana", "place": "Stand 5"}, headers=own).status_code == 200
    r = client.post(f"/recruiter/intros/{iid}/meeting/confirm", json={"at": at}, headers=h)
    assert r.json()["meeting"] == {**r.json()["meeting"], "status": "confirmed",
                                   "place": intros.stand_place("LkH"), "proposed_by_you": False}


def test_a_removed_stand_leaves_the_inbox_at_once():
    h = sign_in(code())
    iid = ask("Lana", "LkH")
    store.events[SLUG] = store.events[SLUG].model_copy(update={"stands": ["LkE"]})
    assert inbox(h)["requests"] == []
    assert client.post(f"/recruiter/intros/{iid}/accept", headers=h).status_code == 404


# ---- who answers for a stand ----

def test_a_fictional_stand_requires_a_team_code_before_it_can_take_requests():
    main = events.DEFAULT_EVENT.id                       # fictional attendees only take requests at the default event
    store.events[main] = events.record(main).model_copy(update={"stands": ["Ssim"], "stand_info": {"Ssim": StandInfo(company="Acme")}})
    person("Lzoe", "Zoe", slug=main)
    person("Lkim", "Kim", slug=main)
    with pytest.raises(intros.IntroError) as err:
        ask("Lzoe", "Ssim")
    assert err.value.code == "demo_stand" and not intros.for_person("Lzoe")
    r = client.post(f"/admin/events/{main}/recruiter-codes", json={"company": "acme"}, headers=AUTH)
    h = sign_in(r.json()["code"])
    iid = ask("Lkim", "Ssim")
    assert store.intros[iid].status == "requested"
    client.post(f"/recruiter/intros/{iid}/accept", headers=h)
    assert intros.propose_meeting(iid, "Lkim", FAIR_NOW + timedelta(hours=1), "Stand 1").meeting.status == "proposed"
    assert [row["id"] for row in inbox(h)["requests"]] == [iid]


def fill(to: str, n: int, slug: str = SLUG, start: int = 0) -> None:
    for k in range(start, start + n):
        person(f"Lq{k}", f"Q {k}", slug=slug)
        ask(f"Lq{k}", to)


def test_only_a_stand_with_a_live_code_takes_more_than_a_person():
    with pytest.raises(intros.IntroError) as e:
        ask("Lana", "LkH")
    assert e.value.code == "demo_stand"
    code()
    fill("LkH", intros.MAX_PENDING)
    fill("LkH", 2, start=10)
    fill("Lana", intros.MAX_PENDING, start=20)
    with pytest.raises(intros.IntroError) as e:
        ask("Lbea", "Lana")                               # a person's cap does not move
    assert (e.value.code, e.value.limit) == ("cap_reached", intros.MAX_PENDING)
    client.delete(CODES, params={"company": "Karumi"}, headers=AUTH)
    with pytest.raises(intros.IntroError) as e:
        ask("Lbea", "LkH")
    assert e.value.code == "demo_stand"


def test_the_cap_at_the_default_event_with_and_without_a_stand_list(monkeypatch):
    main = events.DEFAULT_EVENT.id
    person("LmH", "Initech · Hiring", slug=main)
    assert events.record(main).stands is None             # stands come from events.stand_ids, not the record
    monkeypatch.setattr(events, "stand_ids", lambda rec: ["LmH"] if rec.event.id == main else rec.stands or [])
    store.people["LmH"] = store.people["LmH"].model_copy(update={"extra": {"company": "Initech"}})
    r = client.post(f"/admin/events/{main}/recruiter-codes", json={"company": "Initech"}, headers=AUTH)
    assert r.status_code == 201, r.text
    monkeypatch.setattr(intros, "MAX_PENDING_STAND", 6)
    fill("LmH", 6, slug=main)
    person("Lzoe", "Zoe", slug=main)
    with pytest.raises(intros.IntroError) as e:
        ask("Lzoe", "LmH")
    assert e.value.limit == 6 and "already has 6 pending" in e.value.message
    assert "already has 6 pending" in str(mcp_server._intro_error(e.value))


def test_the_same_company_at_another_event_is_another_team():
    person("LoH", "Karumi · Hiring", slug="rec-other")
    store.events["rec-other"] = store.events["rec-other"].model_copy(update={
        "stands": ["LoH"], "stand_info": {"LoH": StandInfo(company="Karumi")}})
    person("Lzoe", "Zoe", slug="rec-other")
    other = "/admin/events/rec-other/recruiter-codes"
    c_here = code()
    c_there = client.post(other, json={"company": "Karumi"}, headers=AUTH).json()["code"]
    h_here, h_there = sign_in(c_here), sign_in(c_there)
    here, there = ask("Lana", "LkH"), ask("Lzoe", "LoH")
    assert [r["id"] for r in inbox(h_here)["requests"]] == [here]
    assert [r["id"] for r in inbox(h_there)["requests"]] == [there]
    assert inbox(h_there)["event"]["id"] == "rec-other" and inbox(h_there)["candidates_talked"] == 1
    for h, iid in ((h_here, there), (h_there, here)):
        assert client.post(f"/recruiter/intros/{iid}/accept", headers=h).status_code == 404
    client.delete(other, params={"company": "Karumi"}, headers=AUTH)
    assert client.get("/recruiter/inbox", headers=h_there).status_code == 401
    assert client.get("/recruiter/inbox", headers=h_here).status_code == 200


def test_shared_items_only_after_the_yes_and_only_what_was_ticked():
    items = [CardItem(id=f"s{n}", tier="secret", category="goal", text=t) for n, t in ((1, "Leaving in March"), (2, "Selling my company"))]
    vault.put_card(InterviewCard(person_id="Lana", items=items), "", None)
    h = sign_in(code())
    iid = ask("Lana", "LkH")
    box = inbox(h)
    assert "shared" not in box["requests"][0] and "March" not in str(box)
    vault.record_reveal("Lana", iid, ["s1"])              # even a reveal on file stays hidden before the yes
    assert "March" not in str(inbox(h))
    client.post(f"/recruiter/intros/{iid}/accept", headers=h)
    assert "March" not in str(inbox(h))
    meeting = intros.propose_meeting(iid, "Lana", FAIR_NOW + timedelta(hours=1), "Stand 1").meeting
    assert "March" not in str(inbox(h))
    assert client.post(f"/recruiter/intros/{iid}/meeting/confirm", json={"at": meeting.at.isoformat()}, headers=h).status_code == 200
    box = inbox(h)
    assert [s["text"] for s in box["requests"][0]["shared"]] == ["Leaving in March"] and "Selling" not in str(box)


def test_polls_reuse_the_event_lists_but_answers_and_erases_show_at_once(monkeypatch):
    monkeypatch.setattr(admin_mod, "CACHE_TTL", 60)
    walks = []
    real = admin_mod._conversations
    monkeypatch.setattr(admin_mod, "_conversations", lambda slug: walks.append(slug) or real(slug))
    h = sign_in(code())
    a, b = ask("Lana", "LkH"), ask("Lbea", "LkE")
    for _ in range(4):
        assert [r["id"] for r in inbox(h)["requests"]] == [a, b]
    assert walks == [SLUG]
    client.post(f"/recruiter/intros/{a}/accept", headers=h)
    assert [r["status"] for r in inbox(h)["requests"]] == ["accepted", "requested"] and walks == [SLUG]
    client.delete("/profiles/Lana", headers={"X-Edit-Token": TOKENS["Lana"]})
    assert [r["id"] for r in inbox(h)["requests"]] == [b]
    assert all("Lana" not in (m.a_id, m.b_id) for ix in recruiters._indexes.values() for m in ix.matches.values())


def test_erasing_a_candidate_removes_them_from_the_inbox():
    h = sign_in(code())
    ask("Lana", "LkH")
    assert client.delete("/profiles/Lana", headers={"X-Edit-Token": TOKENS["Lana"]}).status_code == 204
    assert inbox(h)["requests"] == []


# ---- The candidate requests the proposed slot. A recruiter must confirm it. ----

def preview(who: str, stand: str) -> dict:
    r = client.get(f"/stands/{stand}/meeting", params={"by": who}, headers={"X-Edit-Token": TOKENS[who]})
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store", r.text
    return r.json()


def request_slot(who: str, stand: str, proposal: dict):
    return client.post(f"/stands/{stand}/meeting", headers={"X-Edit-Token": TOKENS[who]},
                       json={"by": who, "at": proposal["at"], "target": proposal["target"]})


def booked(who: str, stand: str) -> str:
    match(who, stand)
    r = request_slot(who, stand, preview(who, stand))
    assert r.status_code == 200 and r.json()["meeting"]["status"] == "proposed", r.text
    return r.json()["id"]


def test_a_stand_cannot_name_itself_into_a_company():
    person("LxX", "Karumi · Sales")
    rec = store.events[SLUG]
    store.events[SLUG] = rec.model_copy(update={"stands": [*rec.stands, "LxX"]})
    code()
    assert not recruiters.answers("LxX", "Lana") and recruiters.answers("LkH", "Lana")


def test_only_a_confirmed_stand_counts_and_allows_the_candidate_to_reveal():
    vault.put_card(InterviewCard(person_id="Lana", items=[CardItem(id="s1", tier="secret", category="goal", text="Leaving in March")]), "", None)
    h = sign_in(code())
    owner = {"X-Edit-Token": TOKENS["Lana"]}
    assert client.get("/stands/LkH/meeting?by=Lana").status_code == 403
    assert client.get("/stands/LkH/meeting?by=Lana", headers={"X-Edit-Token": TOKENS["Lbea"]}).status_code == 403
    demo = preview("Lana", "LpH")
    assert not demo["staffed"]
    rejected = request_slot("Lana", "LpH", demo)
    assert rejected.status_code == 409 and rejected.json()["detail"]["code"] == "demo_stand"
    match("Lana", "LkH")
    proposal = preview("Lana", "LkH")
    assert proposal["staffed"] and proposal["target"] == "LkH"
    assert client.post("/stands/LkH/meeting", json={"by": "Lana"}, headers=owner).status_code == 422
    for changed in ({"target": "LpH"}, {"at": FAIR_NOW.isoformat()}):
        r = request_slot("Lana", "LkH", {**proposal, **changed})
        assert r.status_code == 409 and r.json()["detail"]["code"] == "meeting_changed"
    assert not intros.for_person("Lana") and not inbox(h)["requests"]
    r = request_slot("Lana", "LkH", proposal)
    assert r.status_code == 200 and not r.json()["can_reveal"]
    iid = r.json()["id"]
    assert request_slot("Lana", "LkH", proposal).json()["id"] == iid
    (row,) = inbox(h)["requests"]
    assert row["status"] == "accepted" and not row["can_answer"] and row["answered_by"] == ""
    assert row["meeting"]["status"] == "proposed" and not row["meeting"]["by_agents"] and not row["meeting"]["proposed_by_you"]
    assert row["shared"] == [] and row["meeting"]["at"] == proposal["at"]
    before = client.get(f"/events/{SLUG}/stats").json()
    assert before["double_yes"] == before["meetings"] == 0
    reveal = {"by": "Lana", "revealed_item_ids": ["s1"]}
    denied = client.post(f"/intros/{iid}/reveal", headers=owner, json=reveal)
    assert denied.status_code == 409 and denied.json()["detail"]["code"] == "no_meeting"
    assert "March" not in str(inbox(h))
    assert client.post(f"/recruiter/intros/{iid}/meeting/confirm", json={"at": row["meeting"]["at"]}, headers=h).status_code == 200
    (row,) = inbox(h)["requests"]
    assert row["meeting"]["status"] == "confirmed" and row["answered_by"] == "Ana P" and row["shared"] == []
    after = client.get(f"/events/{SLUG}/stats").json()
    assert after["double_yes"] == after["meetings"] == 1
    (mine,) = client.get("/profiles/Lana/intros", headers=owner).json()
    assert (mine["other_id"], mine["answered_by"], mine["can_reveal"]) == ("LkH", "Ana P", True)
    assert client.post(f"/intros/{iid}/reveal", headers=owner, json=reveal).status_code == 200
    assert [s["text"] for s in inbox(h)["requests"][0]["shared"]] == ["Leaving in March"]
    assert client.post(f"/recruiter/intros/{iid}/meeting/cancel", headers=h).status_code == 200
    assert "March" not in str(inbox(h))
    assert client.post(f"/intros/{iid}/reveal", headers=owner, json=reveal).status_code == 409
    cancelled = client.get(f"/events/{SLUG}/stats").json()
    assert cancelled["double_yes"] == cancelled["meetings"] == 0


def test_the_team_can_cancel_its_own_meetings_only():
    h = sign_in(code())
    code("Prosper AI")
    own, other = booked("Lana", "LkH"), booked("Lbea", "LpH")
    assert client.post(f"/recruiter/intros/{other}/meeting/cancel", headers=h).status_code == 404
    r = client.post(f"/recruiter/intros/{own}/meeting/cancel", headers=h)
    assert r.status_code == 200 and r.json()["meeting"]["status"] == "cancelled" and r.json()["shared"] == []
    assert store.intros[other].meeting.status == "proposed"


def test_booking_from_the_fair_waits_for_the_team_and_has_a_cap(monkeypatch):
    code()
    monkeypatch.setattr(intros, "MAX_PENDING_STAND", 1)
    booked("Lana", "LkH")
    r = request_slot("Lbea", "LkH", preview("Lbea", "LkH"))
    assert r.status_code == 409 and r.json()["detail"]["code"] == "cap_reached"
    client.delete(CODES, params={"company": "Karumi"}, headers=AUTH)
    r = request_slot("Lbea", "LkH", preview("Lbea", "LkH"))
    assert r.status_code == 409 and r.json()["detail"]["code"] == "demo_stand"


def test_a_candidates_new_time_also_waits_for_the_team():
    h = sign_in(code())
    iid = booked("Lana", "LkH")
    at = FAIR_NOW + timedelta(hours=5)
    assert intros.propose_meeting(iid, "Lana", at, "Coffee bar").meeting.status == "proposed"
    r = client.post(f"/recruiter/intros/{iid}/meeting", json={"at": at.isoformat(), "place": "Stand 1"}, headers=h)
    assert r.status_code == 200 and r.json()["meeting"]["proposed_by_you"] and r.json()["answered_by"] == "Ana P"
    assert intros.confirm_meeting(iid, "Lana").meeting.status == "confirmed"


def test_legacy_auto_proposal_is_not_a_request_and_cannot_be_confirmed():
    h = sign_in(code())
    match("Lana", "LkH")
    old = intros.book(store.results["Lana"][0], "Lana")
    assert old.meeting.by_agents and not inbox(h)["requests"]
    assert client.post(f"/recruiter/intros/{old.id}/meeting/confirm", json={"at": old.meeting.at.isoformat()}, headers=h).status_code == 404
    assert client.get("/profiles/Lana/intros", headers={"X-Edit-Token": TOKENS["Lana"]}).json()[0]["simulated"]
    slot = preview("Lana", "LkH")
    assert datetime.fromisoformat(slot["at"]) == old.meeting.at
    assert request_slot("Lana", "LkH", slot).json()["id"] != old.id
    assert len(inbox(h)["requests"]) == 1


def test_preview_does_not_hold_a_slot_and_a_negative_result_cannot_be_bypassed():
    code()
    slot = preview("Lana", "LkH")
    assert preview("Lbea", "LkH")["at"] == slot["at"]
    assert request_slot("Lana", "LkH", slot).status_code == 200
    assert request_slot("Lbea", "LkH", slot).json()["detail"]["code"] == "meeting_changed"
    match("Lbea", "LkH")
    store.results["Lbea"] = [store.results["Lbea"][0].model_copy(update={"is_match": False})]
    assert request_slot("Lbea", "LkH", slot).json()["detail"]["code"] == "not_a_match"
    assert not intros.for_person("Lbea")
