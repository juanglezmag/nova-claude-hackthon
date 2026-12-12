"""Part 1. Meetings v2 emails. No network: httpx.post is always replaced; intros are plain objects."""
from types import SimpleNamespace as NS

import httpx
import pytest

from app.contracts import Person
from app.people import brief_email, meeting_emails
from app.platform.store import store

CAND_ADDR, REC_ADDR = "lucia.secreta@example.org", "marta.ficticia@example.org"


@pytest.fixture(autouse=True)
def fresh_store(monkeypatch):
    monkeypatch.setattr(store, "people", {})
    monkeypatch.setenv("FRONT_URL", "https://app.example.org")


@pytest.fixture
def net(monkeypatch):
    monkeypatch.setenv("RESEND_API_KEY", "re_test")
    monkeypatch.setattr(brief_email, "_mocked", lambda: False)
    calls = []

    def post(url, **kw):
        calls.append(kw)
        return httpx.Response(200, json={"id": f"re_{len(calls)}"})
    monkeypatch.setattr(httpx, "post", post)
    return calls


def world(cand_email=CAND_ADDR, rec_email=REC_ADDR, status="confirmed", question="¿Qué buscas?"):
    cand = Person(id="L1", source="live", display_name="Lucía Prueba", email=cand_email)
    stand = Person(id="S1", source="simulated", display_name="Acme Inventada · Hiring")
    store.people.update({"L1": cand, "S1": stand})
    meeting = NS(at="2026-12-12T18:30:00+01:00", place="Mesa 2, zona central", status=status)
    return NS(id="i1", from_id="L1", to_id="S1", a_id="L1", b_id="S1", status="accepted", first_question=question,
              meeting=meeting, recruiter_email=rec_email)


def to_of(calls):
    return sorted(c["json"]["to"][0] for c in calls)


def body(call):
    return call["json"]["html"] + call["json"]["text"] + call["json"]["subject"]


def test_reminder_goes_to_both_sides(net):
    sent = meeting_emails.send_reminder(world(), "24h")
    assert set(sent) == {"L1", "recruiter"}
    assert to_of(net) == [CAND_ADDR, REC_ADDR]
    cand_mail = next(c for c in net if c["json"]["to"] == [CAND_ADDR])
    assert "mañana" in body(cand_mail) and "Mesa 2" in body(cand_mail) and "¿Qué buscas?" in body(cand_mail)
    assert "https://app.example.org/meetings/L1" in body(cand_mail)
    rec_mail = next(c for c in net if c["json"]["to"] == [REC_ADDR])
    assert "Lucía" in body(rec_mail) and "¿Qué buscas?" not in body(rec_mail)    # the question is a_id's


def test_reminder_1h_wording_and_bad_kind(net):
    meeting_emails.send_reminder(world(), "1h")
    assert all("en una hora" in body(c) for c in net)
    net.clear()
    assert meeting_emails.send_reminder(world(), "2h") == {}
    assert net == []


def test_reminder_needs_a_confirmed_meeting(net):
    assert meeting_emails.send_reminder(world(status="proposed"), "1h") == {}
    assert meeting_emails.send_reminder(NS(id="x", from_id="L1", to_id="S1", meeting=None), "1h") == {}
    assert net == []


def test_cancelled_goes_only_to_the_other_side(net):
    intro = world()
    assert set(meeting_emails.send_cancelled(intro, "L1")) == {"recruiter"}
    assert to_of(net) == [REC_ADDR]
    net.clear()
    assert set(meeting_emails.send_cancelled(intro, "S1")) == {"L1"}
    assert to_of(net) == [CAND_ADDR]
    net.clear()
    assert set(meeting_emails.send_cancelled(intro, "recruiter")) == {"L1"}
    assert meeting_emails.send_cancelled(intro, "stranger") == {}
    assert len(net) == 1


def test_spot_offer_to_the_candidate_without_token(net):
    store.people["L1"] = Person(id="L1", source="live", display_name="Lucía Prueba", email=CAND_ADDR)
    offer = NS(id="abc123", candidate_id="L1", company="Acme Inventada", at="2026-12-12T18:30:00+01:00",
               place="Mesa 2, zona central")
    assert set(meeting_emails.send_spot_offer(offer)) == {"L1"}
    mail = net[0]
    assert mail["json"]["to"] == [CAND_ADDR]
    assert mail["json"]["subject"] == "Se ha liberado un hueco con Acme Inventada"
    assert "15 minutos" in body(mail) and "Mesa 2" in body(mail)
    assert "https://app.example.org/spot/abc123" in body(mail)
    assert "token" not in body(mail).lower()


def test_contacts_each_side_gets_the_other_never_its_own(net):
    sent = meeting_emails.send_contacts(world())
    assert set(sent) == {"L1", "recruiter"}
    cand_mail = next(c for c in net if c["json"]["to"] == [CAND_ADDR])
    rec_mail = next(c for c in net if c["json"]["to"] == [REC_ADDR])
    assert REC_ADDR in body(cand_mail) and CAND_ADDR not in body(cand_mail)
    assert "Acme Inventada" in body(cand_mail) and "Gracias por quedar" in body(cand_mail)
    assert CAND_ADDR in body(rec_mail) and REC_ADDR not in body(rec_mail)
    assert "token" not in (body(cand_mail) + body(rec_mail)).lower()


def test_contacts_one_side_without_address(net):
    sent = meeting_emails.send_contacts(world(rec_email=""))
    assert set(sent) == {"L1"}
    assert "no está disponible" in body(net[0]) and REC_ADDR not in body(net[0])
    net.clear()
    sent = meeting_emails.send_contacts(world(cand_email=""))
    assert set(sent) == {"recruiter"}
    assert "no está disponible" in body(net[0])


def test_invalid_recruiter_address_is_no_address(net):
    assert set(meeting_emails.send_contacts(world(rec_email="not an address"))) == {"L1"}


def test_nothing_sent_with_mocks_on_or_no_key(monkeypatch, net):
    monkeypatch.setattr(brief_email, "_mocked", lambda: True)
    intro = world()
    assert meeting_emails.send_reminder(intro, "24h") == {}
    assert meeting_emails.send_cancelled(intro, "L1") == {}
    assert meeting_emails.send_contacts(intro) == {}
    assert net == []
    monkeypatch.setattr(brief_email, "_mocked", lambda: False)
    monkeypatch.delenv("RESEND_API_KEY")
    assert meeting_emails.send_contacts(intro) == {}
    assert meeting_emails.send_spot_offer(NS(id="o", candidate_id="L1", company="A")) == {}
    assert net == []


def test_never_raises_on_missing_people_or_fields(net):
    assert meeting_emails.send_reminder(NS(), "24h") == {}
    assert meeting_emails.send_cancelled(NS(), "x") == {}
    assert meeting_emails.send_contacts(NS()) == {}
    assert meeting_emails.send_contacts({"from_id": "nobody", "to_id": "nobody2"}) == {}
    assert meeting_emails.send_spot_offer(NS(id="o", candidate_id="ghost")) == {}
    assert meeting_emails.send_spot_offer(None) == {}
    assert meeting_emails.send_reminder(None, "1h") == {}
    assert net == []


def test_resend_failure_is_swallowed(monkeypatch, net):
    def boom(url, **kw):
        raise httpx.ConnectError("secret " + CAND_ADDR)
    monkeypatch.setattr(httpx, "post", boom)
    assert meeting_emails.send_contacts(world()) == {}


def test_skips_log_no_address(monkeypatch, caplog, net):
    meeting_emails.send_contacts(world(rec_email=""))
    assert CAND_ADDR not in caplog.text and REC_ADDR not in caplog.text


def test_people_reexports():
    from app import people
    for name in ("send_reminder", "send_cancelled", "send_spot_offer", "send_contacts", "send_login_code"):
        assert callable(getattr(people, name))
    assert people.send_contacts(NS()) == {}


def test_preview_cli(tmp_path):
    assert meeting_emails.main(["--preview", str(tmp_path)]) == 0
    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "cancelled.html", "contacts.html", "login-code.html", "reminder-24h.html", "spot-offer.html"]


def test_login_code_body_has_code_and_address_only_in_to(net, caplog):
    rid = meeting_emails.send_login_code(" " + REC_ADDR + " ", "123456", "Acme Inventada")
    assert rid == "re_1" and len(net) == 1
    j = net[0]["json"]
    assert j["to"] == [REC_ADDR]
    assert "Tu código para Acme Inventada: 123456" in j["text"]
    assert "Caduca en 10 minutos" in j["text"] and "ignora este correo" in j["text"]
    assert "123456" in j["html"] and "123456" in j["subject"]
    assert REC_ADDR not in j["html"] + j["text"] + j["subject"]
    assert REC_ADDR not in caplog.text and "123456" not in caplog.text


def test_login_code_never_raises(monkeypatch, caplog, net):
    assert meeting_emails.send_login_code("not an address", "123456", "Acme") is None
    assert meeting_emails.send_login_code(None, None, None) is None
    assert net == []

    def boom(url, **kw):
        raise httpx.ConnectError("secret " + REC_ADDR)
    monkeypatch.setattr(httpx, "post", boom)
    assert meeting_emails.send_login_code(REC_ADDR, "654321", "Acme") is None
    assert REC_ADDR not in caplog.text and "654321" not in caplog.text
    monkeypatch.setattr(brief_email, "_mocked", lambda: True)
    assert meeting_emails.send_login_code(REC_ADDR, "654321", "Acme") is None


def test_company_shown_in_contacts_uses_stand_name_fallback(net):
    meeting_emails.send_contacts(world())
    cand_mail = next(c for c in net if c["json"]["to"] == [CAND_ADDR])
    assert "Acme Inventada" in body(cand_mail)


def test_no_token_in_any_link(net):
    intro = world()
    meeting_emails.send_reminder(intro, "1h")
    meeting_emails.send_cancelled(intro, "L1")
    meeting_emails.send_contacts(intro)
    meeting_emails.send_spot_offer(NS(id="abc", candidate_id="L1", company="Acme"))
    for c in net:
        assert "token" not in body(c).lower()
