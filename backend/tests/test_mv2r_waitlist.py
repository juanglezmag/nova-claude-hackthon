"""Meetings v2 round 2, Emilio's points 3 and 4: the freed-place waitlist and the claim under the intros lock."""
import threading
from datetime import datetime, timedelta

import pytest
from test_mv2r_support import (MAILS, REC_EMAIL, SLUG, TOKENS, cand_cancel, claim, client, code, fair, grid, hdr,  # noqa: F401
                               match, meet, offers, open_offer, person, rec_post, sent, verified_session, waiting)

from app.contracts import now
from app.people.meeting import spots_for
from app.platform import erase, intros, meeting_clock, tombstone, waitlist
from app.platform.store import store

pytestmark = pytest.mark.usefixtures("fair")


def freed(cand="Rc1", stand="RkH", hours=30):
    """Rc1 has a confirmed meeting with the stand, then cancels it: the waitlist starts."""
    i = meet(cand, stand, hours=hours)
    assert cand_cancel(i.id, cand).status_code == 200
    return i


# ---- point 4: when a waitlist starts ---------------------------------------------------------------------------------

def test_a_candidate_cancelling_a_confirmed_meeting_offers_it_to_the_best_match():
    waiting(("Rc2", 70, True), ("Rc3", 90, True))
    i = freed()
    o, = offers(i.id)
    assert o.candidate_id == "Rc3" and o.status == "open" and o.company == "Karumi" and o.stand_id == "RkH"
    assert o.expires_at - o.created_at == timedelta(minutes=15) and o.at == i.meeting.at
    assert sent("send_spot_offer") == [("send_spot_offer", o)]
    assert sent("send_cancelled")[0][2] == "Rc1"


def test_a_recruiter_cancelling_starts_no_waitlist():
    waiting(("Rc2", 90, True))
    i = meet("Rc1", "RkH")
    h = verified_session(code())
    assert rec_post(f"/intros/{i.id}/meeting/cancel", h).status_code == 200
    assert offers() == [] and sent("send_spot_offer") == []


def test_cancelling_a_meeting_that_was_only_proposed_starts_nothing():
    waiting(("Rc2", 90, True))
    i = meet("Rc1", "RkH", status="proposed", proposed_by="Rc1")
    assert cand_cancel(i.id, "Rc1").status_code == 200
    assert offers() == []


def test_two_candidates_cancelling_each_others_meeting_start_nothing():
    person("Rd1"), person("Rd2")
    waiting(("Rc2", 90, True))
    i = meet("Rd1", "Rd2")
    assert cand_cancel(i.id, "Rd1").status_code == 200
    assert offers() == []


def test_one_chain_per_cancelled_meeting_cancel_twice_and_nobody_reopens_it():
    waiting(("Rc2", 90, True), ("Rc3", 80, True), ("Rc4", 70, True))
    i = freed()
    assert len(offers()) == 1
    assert cand_cancel(i.id, "Rc1").status_code == 200                    # twice
    assert len(offers()) == 1 and len(sent("send_spot_offer")) == 1
    h = verified_session(code())
    for n in range(3):                                                   # cancelling is final (#309): no proposing, no loop
        r = client.post(f"/intros/{i.id}/meeting", headers=hdr("Rc1"),
                        json={"by": "Rc1", "at": grid(40 + n).isoformat(), "place": "Mesa 4"})
        assert r.status_code == 409 and r.json()["detail"]["code"] == "cancelled"
        assert rec_post(f"/intros/{i.id}/meeting", h, {"at": grid(40 + n).isoformat(), "place": "Mesa 4"}).status_code == 409
        assert cand_cancel(i.id, "Rc1").status_code == 200
    assert store.intros[i.id].meeting.status == "cancelled"
    assert len(offers()) == 1 and len(sent("send_spot_offer")) == 1


def test_a_chain_offers_to_five_candidates_at_most():
    for n, pid in enumerate(("Rc2", "Rc3", "Rc4", "Rc5", "Rc6", "Rc7", "Rc8")):
        waiting((pid, 90 - n, True))
    i = freed()
    for _ in range(10):
        live = [o for o in offers(i.id) if o.status == "open"]
        if not live:
            break
        assert client.post(f"/offers/{live[0].id}/decline", json={"by": live[0].candidate_id},
                           headers=hdr(live[0].candidate_id)).status_code == 204
    chain = offers(i.id)
    assert len(chain) == 5 and [o.status for o in chain] == ["declined"] * 5
    assert len({o.candidate_id for o in chain}) == 5 and "Rc1" not in {o.candidate_id for o in chain}
    assert len(sent("send_spot_offer")) == 5


def test_the_offered_place_is_the_stand_place_never_a_table():
    waiting(("Rc2", 90, True))
    i = meet("Rc1", "RkH", place="Mesa fantasma del sótano")             # an old table label on the freed meeting
    cand_cancel(i.id, "Rc1")
    o, = offers(i.id)
    stand = intros.stand_place("RkH")
    assert stand == "Stand 1 · Karumi"
    view = client.get(f"/offers/{o.id}", params={"by": "Rc2"}, headers=hdr("Rc2")).json()
    assert view["slots"] and {s["place"] for s in view["slots"]} == {stand}
    assert not {s["place"] for s in view["slots"]} & set(spots_for())
    typed = view["slots"][0]
    r = client.post(f"/offers/{o.id}/claim", json={"by": "Rc2", "at": typed["at"], "place": "Mesa 1, zona central"},
                    headers=hdr("Rc2"))
    assert r.status_code == 409 and r.json()["detail"]["code"] == "slot_taken"
    assert claim(o, "Rc2", typed).status_code == 200
    assert next(v for v in store.intros.values() if v.from_id == "Rc2").meeting.place == stand


def test_the_freed_time_is_kept_at_the_stand_place():
    waiting(("Rc2", 90, True))
    i = freed()
    o, = offers(i.id)
    view = client.get(f"/offers/{o.id}", params={"by": "Rc2"}, headers=hdr("Rc2")).json()
    assert view["slots"][0]["place"] == i.meeting.place == intros.stand_place("RkH") and 1 < len(view["slots"]) <= 6


def test_extra_slots_respect_one_meeting_per_stand_and_slot():
    waiting(("Rc2", 90, True))
    i = freed()
    o, = offers(i.id)
    before = client.get(f"/offers/{o.id}", params={"by": "Rc2"}, headers=hdr("Rc2")).json()["slots"]
    extra = before[1]
    at = datetime.fromisoformat(extra["at"].replace("Z", "+00:00"))
    # the same stand is busy then with the OTHER Karumi agent (RkE), and with a meeting booked as plain "Stand 1"
    meet("Rc5", "RkE", at=at)
    after = client.get(f"/offers/{o.id}", params={"by": "Rc2"}, headers=hdr("Rc2")).json()["slots"]
    assert extra["at"] not in [s["at"] for s in after] and all(s["place"] == "Stand 1 · Karumi" for s in after)
    meet("Rc6", "RpH", at=datetime.fromisoformat(after[1]["at"].replace("Z", "+00:00")), place="Stand 1")
    last = client.get(f"/offers/{o.id}", params={"by": "Rc2"}, headers=hdr("Rc2")).json()["slots"]
    assert after[1]["at"] not in [s["at"] for s in last]
    r = claim(o, "Rc2", after[1])
    assert r.status_code == 409 and r.json()["detail"]["code"] == "slot_taken"
    # another company's stand (Stand 2) at the same time does not hold Karumi's slot
    meet("Rc7", "RpH", at=datetime.fromisoformat(last[1]["at"].replace("Z", "+00:00")))
    assert [s["at"] for s in client.get(f"/offers/{o.id}", params={"by": "Rc2"}, headers=hdr("Rc2")).json()["slots"]] \
        == [s["at"] for s in last]


def test_a_cancelled_meeting_frees_its_stand_slot_for_the_offer():
    waiting(("Rc2", 90, True))
    i = freed()
    o, = offers(i.id)
    slot = client.get(f"/offers/{o.id}", params={"by": "Rc2"}, headers=hdr("Rc2")).json()["slots"][1]
    at = datetime.fromisoformat(slot["at"].replace("Z", "+00:00"))
    b = meet("Rc5", "RkE", at=at, status="cancelled")
    assert slot["at"] in [s["at"] for s in client.get(f"/offers/{o.id}", params={"by": "Rc2"}, headers=hdr("Rc2")).json()["slots"]]
    store.intros[b.id] = b.model_copy(update={"meeting": b.meeting.model_copy(update={"status": "confirmed"})})
    assert slot["at"] not in [s["at"] for s in client.get(f"/offers/{o.id}", params={"by": "Rc2"}, headers=hdr("Rc2")).json()["slots"]]


def test_nobody_proposes_on_a_cancelled_meeting_after_a_cancel_either():
    i = meet("Rc1", "RkH", status="proposed", proposed_by="Rc1")
    assert cand_cancel(i.id, "Rc1").status_code == 200
    h = verified_session(code())
    at = grid(40).isoformat()
    assert client.post(f"/intros/{i.id}/meeting", headers=hdr("Rc1"), json={"by": "Rc1", "at": at, "place": "X"}).status_code == 409
    assert rec_post(f"/intros/{i.id}/meeting", h, {"at": at, "place": "X"}).status_code == 409
    assert client.post(f"/intros/{i.id}/meeting/confirm", headers=hdr("Rc1"), json={"by": "Rc1"}).status_code == 409
    assert store.intros[i.id].meeting.status == "cancelled"


def test_candidates_without_an_email_are_skipped():
    person("Rc2", email="")
    waiting(("Rc2", 95, True), ("Rc3", 60, True))
    i = freed()
    assert [o.candidate_id for o in offers(i.id)] == ["Rc3"]


def test_a_candidate_being_erased_is_skipped():
    waiting(("Rc2", 95, True), ("Rc3", 60, True))
    tombstone.mark("Rc2")                                                # the erase has started: the person is still there
    i = freed()
    assert [o.candidate_id for o in offers(i.id)] == ["Rc3"]


def test_only_real_matches_are_on_the_waitlist():
    waiting(("Rc2", 99, False), ("Rc3", 50, True))
    i = freed()
    assert [o.candidate_id for o in offers(i.id)] == ["Rc3"]
    j = meet("Rc4", "RpH")                                               # nobody matched Prosper: no offer at all
    waiting(("Rc5", 99, False), stand="RpH")
    cand_cancel(j.id, "Rc4")
    assert offers(j.id) == []


def test_a_candidate_already_covered_by_the_one_meeting_rule_is_not_offered_the_place():
    waiting(("Rc2", 90, True), ("Rc3", 80, True), ("Rc4", 70, True))
    meet("Rc2", "RkE", status="cancelled")                               # a cancelled meeting with a Karumi stand counts
    store.intros["i-Rc3-RkH-old"] = store.intros["i-Rc2-RkE"].model_copy(update={
        "id": "i-Rc3-RkH-old", "from_id": "Rc3", "a_id": "Rc3", "status": "declined"})   # declined counts too
    i = freed()
    assert [o.candidate_id for o in offers(i.id)] == ["Rc4"]


def test_decline_passes_on_at_once_and_the_decliner_is_not_offered_again():
    waiting(("Rc2", 90, True), ("Rc3", 80, True))
    i = freed()
    first, = offers(i.id)
    assert client.post(f"/offers/{first.id}/decline", json={"by": "Rc2"}, headers=hdr("Rc2")).status_code == 204
    assert store.slot_offers[first.id].status == "declined"
    second = [o for o in offers(i.id) if o.id != first.id]
    assert [o.candidate_id for o in second] == ["Rc3"] and second[0].skipped == ["Rc2"]
    assert client.post(f"/offers/{first.id}/decline", json={"by": "Rc2"}, headers=hdr("Rc2")).status_code == 204
    assert len(offers(i.id)) == 2                                        # declining twice changes nothing


def test_an_offer_expires_after_fifteen_minutes_and_passes_on_via_the_clock():
    waiting(("Rc2", 90, True), ("Rc3", 80, True))
    i = freed()
    first, = offers(i.id)
    meeting_clock.tick(first.expires_at - timedelta(seconds=5))
    assert store.slot_offers[first.id].status == "open"
    meeting_clock.tick(first.expires_at + timedelta(seconds=1))
    assert store.slot_offers[first.id].status == "expired"
    nxt = [o for o in offers(i.id) if o.id != first.id]
    assert [o.candidate_id for o in nxt] == ["Rc3"]
    r = claim(first, "Rc2", {"at": grid(30).isoformat(), "place": spots_for()[0]})
    assert r.status_code == 409 and r.json()["detail"]["code"] == "offer_expired"


def test_offers_are_private_to_the_offered_candidate():
    waiting(("Rc2", 90, True))
    i = freed()
    o, = offers(i.id)
    assert client.get(f"/offers/{o.id}", params={"by": "Rc3"}, headers=hdr("Rc3")).status_code == 404
    assert client.get(f"/offers/{o.id}", params={"by": "Rc2"}, headers=hdr("Rc3")).status_code == 404
    assert client.get(f"/offers/{o.id}", params={"by": "Rc2"}, headers=hdr("Rc2")).status_code == 200


# ---- point 3: the claim, under the intros lock -----------------------------------------------------------------------

def test_claim_of_a_company_without_a_code_is_confirmed_and_announced_once(monkeypatch):
    seen = []
    real = intros._signal_yes
    monkeypatch.setattr(intros, "_signal_yes", lambda by, iid: seen.append((by, iid)) or real(by, iid))
    waiting(("Rc2", 90, True))
    i = freed()
    o, = offers(i.id)
    r = claim(o, "Rc2")
    assert r.status_code == 200 and r.json()["meeting"]["status"] == "confirmed"
    booked = store.intros[next(k for k, x in store.intros.items() if {x.from_id, x.to_id} == {"Rc2", "RkH"})]
    assert seen == [("Rc2", booked.id)] and booked.yes_signalled and booked.status == "accepted"
    assert booked.meeting.proposed_by == "RkH" and store.slot_offers[o.id].status == "claimed"


def test_claim_at_a_company_with_a_code_is_proposed_until_the_team_confirms():
    co = code()
    waiting(("Rc2", 90, True))
    i = freed()
    o, = offers(i.id)
    r = claim(o, "Rc2")
    assert r.status_code == 200 and r.json()["meeting"]["status"] == "proposed"
    booked = next(x for x in store.intros.values() if {x.from_id, x.to_id} == {"Rc2", "RkH"})
    assert not booked.yes_signalled and booked.meeting.proposed_by == "Rc2" and booked.recruiter_email == ""
    h = verified_session(co)
    c = rec_post(f"/intros/{booked.id}/meeting/confirm", h, {"at": booked.meeting.at.isoformat()})
    assert c.status_code == 200 and c.json()["meeting"]["status"] == "confirmed"
    done = store.intros[booked.id]
    assert done.yes_signalled and done.recruiter_email == REC_EMAIL      # the team's own verified email, copied now


def test_claim_of_a_company_with_a_code_respects_its_cap(monkeypatch):
    code()
    waiting(("Rc2", 90, True))
    i = freed()
    o, = offers(i.id)
    monkeypatch.setattr(intros, "MAX_PENDING_STAND", 0)
    r = claim(o, "Rc2")
    assert r.status_code == 409 and r.json()["detail"]["code"] == "cap_reached"


def test_two_claims_on_one_slot_one_wins():
    a, b = open_offer("Rc2"), open_offer("Rc3")
    match("Rc2", "RkH"), match("Rc3", "RkH")
    slot = client.get(f"/offers/{a.id}", params={"by": "Rc2"}, headers=hdr("Rc2")).json()["slots"][1]
    first = claim(a, "Rc2", slot)
    second = claim(b, "Rc3", slot)
    assert first.status_code == 200
    assert second.status_code == 409 and second.json()["detail"]["code"] == "slot_taken"
    assert store.slot_offers[b.id].status == "open"


def test_a_slot_overlapping_off_the_grid_is_taken_too():
    a = open_offer("Rc2")
    match("Rc2", "RkH")
    slot = client.get(f"/offers/{a.id}", params={"by": "Rc2"}, headers=hdr("Rc2")).json()["slots"][1]
    at = datetime.fromisoformat(slot["at"].replace("Z", "+00:00"))
    blocker = meet("Rc5", "RpH", at=at + timedelta(minutes=1), place=slot["place"])   # a minute later, same place
    r = claim(a, "Rc2", slot)
    assert r.status_code == 409 and r.json()["detail"]["code"] == "slot_taken"
    store.intros.pop(blocker.id)                                         # control: free again, the same claim works
    assert claim(a, "Rc2", slot).status_code == 200


def test_the_threads_race_exactly_one_claim_wins():
    offs = [open_offer("Rc2"), open_offer("Rc3")]
    match("Rc2", "RkH"), match("Rc3", "RkH")
    slot = client.get(f"/offers/{offs[0].id}", params={"by": "Rc2"}, headers=hdr("Rc2")).json()["slots"][1]
    codes, gate = [], threading.Barrier(2)

    def go(o, who):
        gate.wait()
        codes.append(claim(o, who, slot).status_code)

    ts = [threading.Thread(target=go, args=(o, w)) for o, w in zip(offs, ("Rc2", "Rc3"))]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert sorted(codes) == [200, 409]


def test_claim_after_an_erase_is_refused_for_either_side():
    a, b = open_offer("Rc2"), open_offer("Rc3", stand="RkH")
    match("Rc2", "RkH"), match("Rc3", "RkH")
    slot = {"at": a.at.isoformat(), "place": a.place}
    tombstone.mark("Rc2")                                                # erased between the offer and the claim
    assert claim(a, "Rc2", slot).status_code == 404
    tombstone.mark("RkH")                                                # the stand is gone
    assert claim(b, "Rc3", slot).status_code == 404
    assert [x for x in store.intros.values() if {x.from_id, x.to_id} & {"Rc2", "Rc3"}] == []


def test_erase_profile_drops_their_offers_and_leaves_the_chain_of_others():
    waiting(("Rc2", 90, True), ("Rc3", 80, True))
    i = freed()
    first, = offers(i.id)
    client.post(f"/offers/{first.id}/decline", json={"by": "Rc2"}, headers=hdr("Rc2"))
    erase.erase_profile("Rc2")
    assert [o.candidate_id for o in offers(i.id)] == ["Rc3"] and offers(i.id)[0].skipped == []


def test_claim_of_a_non_match_is_refused():
    o = open_offer("Rc2")
    match("Rc2", "RkH", is_match=False)
    slot = {"at": o.at.isoformat(), "place": o.place}
    assert claim(o, "Rc2", slot).status_code == 404


def test_claim_when_the_one_meeting_rule_already_covers_the_person():
    o = open_offer("Rc2")
    meet("Rc2", "RkE", status="cancelled")                               # another Karumi stand, cancelled: still counts
    match("Rc2", "RkH")
    r = claim(o, "Rc2", {"at": o.at.isoformat(), "place": o.place})
    assert r.status_code == 409 and r.json()["detail"]["code"] == "not_available"
    assert len([x for x in store.intros.values() if "Rc2" in (x.from_id, x.to_id)]) == 1


def test_claim_when_the_candidate_has_a_clash_within_thirty_minutes():
    o = open_offer("Rc2")
    match("Rc2", "RkH")
    clash = meet("Rc2", "RpH", at=o.at + timedelta(minutes=10))          # a Prosper meeting 10 minutes from the slot
    r = claim(o, "Rc2", {"at": o.at.isoformat(), "place": o.place})
    assert r.status_code == 409 and r.json()["detail"]["code"] == "slot_taken"
    store.intros[clash.id] = clash.model_copy(update={"to_id": "Rc9"})   # control: not a meeting of Rc2 any more
    store.intros.pop(clash.id)
    assert claim(o, "Rc2", {"at": o.at.isoformat(), "place": o.place}).status_code == 200


def test_waitlist_expiry_only_looks_at_open_offers():
    o = open_offer("Rc2")
    store.slot_offers[o.id] = o.model_copy(update={"status": "claimed", "expires_at": now() - timedelta(hours=1)})
    assert waitlist.expire_due(now()) == 0 and store.slot_offers[o.id].status == "claimed"


def test_the_company_name_is_the_organisers_not_the_stand_name():
    waiting(("Rc2", 90, True))
    i = freed(stand="RkE")                                               # the Engineering team stand of Karumi
    o, = offers(i.id)
    assert o.company == "Karumi" and o.stand_id == "RkE" and SLUG == o.slug and TOKENS and MAILS
