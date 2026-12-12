"""Part 4. Meetings v2: cancelling, the recruiter's email, the waitlist and the slot offers. No network, no Resend."""
import threading
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app import people
from app.contracts import MatchResult, Person, Verdict, now
from app.main import app
from app.matching import vault
from app.platform import admin as admin_mod
from app.platform import auth, events, intros, meeting_clock, recruiters, waitlist
from app.platform.models import EventRecord, Intro, Meeting, StandInfo
from app.platform.store import store

client = TestClient(app)
AUTH = {"Authorization": "Bearer " + "t" * 40}
SLUG = "mv2-fair"
TOKENS: dict[str, str] = {}
REC_EMAIL = "rita.kim@karumi.example"
CAND_EMAIL = "ana.ruiz@mail.example"
SENT: list[tuple] = []


def person(pid: str, name: str, email: str = "") -> None:
    store.people[pid] = Person(id=pid, source="live", display_name=name, email=email)
    store.event_of[pid] = SLUG
    TOKENS[pid] = auth.new_token(pid)


@pytest.fixture(autouse=True)
def fair(monkeypatch):
    monkeypatch.setenv("ADMIN_TOKEN", "t" * 40)
    monkeypatch.setenv("MEETING_CLOCK", "0")
    monkeypatch.setattr(admin_mod, "CACHE_TTL", 0)
    for name in ("send_reminder", "send_cancelled", "send_spot_offer", "send_contacts"):
        monkeypatch.setattr(people, name, lambda *a, _n=name: SENT.append((_n, *a)) or {}, raising=False)
    SENT.clear()
    tables = ("people", "event_of", "edit_tokens", "results", "intros", "events", "recruiter_codes", "recruiter_sessions",
              "slot_offers")
    before = {t: set(getattr(store, t)) for t in tables}
    recruiters._wrong.clear()
    recruiters.forget_indexes()
    vault._reset()
    base = events.record(events.DEFAULT_EVENT.id).event
    store.events[SLUG] = EventRecord(event=base.model_copy(update={"id": SLUG, "name": "Fair"}), created_at=now())
    for pid, name in (("Mh", "Karumi · Hiring"), ("Me", "Karumi · Engineering"), ("Mp", "Prosper AI · Hiring")):
        person(pid, name)
    store.events[SLUG] = store.events[SLUG].model_copy(update={
        "stands": ["Mh", "Me", "Mp"], "stand_info": {"Mh": StandInfo(company="Karumi"), "Me": StandInfo(company="Karumi")}})
    for pid, name in (("C1", "Ana Ruiz"), ("C2", "Bea Gil"), ("C3", "Cleo Vega"), ("C4", "Dani Roca"),
                      ("C5", "Eva Mir"), ("C6", "Fran Sol")):
        person(pid, name, email=CAND_EMAIL if pid == "C1" else f"{pid.lower()}@mail.example")
    yield
    for t, keys in before.items():
        table = getattr(store, t)
        for k in set(table) - keys:
            table.pop(k, None)
    recruiters._wrong.clear()
    recruiters.forget_indexes()
    vault._reset()


def match(a: str, b: str, score: int = 80, is_match: bool = True) -> str:
    cid = f"c-{a}-{b}"
    v = Verdict(a_id=a, b_id=b, value_for_a=4, value_for_b=4, dealbreaker_hit=False, evidence=["quote"],
                first_question="q", reasons=["Both build data tools"], outcome="yes" if is_match else "no")
    store.results[a] = [*store.results.get(a, []),
                        MatchResult(a_id=a, b_id=b, is_match=is_match, score=score, verdict=v, conversation_id=cid)]
    return cid


def meet(cand: str, stand: str, hours: float = 2, status: str = "confirmed", with_match: bool = True,
         email: str = REC_EMAIL, place: str = "Mesa 1, zona central") -> Intro:
    """An accepted intro (the candidate asked, the stand said yes) with a meeting `hours` from now."""
    cid = match(cand, stand) if with_match else f"x-{cand}-{stand}"
    t = now()
    i = Intro(id=f"i-{cand}-{stand}", match_id=cid, a_id=cand, b_id=stand, score=80, first_question="q", from_id=cand,
              to_id=stand, status="accepted", created_at=t, decided_at=t, answered_by="Rita", recruiter_email=email,
              meeting=Meeting(at=t + timedelta(hours=hours), place=place, proposed_by=stand, status=status, updated_at=t))
    store.intros[i.id] = i
    return i


def cand_cancel(iid: str, by: str):
    return client.post(f"/intros/{iid}/meeting/cancel", json={"by": by}, headers={"X-Edit-Token": TOKENS[by]})


def code(company: str = "Karumi") -> str:
    r = client.post(f"/admin/events/{SLUG}/recruiter-codes", json={"company": company}, headers=AUTH)
    return r.json()["code"]


def sign_in(c: str, name: str = "Rita K", email: str = REC_EMAIL) -> dict:
    r = client.post("/recruiter/login", json={"code": c, "name": name, "email": email})
    assert r.status_code == 200, r.text
    return {"X-Recruiter-Token": r.json()["token"]}


def waiting(*cands: tuple[str, int, bool], stand: str = "Mh") -> None:
    for cand, score, is_match in cands:
        match(cand, stand, score, is_match)


def offers() -> list:
    return sorted(store.slot_offers.values(), key=lambda o: o.created_at)


# ---- recruiter login and email ---------------------------------------------------------------------------------------

def test_login_needs_a_valid_email_and_keeps_it_private():
    c = code()
    for bad in ("", "ana", "ana@", "@x.com", "a b@x.com", "a@b", "a@b.c" + "x" * 130):
        r = client.post("/recruiter/login", json={"code": c, "name": "Ana", "email": bad})
        assert r.status_code in (422,), bad
    assert client.post("/recruiter/login", json={"code": c, "name": "Ana"}).status_code == 422
    r = client.post("/recruiter/login", json={"code": c, "name": "Ana", "email": f" {REC_EMAIL} "})
    assert r.status_code == 200 and REC_EMAIL not in r.text
    assert [s.email for s in store.recruiter_sessions.values()] == [REC_EMAIL]


def test_recruiter_email_lands_on_the_intro_when_they_accept_propose_confirm_cancel():
    c = code()
    h = sign_in(c)
    i = intros.request(match("C2", "Mh"), "C2")
    assert i.recruiter_email == ""
    assert client.post(f"/recruiter/intros/{i.id}/accept", headers=h).status_code == 200
    assert store.intros[i.id].recruiter_email == REC_EMAIL
    for email in (REC_EMAIL, "other@karumi.example"):
        store.intros[i.id] = store.intros[i.id].model_copy(update={"recruiter_email": ""})
        h2 = sign_in(c, email=email)
        at = (now() + timedelta(hours=3)).isoformat()
        assert client.post(f"/recruiter/intros/{i.id}/meeting", json={"at": at, "place": "Mesa 2"}, headers=h2).status_code == 200
        assert store.intros[i.id].recruiter_email == email
    # confirm: the candidate proposes, the recruiter confirms
    store.intros[i.id] = store.intros[i.id].model_copy(update={"recruiter_email": ""})
    intros.propose_meeting(i.id, "C2", now() + timedelta(hours=4), "Terraza")
    assert client.post(f"/recruiter/intros/{i.id}/meeting/confirm", json={}, headers=h).status_code == 200
    assert store.intros[i.id].recruiter_email == REC_EMAIL
    store.intros[i.id] = store.intros[i.id].model_copy(update={"recruiter_email": ""})
    assert client.post(f"/recruiter/intros/{i.id}/meeting/cancel", headers=h).status_code == 200
    assert store.intros[i.id].recruiter_email == REC_EMAIL


# ---- cancel ----------------------------------------------------------------------------------------------------------

def test_either_side_cancels_twice_is_fine_and_rows_hold_no_emails():
    i = meet("C1", "Mh")
    r = cand_cancel(i.id, "C1")
    assert r.status_code == 200
    m = r.json()["meeting"]
    assert m["status"] == "cancelled" and m["cancelled_by_you"] is True
    assert cand_cancel(i.id, "C1").json()["meeting"]["status"] == "cancelled"
    assert store.intros[i.id].meeting.cancelled_by == "C1"
    h = sign_in(code())
    row = client.post(f"/recruiter/intros/{i.id}/meeting/cancel", headers=h).json()   # the other side, after it was cancelled
    assert row["meeting"]["status"] == "cancelled" and row["meeting"]["cancelled_by_you"] is False
    assert store.intros[i.id].meeting.cancelled_by == "C1"                           # the first canceller stays
    for text in (r.text, str(row), client.get("/profiles/C1/intros", headers={"X-Edit-Token": TOKENS["C1"]}).text,
                 client.get("/recruiter/inbox", headers=h).text):
        assert REC_EMAIL not in text and CAND_EMAIL not in text and "recruiter_email" not in text


def test_the_recruiter_cancels_and_the_candidate_sees_it():
    i = meet("C1", "Mh")
    h = sign_in(code())
    row = client.post(f"/recruiter/intros/{i.id}/meeting/cancel", headers=h).json()
    assert row["meeting"]["status"] == "cancelled" and row["meeting"]["cancelled_by_you"] is True
    mine = client.get("/profiles/C1/intros", headers={"X-Edit-Token": TOKENS["C1"]}).json()[0]
    assert mine["meeting"]["status"] == "cancelled" and mine["meeting"]["cancelled_by_you"] is False
    assert ("send_cancelled", store.intros[i.id], "Mh") in SENT


def test_cancel_rules_owner_party_and_nothing_to_cancel():
    i = meet("C1", "Mh")
    assert client.post(f"/intros/{i.id}/meeting/cancel", json={"by": "C1"}, headers={"X-Edit-Token": TOKENS["C2"]}).status_code == 403
    assert cand_cancel(i.id, "C2").status_code == 404                     # not a party
    store.intros[i.id] = i.model_copy(update={"meeting": None})
    assert cand_cancel(i.id, "C1").status_code == 409
    assert client.post("/intros/nope/meeting/cancel", json={"by": "C1"}, headers={"X-Edit-Token": TOKENS["C1"]}).status_code == 404


def test_a_cancelled_meeting_cannot_be_confirmed_and_can_be_proposed_again():
    i = meet("C1", "Mh", status="proposed")
    cand_cancel(i.id, "C1")
    with pytest.raises(intros.IntroError) as e:
        intros.confirm_meeting(i.id, "C1")
    assert e.value.code == "no_meeting"
    again = intros.propose_meeting(i.id, "C1", now() + timedelta(hours=5), "Terraza")
    assert again.meeting.status == "proposed" and again.meeting.cancelled_by == ""


def test_a_cancelled_meeting_frees_its_slot():
    a = meet("C1", "Mh", hours=2)
    waiting(("C3", 70, True))
    cand_cancel(a.id, "C1")
    o = offers()[-1]
    assert waitlist.slots(o, now())[0]["at"] == a.meeting.at                 # free again: it is the first choice
    b = meet("C2", "Mh", hours=2, with_match=False)                           # a live meeting of the stand at that time
    assert all(s["at"] != a.meeting.at for s in waitlist.slots(o, now()))
    cand_cancel(b.id, "C2")
    assert waitlist.slots(o, now())[0]["at"] == a.meeting.at                 # and free once that one is cancelled too


# ---- the waitlist ----------------------------------------------------------------------------------------------------

def test_candidate_cancel_offers_the_top_ranked_waitlisted_candidate_for_15_minutes():
    i = meet("C1", "Mh")
    waiting(("C2", 70, True), ("C3", 90, True), ("C4", 99, False), ("C5", 60, True))
    cand_cancel(i.id, "C1")
    (o,) = offers()
    assert o.candidate_id == "C3" and o.status == "open" and o.skipped == [] and o.freed_from == i.id
    assert o.expires_at - o.created_at == timedelta(minutes=15)
    assert (o.slug, o.company, o.stand_id, o.at, o.place) == (SLUG, "Karumi", "Mh", i.meeting.at, i.meeting.place)
    assert SENT[-1] == ("send_spot_offer", o)


def test_ranking_match_first_then_score_then_earliest():
    i = meet("C1", "Mh")
    waiting(("C2", 70, True), ("C3", 70, True), ("C4", 95, False), ("C5", 70, True))
    ranked = [c for c, _ in waitlist.ranked(SLUG, ["Mh", "Me"], "C1", [])]
    assert ranked == ["C2", "C3", "C5", "C4"]                      # equal scores: the earliest result first
    match("C5", "Me", 88, True)                                    # a better result against the company's other stand
    assert [c for c, _ in waitlist.ranked(SLUG, ["Mh", "Me"], "C1", [])][0] == "C5"
    assert i.id


def test_exclusions_canceller_live_meeting_declined_pair_skipped_no_owner_erased_and_not_in_event():
    i = meet("C1", "Mh")
    waiting(("C2", 90, True), ("C3", 80, True), ("C4", 70, True), ("C5", 60, True), ("C6", 50, True))
    meet("C2", "Me", with_match=False)                             # a live meeting with the company's other stand
    store.intros["dec"] = Intro(id="dec", match_id="m", a_id="C3", b_id="Mh", score=1, first_question="q", from_id="C3",
                                to_id="Mh", status="declined", created_at=now())
    del store.edit_tokens["C4"]                                    # nobody can sign in for C4
    store.event_of["C5"] = "elsewhere"
    ranked = lambda skipped=(): [c for c, _ in waitlist.ranked(SLUG, ["Mh", "Me"], "C1", list(skipped))]  # noqa: E731
    assert ranked() == ["C6"]
    assert ranked(["C6"]) == []
    from app.platform import tombstone
    tombstone.mark("C6")
    try:
        assert ranked() == []
    finally:
        tombstone._reset()
    assert i.id


def test_a_cancelled_meeting_with_the_company_does_not_exclude():
    i = meet("C1", "Mh")
    meet("C2", "Me", status="cancelled")
    waiting(("C2", 90, True))
    cand_cancel(i.id, "C1")
    assert offers()[0].candidate_id == "C2"


def test_empty_waitlist_gives_no_offer():
    i = meet("C1", "Mh")
    cand_cancel(i.id, "C1")
    assert offers() == [] and not [s for s in SENT if s[0] == "send_spot_offer"]


def test_a_recruiter_cancel_starts_no_waitlist():
    i = meet("C1", "Mh")
    waiting(("C2", 90, True))
    client.post(f"/recruiter/intros/{i.id}/meeting/cancel", headers=sign_in(code()))
    assert offers() == []


def test_candidate_to_candidate_meeting_starts_no_waitlist():
    i = meet("C1", "C2", with_match=False)
    waiting(("C3", 90, True))
    assert cand_cancel(i.id, "C1").status_code == 200 and offers() == []


# ---- offers ----------------------------------------------------------------------------------------------------------

def start_offer(*waiters: tuple[str, int, bool], hours: float = 2) -> tuple[Intro, object]:
    i = meet("C1", "Mh", hours=hours)
    waiting(*waiters)
    cand_cancel(i.id, "C1")
    return i, offers()[-1]


def get_offer(o, by: str, token_of: str | None = None):
    return client.get(f"/offers/{o.id}", params={"by": by}, headers={"X-Edit-Token": TOKENS[token_of or by]})


def test_get_offer_only_for_the_offered_candidate():
    i, o = start_offer(("C2", 90, True), ("C3", 80, True))
    assert get_offer(o, "C3").status_code == 404 and get_offer(o, "C3", "C3").status_code == 404
    assert get_offer(o, "C2", "C3").status_code == 404                           # someone else's token for the right pid
    assert client.get(f"/offers/{o.id}", params={"by": "C2"}).status_code == 404  # no token
    assert client.get("/offers/nope", params={"by": "C2"}, headers={"X-Edit-Token": TOKENS["C2"]}).status_code == 404
    r = get_offer(o, "C2")
    assert r.status_code == 200
    body = r.json()
    assert set(body) == {"id", "company", "stand_name", "at", "place", "status", "expires_at", "slots"}
    assert (body["company"], body["stand_name"], body["status"]) == ("Karumi", "Karumi · Hiring", "open")
    s = body["slots"]
    assert s[0]["place"] == i.meeting.place and s[0]["at"].startswith(i.meeting.at.isoformat()[:19])
    assert 1 < len(s) <= 6
    assert "@" not in r.text


def test_slots_skip_busy_times_of_the_stand_and_the_candidate_and_taken_places():
    i = meet("C1", "Mh")
    waiting(("C2", 90, True))
    cand_cancel(i.id, "C1")
    o = offers()[-1]
    t0 = waitlist.slots(o, now())
    extra = t0[1]
    other = meet("C4", "Mh", with_match=False)                                      # the stand is busy at `extra`
    store.intros[other.id] = other.model_copy(update={"meeting": other.meeting.model_copy(update={"at": extra["at"], "place": "Terraza"})})
    mine = meet("C2", "Mp", with_match=False)                                       # C2 is busy 30 min around his meeting
    busy = t0[2]["at"]
    store.intros[mine.id] = mine.model_copy(update={"meeting": mine.meeting.model_copy(update={"at": busy})})
    got = waitlist.slots(o, now())
    ats = [s["at"] for s in got]
    assert extra["at"] not in ats
    assert all(abs(a - busy) >= timedelta(minutes=30) for a in ats)
    assert all(now() < a <= now() + timedelta(hours=3) for a in ats[1:]) and len(got) <= 6


def test_claim_makes_an_accepted_intro_with_a_confirmed_meeting():
    i, o = start_offer(("C2", 90, True))
    slot = get_offer(o, "C2").json()["slots"][1]
    r = client.post(f"/offers/{o.id}/claim", json={"by": "C2", **slot}, headers={"X-Edit-Token": TOKENS["C2"]})
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "accepted" and r.json()["meeting"]["status"] == "confirmed"
    assert REC_EMAIL not in r.text
    new = next(x for x in store.intros.values() if x.id != i.id and {x.from_id, x.to_id} == {"C2", "Mh"})
    assert new.status == "accepted" and new.recruiter_email == REC_EMAIL and new.meeting.status == "confirmed"
    assert new.meeting.place == slot["place"] and new.meeting.proposed_by == "Mh"
    assert store.slot_offers[o.id].status == "claimed"
    again = client.post(f"/offers/{o.id}/claim", json={"by": "C2", **slot}, headers={"X-Edit-Token": TOKENS["C2"]})
    assert again.status_code == 409 and again.json()["detail"]["code"] == "offer_expired"


def test_claim_reuses_the_existing_request():
    i, o = start_offer(("C2", 90, True))
    req = Intro(id="req", match_id="c-C2-Mh", a_id="C2", b_id="Mh", score=80, first_question="q", from_id="C2", to_id="Mh",
                status="requested", created_at=now())
    store.intros["req"] = req
    slot = waitlist.slots(o, now())[0]
    got = waitlist.claim(o.id, "C2", slot["at"], slot["place"])
    assert got.id == "req" and got.status == "accepted" and got.meeting.status == "confirmed"


def test_claim_needs_an_offered_slot_and_an_open_unexpired_offer():
    i, o = start_offer(("C2", 90, True), ("C3", 80, True))
    hdr = {"X-Edit-Token": TOKENS["C2"]}
    slot = waitlist.slots(o, now())[0]
    bad = client.post(f"/offers/{o.id}/claim", json={"by": "C2", "at": slot["at"].isoformat(), "place": "Nowhere"}, headers=hdr)
    assert bad.status_code == 409 and bad.json()["detail"]["code"] == "slot_taken"
    other = client.post(f"/offers/{o.id}/claim", json={"by": "C3", **{k: str(v) for k, v in slot.items()}},
                        headers={"X-Edit-Token": TOKENS["C3"]})
    assert other.status_code == 404                                                  # not offered to C3
    # the stand books that time meanwhile
    busy = meet("C4", "Mh", with_match=False)
    store.intros[busy.id] = busy.model_copy(update={"meeting": busy.meeting.model_copy(update={"at": slot["at"], "place": "Terraza"})})
    gone = client.post(f"/offers/{o.id}/claim", json={"by": "C2", "at": slot["at"].isoformat(), "place": slot["place"]}, headers=hdr)
    assert gone.status_code == 409 and gone.json()["detail"]["code"] == "slot_taken"
    late = now() + timedelta(minutes=16)
    with pytest.raises(intros.IntroError) as e:
        waitlist.claim(o.id, "C2", slot["at"], slot["place"], now=late)
    assert e.value.code == "offer_expired"
    assert store.slot_offers[o.id].status == "expired"
    assert [x.candidate_id for x in offers()] == ["C2", "C3"]                       # and it passed on


def test_expired_offer_reads_as_expired_and_has_no_slots():
    i, o = start_offer(("C2", 90, True))
    v = waitlist.view(o.id, "C2", now=now() + timedelta(minutes=20))
    assert v["status"] == "expired" and v["slots"] == []


def test_decline_passes_to_the_next_candidate_and_records_the_chain():
    i, o = start_offer(("C2", 90, True), ("C3", 80, True), ("C4", 70, True))
    r = client.post(f"/offers/{o.id}/decline", json={"by": "C2"}, headers={"X-Edit-Token": TOKENS["C2"]})
    assert r.status_code == 204
    first, second = offers()
    assert first.status == "declined" and second.candidate_id == "C3" and second.skipped == ["C2"] and second.status == "open"
    client.post(f"/offers/{second.id}/decline", json={"by": "C3"}, headers={"X-Edit-Token": TOKENS["C3"]})
    third = offers()[-1]
    assert third.candidate_id == "C4" and third.skipped == ["C2", "C3"]
    assert client.post(f"/offers/{second.id}/decline", json={"by": "C3"}, headers={"X-Edit-Token": TOKENS["C3"]}).status_code == 204
    assert len(offers()) == 3                                                        # declining twice does nothing more
    assert client.post(f"/offers/{third.id}/decline", json={"by": "C2"}, headers={"X-Edit-Token": TOKENS["C2"]}).status_code == 404
    client.post(f"/offers/{third.id}/decline", json={"by": "C4"}, headers={"X-Edit-Token": TOKENS["C4"]})
    assert len(offers()) == 3 and offers()[-1].status == "declined"                  # end of the list


def test_expiry_by_the_clock_passes_on_with_the_chain():
    i, o = start_offer(("C2", 90, True), ("C3", 80, True))
    meeting_clock.tick(o.expires_at - timedelta(seconds=1))
    assert [x.status for x in offers()] == ["open"]
    meeting_clock.tick(o.expires_at)
    first, second = offers()
    assert first.status == "expired" and second.candidate_id == "C3" and second.skipped == ["C2"]
    assert second.expires_at == o.expires_at + timedelta(minutes=15)
    meeting_clock.tick(o.expires_at)                                                 # same moment again: nothing new
    assert len(offers()) == 2


def test_no_offer_when_the_freed_time_has_already_come():
    i = meet("C1", "Mh", hours=2)
    waiting(("C2", 90, True))
    fresh = intros.cancel_meeting(i.id, "C1", now=now() + timedelta(hours=3))
    assert fresh.meeting.status == "cancelled" and offers() == []


def test_erasing_a_candidate_removes_their_offers():
    from app.platform import erase
    i, o = start_offer(("C2", 90, True))
    erase.erase_profile("C2")
    assert o.id not in store.slot_offers


def test_the_lifespan_loop_is_off_with_meeting_clock_0_and_never_blocks_startup(monkeypatch):
    assert meeting_clock.start() is None
    with TestClient(app) as c:
        assert c.get("/health").status_code == 200
        assert not [t for t in threading.enumerate() if t.name == "meeting-clock"]
    monkeypatch.setenv("MEETING_CLOCK", "1")
    monkeypatch.setattr(meeting_clock, "TICK_SECONDS", 3600)
    monkeypatch.setattr(meeting_clock, "run", lambda stop, every=0: stop.wait())
    with TestClient(app) as c:
        assert c.get("/health").status_code == 200
        assert [t for t in threading.enumerate() if t.name == "meeting-clock"]
    assert not [t for t in threading.enumerate() if t.name == "meeting-clock" and t.is_alive()]


def test_a_candidate_without_an_email_is_skipped_on_the_waitlist():
    person("C7", "Gil Paz", email="")                                    # joined without an address: would never see it
    i = meet("C1", "Mh")
    waiting(("C7", 99, True), ("C3", 60, True))
    cand_cancel(i.id, "C1")
    assert offers()[-1].candidate_id == "C3"


def test_cancel_does_not_wait_for_resend(monkeypatch):
    started = threading.Event()
    release = threading.Event()

    def slow(*_a):
        started.set()
        release.wait(5)

    monkeypatch.setenv("RESEND_API_KEY", "re_test_not_real")
    monkeypatch.setattr(people, "send_cancelled", slow, raising=False)
    i = meet("C1", "Mh")
    try:
        assert cand_cancel(i.id, "C1").status_code == 200                # returned while the send is still blocked
        assert started.wait(2)
    finally:
        release.set()
