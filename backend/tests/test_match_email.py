"""Part 1. D10 (#170): the email both people get on a double yes. No network: httpx.post is always replaced."""
import logging
from datetime import datetime, timezone

import httpx
import pytest

from app.contracts import AgentCard, MatchResult, Person, Verdict
from app.people import brief_email, match_email
from app.people.meeting import DEFAULT_SPOTS
from app.platform import auth
from app.platform.models import Intro, Meeting
from app.platform.store import store

ANA_ADDR, BRUNO_ADDR = "ana.secreta@example.org", "bruno.secreto@example.org"
NOW = datetime(2026, 12, 12, 17, 2, tzinfo=timezone.utc)          # 18:02 in Madrid


@pytest.fixture(autouse=True)
def fresh_store(monkeypatch):
    for name in ("people", "results", "intros", "edit_tokens", "cards"):
        monkeypatch.setattr(store, name, {})
    monkeypatch.setenv("FRONT_URL", "https://app.example.org")


@pytest.fixture
def net(monkeypatch):
    """Resend on: key set, mocks off. Returns (calls, answer) where answer(resp) sets what httpx.post gives."""
    monkeypatch.setenv("RESEND_API_KEY", "re_test")
    monkeypatch.setattr(brief_email, "_mocked", lambda: False)
    calls = []

    def answer(resp):
        def post(url, **kw):
            calls.append(kw)
            if isinstance(resp, Exception):
                raise resp
            return httpx.Response(200, json={"id": f"re_{len(calls)}"}) if resp is None else resp
        monkeypatch.setattr(httpx, "post", post)
    answer(None)
    return calls, answer


def setup(b_source="live", meeting=None, evidence=("cita textual",), reasons=("Los dos construís agentes.",)):
    ana = Person(id="ana", source="live", display_name="Ana Prueba", headline="Fundadora", email=ANA_ADDR,
                 interests=["agentes"], offers=["producto B2B"])
    bruno = Person(id="bruno", source=b_source, display_name="Bruno Ejemplo", headline="CTO",
                   email=BRUNO_ADDR, offers=["agentes en producción"])
    store.people.update({"ana": ana, "bruno": bruno})
    v = Verdict(a_id="ana", b_id="bruno", value_for_a=4, value_for_b=4, dealbreaker_hit=False,
                evidence=list(evidence), first_question="¿Qué agente tenéis en producción?", reasons=list(reasons))
    store.results["ana"] = [MatchResult(a_id="ana", b_id="bruno", is_match=True, score=80, verdict=v, conversation_id="m1")]
    intro = Intro(id="i1", match_id="m1", a_id="ana", b_id="bruno", score=80, first_question=v.first_question,
                  from_id="ana", to_id="bruno", status="accepted", created_at=NOW, decided_at=NOW, meeting=meeting)
    store.intros["i1"] = intro
    return intro


def body(kw) -> str:
    return kw["json"]["html"] + kw["json"]["text"]


def test_both_live_sides_get_the_same_suggested_meeting_and_a_confirm_link(net):
    calls, _ = net
    sent = match_email.send_match(setup(), now=NOW)
    assert sent == {"ana": "re_1", "bruno": "re_2"}
    assert [kw["json"]["to"] for kw in calls] == [[ANA_ADDR], [BRUNO_ADDR]]
    places = {p for p in DEFAULT_SPOTS for kw in calls if p in kw["json"]["text"]}
    assert len(places) == 1                                   # both read the same place
    for kw, me, them in ((calls[0], "ana", "Bruno Ejemplo"), (calls[1], "bruno", "Ana Prueba")):
        text = kw["json"]["text"]
        assert them in kw["json"]["subject"] and "Quedada sugerida" in text and "sáb 12/12, 18:15" in text
        assert f'href="https://app.example.org/meetings/{me}"' in kw["json"]["html"]
        assert f"Confirmar quedada: https://app.example.org/meetings/{me}" in text
        assert "Los dos construís agentes." in text


def test_first_question_only_for_the_side_it_was_written_for(net):
    calls, _ = net
    match_email.send_match(setup(), now=NOW)
    assert "¿Qué agente tenéis en producción?" in calls[0]["json"]["text"]
    assert "Pregunta para empezar" not in calls[1]["json"]["text"]


@pytest.mark.parametrize("status,title", [("proposed", "Quedada propuesta"), ("confirmed", "Quedada confirmada")])
def test_a_meeting_already_on_the_intro_wins_over_the_suggestion(net, status, title):
    calls, _ = net
    m = Meeting(at=datetime(2026, 12, 13, 10, 30, tzinfo=timezone.utc), place="Stand 12", proposed_by="ana",
                status=status, updated_at=NOW)
    match_email.send_match(setup(meeting=m), now=NOW)
    for kw in calls:
        assert f"{title}: Stand 12, dom 13/12, 11:30" in kw["json"]["text"]
        assert not any(p in kw["json"]["text"] for p in DEFAULT_SPOTS)


@pytest.mark.parametrize("source", ["simulated", "dataset", "nova"])
def test_never_emails_a_simulated_or_dataset_person(net, source):
    calls, _ = net
    assert match_email.send_match(setup(b_source=source), now=NOW) == {"ana": "re_1"}
    assert [kw["json"]["to"] for kw in calls] == [[ANA_ADDR]]


def test_live_person_without_address_is_skipped(net):
    calls, _ = net
    setup()
    store.people["bruno"] = store.people["bruno"].model_copy(update={"email": ""})
    assert match_email.send_match(store.intros["i1"], now=NOW) == {"ana": "re_1"} and len(calls) == 1


def test_no_key_or_mocks_sends_nothing_and_logs_skipped(monkeypatch, caplog):
    def boom(*a, **k):
        raise AssertionError("no network")
    monkeypatch.setattr(httpx, "post", boom)
    monkeypatch.setenv("RESEND_API_KEY", "re_test")             # conftest runs with MOCK_PARTS=all
    with caplog.at_level(logging.INFO):
        assert match_email.send_match(setup(), now=NOW) == {}
    assert "match email skipped" in caplog.text
    monkeypatch.delenv("RESEND_API_KEY")
    monkeypatch.setattr(brief_email, "_mocked", lambda: False)
    assert match_email.send_match(store.intros["i1"], now=NOW) == {}


def test_not_accepted_intro_sends_nothing(net):
    calls, _ = net
    intro = setup().model_copy(update={"status": "requested"})
    assert match_email.send_match(intro, now=NOW) == {} and calls == []


@pytest.mark.parametrize("resp", [httpx.Response(500, json={}), httpx.ConnectError(f"no route for {ANA_ADDR}")])
def test_resend_error_never_raises_nor_logs_the_address(net, resp, caplog):
    calls, answer = net
    answer(resp)
    with caplog.at_level(logging.DEBUG):
        assert match_email.send_match(setup(), now=NOW) == {}
    assert ANA_ADDR not in caplog.text and BRUNO_ADDR not in caplog.text


def test_carries_no_private_field_no_secret_and_no_edit_token(net, caplog):
    """A verdict whose evidence holds secrets and a card with private goal, dealbreakers and ask: none of it, no
    contact detail from a reason and no edit token ever reaches an email or the log."""
    calls, _ = net
    intro = setup(evidence=["SECRET-EVIDENCE: busca SECRET-ASK"],
                  reasons=["Encajan. Escríbele a leak@x.io o al 612 345 678"])
    store.cards["bruno"] = AgentCard(person_id="bruno", summary="s", wants=[], offers=[],
                                     private_goal="SECRET-GOAL", dealbreakers=["SECRET-DEALBREAKER"])
    tokens = [auth.new_token("ana"), auth.new_token("bruno")]
    with caplog.at_level(logging.DEBUG):
        match_email.send_match(intro, now=NOW)
    assert len(calls) == 2
    for kw in calls:
        b = body(kw)
        for secret in ("SECRET-", "leak@x.io", "612 345 678", *tokens):
            assert secret not in b
        assert "token" not in b.lower()
    log = caplog.text
    assert ANA_ADDR not in log and BRUNO_ADDR not in log and "Bruno Ejemplo" not in log and "Quedada" not in log
    assert "re_1" in log and "re_2" in log


def test_render_escapes_html():
    me = Person(id="a", source="live", display_name="<b>Ana</b>")
    other = Person(id="b", source="live", display_name="<script>x</script>", headline="<i>CTO</i>")
    _, html, _ = match_email.render_match(me, other, None, {"at": NOW, "place": "<b>Barra</b>", "status": "confirmed"})
    assert "<script>" not in html and "<b>Barra" not in html and "&lt;b&gt;Barra&lt;/b&gt;" in html


def test_render_without_a_meeting_points_to_the_app():
    me, other = Person(id="a", source="live", display_name="Ana"), Person(id="b", source="live", display_name="Bea")
    _, _, text = match_email.render_match(me, other, None, None)
    assert "Elegid sitio y hora en la app." in text and "Confirmar quedada: https://app.example.org/meetings/a" in text


def test_preview_script_writes_html(tmp_path):
    out = tmp_path / "m.html"
    assert match_email.main(["--preview", str(out)]) == 0
    assert "Confirmar quedada" in out.read_text(encoding="utf-8")


# ---------- The hook in POST /intros/{iid}/accept (Part 4) ----------

def _request_then_accept(client):
    setup()
    store.intros.clear()
    heads = {pid: {"X-Edit-Token": auth.new_token(pid)} for pid in ("ana", "bruno")}
    iid = client.post("/matches/m1/request", json={"by": "ana"}, headers=heads["ana"]).json()["id"]
    return client.post(f"/intros/{iid}/accept", json={"by": "bruno"}, headers=heads["bruno"]), iid


@pytest.fixture
def client():
    from fastapi.testclient import TestClient

    from app.main import app
    return TestClient(app)


def test_the_confirmed_meeting_emails_both_sides_not_the_accept(client, net, monkeypatch):
    """C10 (#297): the match email waits for the meeting both sides confirmed."""
    calls, _ = net
    monkeypatch.setattr(match_email, "notify_match", lambda intro: match_email.send_match(intro))   # inline
    r, iid = _request_then_accept(client)
    assert r.status_code == 200 and r.json()["status"] == "accepted"
    assert calls == []                                                       # accepted, no meeting yet: no email
    from datetime import timedelta
    at = (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat()
    heads = {pid: {"X-Edit-Token": auth.new_token(pid)} for pid in ("ana", "bruno")}
    assert client.post(f"/intros/{iid}/meeting", json={"by": "ana", "at": at, "place": "Barra"},
                       headers=heads["ana"]).status_code == 200
    assert calls == []                                                       # proposed: still no email
    assert client.post(f"/intros/{iid}/meeting/confirm", json={"by": "bruno"}, headers=heads["bruno"]).status_code == 200
    assert sorted(kw["json"]["to"][0] for kw in calls) == [ANA_ADDR, BRUNO_ADDR]


@pytest.mark.parametrize("fail", ["resend", "raise"])
def test_accept_answers_200_when_the_email_fails(client, net, monkeypatch, fail):
    _, answer = net
    if fail == "resend":
        answer(httpx.Response(500, json={}))
        monkeypatch.setattr(match_email, "notify_match", lambda intro: match_email.send_match(intro))
    else:
        def boom(intro):
            raise RuntimeError("boom")
        monkeypatch.setattr(match_email, "notify_match", boom)
    r, _ = _request_then_accept(client)
    assert r.status_code == 200 and r.json()["status"] == "accepted"


def test_crossed_request_is_the_double_yes_and_waits_for_the_meeting_to_email(client, net, monkeypatch):
    calls, _ = net
    monkeypatch.setattr(match_email, "notify_match", lambda intro: match_email.send_match(intro))
    setup()
    store.intros.clear()
    heads = {pid: {"X-Edit-Token": auth.new_token(pid)} for pid in ("ana", "bruno")}
    first = client.post("/matches/m1/request", json={"by": "ana"}, headers=heads["ana"])
    assert first.json()["status"] == "requested" and calls == []          # one yes only: no email
    r = client.post("/matches/m1/request", json={"by": "bruno"}, headers=heads["bruno"])
    assert r.status_code == 200 and r.json()["status"] == "accepted"
    assert calls == []                                       # C10: the email waits for the confirmed meeting


def test_request_answers_200_when_the_email_raises(client, net, monkeypatch):
    def boom(intro):
        raise RuntimeError("boom")
    monkeypatch.setattr(match_email, "notify_match", boom)
    setup()
    store.intros.clear()
    heads = {pid: {"X-Edit-Token": auth.new_token(pid)} for pid in ("ana", "bruno")}
    client.post("/matches/m1/request", json={"by": "ana"}, headers=heads["ana"])
    r = client.post("/matches/m1/request", json={"by": "bruno"}, headers=heads["bruno"])
    assert r.status_code == 200 and r.json()["status"] == "accepted"


def test_notify_runs_in_a_thread_and_never_raises(monkeypatch):
    import threading
    seen = []
    done = threading.Event()
    monkeypatch.setattr(match_email, "send_match", lambda intro: (seen.append(threading.current_thread().name), done.set()))
    match_email.notify_match("intro")
    assert done.wait(2) and seen == ["match-email"]
