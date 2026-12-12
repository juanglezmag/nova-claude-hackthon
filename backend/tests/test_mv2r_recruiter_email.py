"""Meetings v2 round 2, Emilio's points 1 and 2: built on the current base, keyword calls, and a recruiter email that is
optional at login, verified by a mailed code, and only then copied to an intro."""
import json
from datetime import timedelta

from test_mv2r_support import (LOGIN_CODES, MAILS, REC_EMAIL, TOKENS, cand_cancel, client, code, fair, grid, hdr,  # noqa: F401
                               login, match, meet, pending_session, rec_post, verified_session)

import pytest

from app.contracts import now
from app.platform import company_route, intros, recruiters
from app.platform.store import store


pytestmark = pytest.mark.usefixtures("fair")


def requested(cand="Rc1", stand="RkH") -> str:
    return intros.request(match(cand, stand), cand).id


# ---- point 1: the current base, keyword arguments, the address never in answered_by -----------------------------------

def test_built_on_the_current_base():
    assert callable(intros._signal_yes) and callable(intros._notify_match) and callable(company_route.company_of)
    assert not hasattr(recruiters, "company_of")         # the old #308 helper this branch must not bring back
    assert callable(intros.cancel_meeting)                # extended, not re-added: one cancel


def test_recruiter_calls_pass_name_and_email_as_keywords(monkeypatch):
    seen = []
    for fn in ("accept", "decline", "propose_meeting", "confirm_meeting", "cancel_meeting"):
        real = getattr(intros, fn)
        monkeypatch.setattr(intros, fn, lambda *a, _r=real, _n=fn, **k: seen.append((_n, a, k)) or _r(*a, **k))
    h = verified_session(code())
    i1, i2 = requested("Rc1"), requested("Rc2")
    assert rec_post(f"/intros/{i1}/accept", h).status_code == 200
    at = grid(30).isoformat()
    assert rec_post(f"/intros/{i1}/meeting", h, {"at": at, "place": "Mesa 3"}).status_code == 200
    assert rec_post(f"/intros/{i1}/meeting/cancel", h).status_code == 200
    assert rec_post(f"/intros/{i2}/decline", h).status_code == 200
    j = meet("Rc3", "RkH", status="proposed", proposed_by="Rc3")
    assert rec_post(f"/intros/{j.id}/meeting/confirm", h, {"at": j.meeting.at.isoformat()}).status_code == 200
    calls = {n: (a, k) for n, a, k in seen}
    for n in ("accept", "propose_meeting", "confirm_meeting"):
        assert calls[n][1] == {"name": "Rita Vega", "email": REC_EMAIL}, (n, calls[n])
    assert calls["cancel_meeting"][1] == {"email": REC_EMAIL}
    assert calls["decline"][1] == {"name": "Rita Vega"}                    # a decline keeps no contact
    assert all(REC_EMAIL not in a for a, _ in calls.values())              # never positional: it would land in `name`
    assert calls["accept"][0] == (i1, "RkH") and calls["propose_meeting"][0][:2] == (i1, "RkH")


def test_the_address_never_lands_in_answered_by_or_any_row():
    h = verified_session(code())
    iid = requested("Rc1")
    assert rec_post(f"/intros/{iid}/accept", h).json()["answered_by"] == "Rita Vega"
    assert rec_post(f"/intros/{iid}/meeting", h, {"at": grid(30).isoformat(), "place": "Mesa 3"}).status_code == 200
    assert store.intros[iid].answered_by == "Rita Vega"
    assert store.intros[iid].recruiter_email == REC_EMAIL
    rows = [client.get("/recruiter/inbox", headers=h).text,
            client.get("/profiles/Rc1/intros", headers=hdr("Rc1")).text,
            client.get("/recruiter/inbox", headers=h).text]
    for text in rows:
        assert REC_EMAIL not in text and "rita.vega" not in text
    assert "cancelled_by_you" in rows[0] and "email_status" in rows[0]
    j = json.loads(client.post("/recruiter/email/verify", json={"code": "0"}, headers=h).text)
    assert REC_EMAIL not in json.dumps(j)


# ---- point 2: login with and without an email ------------------------------------------------------------------------

def test_login_without_email_works_and_sends_no_contact():
    co = code()
    r = login(co)                                              # the old front: {code, name}
    assert r.status_code == 200 and r.json()["email_status"] == "none" and LOGIN_CODES == []
    h = {"X-Recruiter-Token": r.json()["token"]}
    assert client.get("/recruiter/inbox", headers=h).json()["email_status"] == "none"
    iid = requested("Rc1")
    assert rec_post(f"/intros/{iid}/accept", h).status_code == 200
    assert store.intros[iid].recruiter_email == ""             # no email: no company contact is ever sent
    assert client.post("/recruiter/email/resend", headers=h).status_code == 422


def test_login_with_email_mails_a_hashed_code_and_reports_pending():
    r = login(code(), email="  Rita.Vega@Karumi.example ")
    assert r.status_code == 200 and r.json()["email_status"] == "pending" and REC_EMAIL not in r.text
    (to, six, company), = LOGIN_CODES
    assert to == REC_EMAIL and company == "Karumi" and len(six) == 6 and six.isdigit()
    s = next(iter(x for x in store.recruiter_sessions.values() if x.email == REC_EMAIL))
    assert s.email_code_hash and six not in s.email_code_hash and not s.email_verified
    assert timedelta(minutes=9, seconds=50) < s.email_code_expires - now() <= timedelta(minutes=10)
    h = {"X-Recruiter-Token": r.json()["token"]}
    assert client.get("/recruiter/inbox", headers=h).json()["email_status"] == "pending"


def test_a_bad_email_is_refused_and_no_code_goes_out():
    for bad in ("not-an-email", "a b@c.example", "x@y", "a@b.example\nBcc: z@z.example"):
        assert login(code(), email=bad).status_code == 422
    assert LOGIN_CODES == []


def test_verify_wrong_code_five_tries_then_locked_even_for_the_right_one():
    h = pending_session(code())
    right = LOGIN_CODES[-1][1]
    wrong = "000000" if right != "000000" else "111111"
    for _ in range(5):
        r = client.post("/recruiter/email/verify", json={"code": wrong}, headers=h)
        assert r.status_code == 422 and r.json()["detail"]["code"] == "bad_code"
    r = client.post("/recruiter/email/verify", json={"code": right}, headers=h)
    assert r.status_code == 429 and r.json()["detail"]["code"] == "too_many_tries"
    assert client.get("/recruiter/inbox", headers=h).json()["email_status"] == "pending"


def test_verify_expired_code_is_410_and_the_right_code_verifies():
    h = pending_session(code())
    sid = next(k for k, s in store.recruiter_sessions.items() if s.email)
    s = store.recruiter_sessions[sid]
    store.recruiter_sessions[sid] = s.model_copy(update={"email_code_expires": now() - timedelta(seconds=1)})
    r = client.post("/recruiter/email/verify", json={"code": LOGIN_CODES[-1][1]}, headers=h)
    assert r.status_code == 410 and r.json()["detail"]["code"] == "code_expired"
    store.recruiter_sessions[sid] = s                                          # not expired
    ok = client.post("/recruiter/email/verify", json={"code": LOGIN_CODES[-1][1]}, headers=h)
    assert ok.status_code == 200 and ok.json() == {"email_status": "verified"}
    assert store.recruiter_sessions[sid].email_code_hash == ""
    assert client.get("/recruiter/inbox", headers=h).json()["email_status"] == "verified"


def test_resend_at_most_once_a_minute_and_the_old_code_stops_working():
    h = pending_session(code())
    old = LOGIN_CODES[-1][1]
    assert client.post("/recruiter/email/resend", headers=h).status_code == 429       # just sent at login
    sid = next(k for k, s in store.recruiter_sessions.items() if s.email)
    s = store.recruiter_sessions[sid]
    store.recruiter_sessions[sid] = s.model_copy(update={"email_code_expires": now() + timedelta(minutes=8)})   # 2 min ago
    assert client.post("/recruiter/email/resend", headers=h).status_code == 204
    assert len(LOGIN_CODES) == 2 and LOGIN_CODES[1][0] == REC_EMAIL
    assert client.post("/recruiter/email/resend", headers=h).status_code == 429       # and not again at once
    new = LOGIN_CODES[1][1]
    if new != old:
        assert client.post("/recruiter/email/verify", json={"code": old}, headers=h).status_code == 422
    assert client.post("/recruiter/email/verify", json={"code": new}, headers=h).status_code == 200


def test_an_unverified_email_is_never_copied_to_an_intro():
    h = pending_session(code())
    i1 = requested("Rc1")
    assert rec_post(f"/intros/{i1}/accept", h).status_code == 200
    assert rec_post(f"/intros/{i1}/meeting", h, {"at": grid(30).isoformat(), "place": "Mesa 3"}).status_code == 200
    assert rec_post(f"/intros/{i1}/meeting/cancel", h).status_code == 200
    j = meet("Rc3", "RkH", status="proposed", proposed_by="Rc3")
    assert rec_post(f"/intros/{j.id}/meeting/confirm", h, {"at": j.meeting.at.isoformat()}).status_code == 200
    assert {i.recruiter_email for i in store.intros.values()} == {""}
    i2 = requested("Rc2")
    assert rec_post(f"/intros/{i2}/accept", h).status_code == 200
    client.post("/recruiter/email/verify", json={"code": LOGIN_CODES[-1][1]}, headers=h)   # verified now: it counts
    assert rec_post(f"/intros/{i1}/meeting", h, {"at": grid(31).isoformat(), "place": "Mesa 3"}).status_code == 409
    assert rec_post(f"/intros/{i2}/meeting", h, {"at": grid(31).isoformat(), "place": "Mesa 3"}).status_code == 200
    assert store.intros[i2].recruiter_email == REC_EMAIL and store.intros[i1].recruiter_email == ""


def test_a_verified_email_is_copied_on_accept_propose_confirm_and_cancel():
    h = verified_session(code())
    a = requested("Rc1")
    rec_post(f"/intros/{a}/accept", h)
    assert store.intros[a].recruiter_email == REC_EMAIL                        # accept
    p = intros.accept(requested("Rc2"), "RkH", name="Rita Vega").id            # accepted without an email
    assert store.intros[p].recruiter_email == ""
    rec_post(f"/intros/{p}/meeting", h, {"at": grid(30).isoformat(), "place": "Mesa 3"})
    assert store.intros[p].recruiter_email == REC_EMAIL                        # propose
    c = meet("Rc3", "RkH", status="proposed", proposed_by="Rc3")
    rec_post(f"/intros/{c.id}/meeting/confirm", h, {"at": c.meeting.at.isoformat()})
    assert store.intros[c.id].recruiter_email == REC_EMAIL                     # confirm
    k = meet("Rc4", "RkH", status="confirmed")
    rec_post(f"/intros/{k.id}/meeting/cancel", h)
    assert store.intros[k.id].recruiter_email == REC_EMAIL                     # cancel
    assert store.intros[k.id].meeting.cancelled_by == "RkH"


def test_a_candidate_cancelling_does_not_touch_the_recruiter_email():
    k = meet("Rc4", "RkH", status="confirmed")
    store.intros[k.id] = k.model_copy(update={"recruiter_email": REC_EMAIL})
    assert cand_cancel(k.id, "Rc4").status_code == 200
    assert store.intros[k.id].recruiter_email == REC_EMAIL
    row = client.get("/profiles/Rc4/intros", headers=hdr("Rc4")).json()[0]
    assert row["meeting"]["status"] == "cancelled" and row["meeting"]["cancelled_by_you"] is True
    assert MAILS[0][0] == "send_cancelled" and MAILS[0][2] == "Rc4"
    assert TOKENS
