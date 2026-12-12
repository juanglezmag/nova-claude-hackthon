"""Meetings v2 end to end, with the REAL meeting emails (stream B) against the real platform (stream A).
Only Resend is faked: deliver() is replaced by a capture, so nothing leaves the machine."""
from datetime import timedelta

import pytest

from app import people
from app.platform import meeting_clock, waitlist
from app.platform.store import store
from tests.test_meetings_v2_cancel import (CAND_EMAIL, REC_EMAIL, TOKENS, cand_cancel, client, code, fair,  # noqa: F401
                                           meet, offers, person, sign_in, waiting)

meeting_emails = pytest.importorskip("app.people.meeting_emails")    # stream B (mv2-emails); skipped until it lands
MAILS: list[dict] = []


@pytest.fixture(autouse=True)
def real_emails(fair, monkeypatch):  # noqa: F811
    for name in ("send_reminder", "send_cancelled", "send_spot_offer", "send_contacts"):
        monkeypatch.setattr(people, name, getattr(meeting_emails, name))

    def capture(kind, p, render_fn):
        subject, html, text = render_fn()
        MAILS.append({"kind": kind, "to": p.email, "subject": subject, "text": text, "html": html})
        return f"id-{len(MAILS)}"

    monkeypatch.setattr(meeting_emails, "deliver", capture)
    MAILS.clear()
    person("E2", "Iris Lago", email="iris.lago@mail.example")   # own ids: other tests erase C2 and keep its tombstone
    person("E3", "Juno Paz", email="juno.paz@mail.example")
    yield


def to(addr: str) -> list[dict]:
    return [m for m in MAILS if m["to"] == addr]


def test_full_flow_cancel_offer_claim_reminders_contacts():
    sign_in(code())                                                 # recruiter signs in with a work email
    i = meet("C1", "Mh", hours=30)                                  # confirmed, 30 h ahead, handled by REC_EMAIL
    waiting(("E2", 90, True), ("E3", 60, True))                      # E2 is first on Karumi's waitlist

    # 1. the job seeker cancels: the recruiter is told, E2 gets the freed spot
    assert cand_cancel(i.id, "C1").status_code == 200
    assert [m["kind"] for m in to(REC_EMAIL)] == ["cancelled"]
    offer = offers()[-1]
    assert offer.candidate_id == "E2" and offer.status == "open"
    spot = to("iris.lago@mail.example")
    assert len(spot) == 1 and f"/spot/{offer.id}" in spot[0]["html"]
    assert TOKENS["E2"] not in spot[0]["html"]                       # no token in the link

    # 2. E2 opens the link and books the freed time
    view = client.get(f"/offers/{offer.id}", params={"by": "E2"}, headers={"X-Edit-Token": TOKENS["E2"]}).json()
    first = view["slots"][0]
    r = client.post(f"/offers/{offer.id}/claim", json={"by": "E2", "at": first["at"], "place": first["place"]},
                    headers={"X-Edit-Token": TOKENS["E2"]})
    assert r.status_code == 200, r.text
    booked = next(x for x in store.intros.values() if {x.a_id, x.b_id} == {"E2", "Mh"})
    assert booked.meeting.status == "confirmed" and booked.recruiter_email == REC_EMAIL

    # 3. the clock: reminders at 24 h and 1 h, then the contacts, each once
    at = booked.meeting.at
    store.intros[booked.id] = booked.model_copy(update={"meeting": booked.meeting.model_copy(
        update={"updated_at": at - timedelta(hours=30)})})          # confirmed well before both windows
    MAILS.clear()
    for t in (at - timedelta(hours=23), at - timedelta(hours=23), at - timedelta(minutes=50), at - timedelta(minutes=40),
              at + timedelta(minutes=20), at + timedelta(minutes=30)):
        meeting_clock.tick(t)
    kinds = sorted(m["kind"] for m in MAILS)
    assert kinds.count("contacts") == 2, kinds
    assert len([m for m in MAILS if "reminder" in m["kind"]]) == 4, kinds     # 2 kinds x 2 sides
    cand_contacts = next(m for m in to("iris.lago@mail.example") if m["kind"] == "contacts")
    rec_contacts = next(m for m in to(REC_EMAIL) if m["kind"] == "contacts")
    assert REC_EMAIL in cand_contacts["text"] and "Karumi" in cand_contacts["text"]
    assert "iris.lago@mail.example" in rec_contacts["text"]
    assert "iris.lago@mail.example" not in cand_contacts["text"]               # never your own address back

    # 4. a cancelled meeting gets nothing more
    MAILS.clear()
    meeting_clock.tick(at + timedelta(hours=2))
    assert MAILS == []


def test_offer_expires_after_15_minutes_and_passes_on():
    i = meet("C1", "Mh", hours=3)
    waiting(("E2", 90, True), ("E3", 60, True))
    cand_cancel(i.id, "C1")
    first = offers()[-1]
    assert first.expires_at - first.created_at == timedelta(minutes=15)
    meeting_clock.tick(first.expires_at + timedelta(seconds=1))
    assert store.slot_offers[first.id].status == "expired"
    nxt = offers()[-1]
    assert nxt.candidate_id == "E3" and "E2" in nxt.skipped
    assert waitlist is not None
