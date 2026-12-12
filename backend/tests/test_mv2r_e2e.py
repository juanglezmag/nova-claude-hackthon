"""Meetings v2 round 2, end to end with the REAL meeting emails (Part 1) against the real platform. Only Resend is
faked: meeting_emails.deliver is replaced by a capture, so nothing leaves the machine. Own person ids (Rc*): another test
file erases C2 and keeps its tombstone. Skipped until app.people.meeting_emails exists."""
import re
from datetime import timedelta

import pytest
from test_mv2r_support import (REC_EMAIL, cand_cancel, claim, client, code, fair, hdr, login, match, meet, offers,  # noqa: F401
                               rec_post, waiting)

from app import people
from app.platform import intros, meeting_clock
from app.platform.store import store

meeting_emails = pytest.importorskip("app.people.meeting_emails")
pytestmark = pytest.mark.usefixtures("fair")
SENT: list[dict] = []


@pytest.fixture(autouse=True)
def real_emails(fair, monkeypatch):  # noqa: F811
    for name in ("send_reminder", "send_cancelled", "send_spot_offer", "send_contacts", "send_login_code"):
        monkeypatch.setattr(people, name, getattr(meeting_emails, name), raising=False)

    def capture(kind, p, render_fn):
        subject, html, text = render_fn()
        SENT.append({"kind": kind, "to": p.email, "subject": subject, "text": text, "html": html})
        return f"id-{len(SENT)}"

    monkeypatch.setattr(meeting_emails, "deliver", capture)
    SENT.clear()


def to(addr: str, kind: str | None = None) -> list[dict]:
    return [m for m in SENT if m["to"] == addr and (kind is None or m["kind"] == kind)]


def test_full_flow_login_code_cancel_offer_claim_confirm_reminders_contacts():
    # 1. the recruiter signs in with a work email: the real login-code email carries the code
    co = code()
    r = login(co, email=REC_EMAIL)
    assert r.json()["email_status"] == "pending"
    mail, = to(REC_EMAIL, "login code")
    digits = re.search(r"\b(\d{6})\b", mail["text"]).group(1)
    h = {"X-Recruiter-Token": r.json()["token"]}
    assert client.post("/recruiter/email/verify", json={"code": digits}, headers=h).json() == {"email_status": "verified"}

    # 2. a candidate asks, the team accepts and proposes a time, the candidate confirms
    cid = match("Rc1", "RkH")
    iid = intros.request(cid, "Rc1").id
    assert rec_post(f"/intros/{iid}/accept", h).status_code == 200
    at = (store.intros[iid].created_at + timedelta(hours=30)).replace(minute=0, second=0, microsecond=0)
    assert rec_post(f"/intros/{iid}/meeting", h, {"at": at.isoformat(), "place": "Mesa 3, junto al escenario"}).status_code == 200
    assert client.post(f"/intros/{iid}/meeting/confirm", json={"by": "Rc1", "at": at.isoformat()}, headers=hdr("Rc1")).status_code == 200
    assert store.intros[iid].meeting.status == "confirmed" and store.intros[iid].recruiter_email == REC_EMAIL
    waiting(("Rc2", 90, True), ("Rc3", 60, True))

    # 3. the candidate cancels: the recruiter is told, the best match gets the freed place with a link and no token
    SENT.clear()
    assert cand_cancel(iid, "Rc1").status_code == 200
    assert len(to(REC_EMAIL, "cancelled")) == 1
    offer, = offers(iid)
    assert offer.candidate_id == "Rc2"
    spot, = to("rc2@mail.example", "spot offer")
    assert f"/spot/{offer.id}" in spot["html"] and "Karumi" in spot["text"]
    assert hdr("Rc2")["X-Edit-Token"] not in spot["html"]

    # 4. Rc2 claims: the company has a live code, so it is proposed and the team confirms it
    r = claim(offer, "Rc2")
    assert r.status_code == 200 and r.json()["meeting"]["status"] == "proposed"
    booked = next(x for x in store.intros.values() if {x.from_id, x.to_id} == {"Rc2", "RkH"})
    assert rec_post(f"/intros/{booked.id}/meeting/confirm", h, {"at": booked.meeting.at.isoformat()}).status_code == 200
    booked = store.intros[booked.id]
    assert booked.meeting.status == "confirmed" and booked.recruiter_email == REC_EMAIL

    # 5. the clock: both reminders to both sides, then the contacts, each once
    t = booked.meeting.at
    store.intros[booked.id] = booked.model_copy(update={"meeting": booked.meeting.model_copy(
        update={"updated_at": t - timedelta(days=3)})})
    SENT.clear()
    for when in (t - timedelta(hours=23), t - timedelta(hours=23), t - timedelta(minutes=50), t - timedelta(minutes=40),
                 t + timedelta(minutes=20), t + timedelta(minutes=30)):
        meeting_clock.tick(when)
    assert len([m for m in SENT if m["kind"] == "reminder"]) == 4 and len([m for m in SENT if m["kind"] == "contacts"]) == 2
    cand_c = to("rc2@mail.example", "contacts")[0]
    rec_c = to(REC_EMAIL, "contacts")[0]
    assert REC_EMAIL in cand_c["text"] and "Karumi" in cand_c["text"] and "rc2@mail.example" in rec_c["text"]
    assert "rc2@mail.example" not in cand_c["text"]

    # 6. nothing more, for a cancelled meeting either
    SENT.clear()
    meeting_clock.tick(t + timedelta(hours=2))
    assert SENT == []
    assert cand_cancel(booked.id, "Rc2").status_code == 200
    SENT.clear()
    meeting_clock.tick(t + timedelta(minutes=45))
    assert [m for m in SENT if m["kind"] in ("reminder", "contacts")] == []


def test_without_a_verified_email_the_candidate_gets_no_company_contact():
    h = {"X-Recruiter-Token": login(code()).json()["token"]}              # the old front: no email
    iid = intros.request(match("Rc1", "RkH"), "Rc1").id
    rec_post(f"/intros/{iid}/accept", h)
    at = (store.intros[iid].created_at + timedelta(hours=30)).replace(minute=0, second=0, microsecond=0)
    rec_post(f"/intros/{iid}/meeting", h, {"at": at.isoformat(), "place": "Mesa 3, junto al escenario"})
    client.post(f"/intros/{iid}/meeting/confirm", json={"by": "Rc1", "at": at.isoformat()}, headers=hdr("Rc1"))
    SENT.clear()
    meeting_clock.tick(at + timedelta(minutes=20))
    assert all(REC_EMAIL not in m["text"] for m in to("rc1@mail.example", "contacts"))
    assert to(REC_EMAIL) == []


def test_claimed_intro_without_a_live_code_keeps_no_old_recruiter_email():
    i = meet("Rc1", "RkH")                                              # confirmed, handled earlier by a recruiter
    store.intros[i.id] = i.model_copy(update={"answered_by": "Rita", "recruiter_email": REC_EMAIL})
    waiting(("Rc2", 90, True))
    assert cand_cancel(i.id, "Rc1").status_code == 200                  # the company has no live code now
    offer, = offers(i.id)
    r = claim(offer, "Rc2")
    assert r.status_code == 200 and r.json()["meeting"]["status"] == "confirmed"
    booked = next(x for x in store.intros.values() if {x.from_id, x.to_id} == {"Rc2", "RkH"})
    assert booked.recruiter_email == "" and booked.answered_by == ""
    SENT.clear()
    meeting_clock.tick(booked.meeting.at + timedelta(minutes=20))
    assert all(REC_EMAIL not in m["text"] and REC_EMAIL not in m["html"] for m in SENT)
    assert to(REC_EMAIL) == []
