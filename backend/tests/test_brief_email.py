"""Part 1. D9 (#55): the brief and its email. No network: httpx.post is always replaced."""
import logging
from datetime import datetime, timezone

import httpx
import pytest

from app.contracts import MatchResult, OutsideItem, Person, Verdict
from app.people import brief_email
from app.people.brief import MAX_ITEMS, build_brief
from app.people.brief_email import clean_email, render, send

ADDR = "lucia.secreta@example.org"

ME = Person(id="L1", source="live", display_name="Lucía Prueba", email=ADDR,
            interests=["agentes de IA"], offers=["producto B2B"])
OTHERS = [
    Person(id="S1", source="simulated", display_name="Marta Ejemplo", headline="CTO", interests=["producto B2B"],
           offers=["agentes de IA en producción"], extra={"private_goal": "SECRET-GOAL"}),
    Person(id="L2", source="live", display_name="Diego", headline="ML", offers=["Python"]),
    Person(id="H3", source="simulated", display_name="Nora", headline="Diseño", offers=["research"]),
    Person(id="N9", source="nova", display_name="Real Nova", headline="never at the event"),
]


def result(b, score, reasons=("Buen encaje",), evidence=("hola",), q="¿Qué haces?"):
    v = Verdict(a_id=ME.id, b_id=b, value_for_a=3, value_for_b=3, dealbreaker_hit=True, evidence=list(evidence),
                first_question=q, reasons=list(reasons), outcome="yes")
    return MatchResult(a_id=ME.id, b_id=b, is_match=score >= 50, score=score, verdict=v, conversation_id=f"c_{b}")


RESULTS = [result("L2", 70), result("S1", 90, reasons=("Tiene agentes en producción, llama al 612 345 678 o leak@x.io",
                                                       "Busca producto", "Tercer motivo")),
           result("H3", 20, reasons=()), result("N9", 99)]
OUTSIDE = [{"person_id": "N7", "display_name": "A*** R.", "headline": "Partner", "why": ["Invierte en IA"]}]


@pytest.fixture
def brief():
    return build_brief(ME.id, RESULTS, [ME, *OTHERS], OUTSIDE)


def test_brief_orders_by_score_keeps_low_scores_and_skips_nova(brief):
    assert [i.person_id for i in brief.items] == ["S1", "L2", "H3"]
    low = brief.items[-1]
    assert low.score == 20 and low.why and low.why[0].startswith("Weak fit")
    assert brief.outside == [OutsideItem(person_id="N7", display_name="A*** R.", headline="Partner", why=["Invierte en IA"])]


def test_brief_caps_items_and_ignores_other_peoples_results():
    many = [Person(id=f"S{i}", source="simulated", display_name=f"P{i}") for i in range(10)]
    rs = [result(p.id, 10 + i) for i, p in enumerate(many)] + [result("S1", 99).model_copy(update={"a_id": "other"})]
    b = build_brief(ME.id, rs, {p.id: p for p in [ME, *many]}, [])
    assert len(b.items) == MAX_ITEMS and b.items[0].person_id == "S9"


def test_brief_carries_no_private_field_or_secret(brief):
    """Evidence (quotes), card/vault secrets in a person's extra, and contact details in a reason never come out."""
    secret_verdict = result("S1", 90, evidence=["SECRET-EVIDENCE: my ask is SECRET-ASK"],
                            reasons=["Encaja. SECRET-DEALBREAKER no aparece aquí? leak@x.io"])
    for b in (build_brief(ME.id, RESULTS, [ME, *OTHERS], OUTSIDE), build_brief(ME.id, [secret_verdict], [ME, *OTHERS])):
        subject, html, text = render(b, ME)
        dumped = b.model_dump_json() + "".join(str(getattr(i, "topics", "")) for i in b.items)
        for blob in (dumped, subject, html, text):
            for s in ("SECRET-EVIDENCE", "SECRET-GOAL", "SECRET-ASK", "612 345 678", "leak@x.io", ADDR):
                assert s not in blob, s


def test_render_three_matches_and_outside(brief):
    subject, html, text = render(brief, ME)
    assert "3 people" in subject
    assert html.count("What to talk about") == 3
    assert html.count("example profile") == 2            # S1 and H3 are simulated; L2 is live
    assert "Outside the room" in html and "A*** R." in html
    assert 'name="viewport"' in html and "Hi Lucía" in html
    for item in text.split("\n\n")[2:5]:                    # one block per person, each under 120 words
        assert 0 < len(item.split()) < 120


def test_render_without_outside_has_no_outside_section():
    b = build_brief(ME.id, RESULTS, [ME, *OTHERS], [])
    assert "Outside the room" not in render(b, ME)[1]


def test_render_escapes_html():
    p = Person(id="S5", source="simulated", display_name="<script>x</script>")
    _, html, _ = render(build_brief(ME.id, [result("S5", 80)], [ME, p]), ME)
    assert "<script>" not in html and "&lt;script&gt;" in html


@pytest.fixture
def no_net(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("network call")
    monkeypatch.setattr(httpx, "post", boom)


def test_no_key_means_no_network(no_net, brief, monkeypatch, caplog):
    monkeypatch.delenv("RESEND_API_KEY", raising=False)
    monkeypatch.setattr(brief_email, "_mocked", lambda: False)
    with caplog.at_level(logging.INFO):
        assert send(ME, brief) is False
    assert "brief email skipped" in caplog.text


def test_mock_parts_mean_no_network_even_with_a_key(no_net, brief, monkeypatch, caplog):
    monkeypatch.setenv("RESEND_API_KEY", "re_test")        # conftest runs with MOCK_PARTS=all
    with caplog.at_level(logging.INFO):
        assert send(ME, brief) is False
    assert "brief email skipped" in caplog.text


def test_no_address_means_no_network(no_net, brief, monkeypatch):
    monkeypatch.setenv("RESEND_API_KEY", "re_test")
    monkeypatch.setattr(brief_email, "_mocked", lambda: False)
    assert send(ME.model_copy(update={"email": ""}), brief) is False


@pytest.fixture
def live_send(monkeypatch):
    monkeypatch.setenv("RESEND_API_KEY", "re_test")
    monkeypatch.setenv("EMAIL_FROM", "Brief <brief@example.org>")
    monkeypatch.setattr(brief_email, "_mocked", lambda: False)
    calls = []

    def answer(resp):
        def post(url, **kw):
            calls.append((url, kw))
            if isinstance(resp, Exception):
                raise resp
            return resp
        monkeypatch.setattr(httpx, "post", post)
    return calls, answer


@pytest.mark.parametrize("resp", [httpx.Response(500, json={"message": "boom"}), httpx.Response(422, json={}),
                                  httpx.ConnectError(f"cannot reach for {ADDR}"), ValueError("bad json")])
def test_resend_error_returns_false_and_never_raises(live_send, brief, resp, caplog):
    _, answer = live_send
    answer(resp)
    with caplog.at_level(logging.DEBUG):
        assert send(ME, brief) is False
    assert ADDR not in caplog.text


def test_send_posts_to_resend_and_logs_neither_address_nor_body(live_send, brief, caplog):
    calls, answer = live_send
    answer(httpx.Response(200, json={"id": "re_123"}))
    with caplog.at_level(logging.DEBUG):
        assert send(ME, brief) is True
    url, kw = calls[0]
    assert url == brief_email.RESEND_URL and kw["headers"]["Authorization"] == "Bearer re_test"
    assert kw["json"]["to"] == [ADDR] and kw["json"]["from"] == "Brief <brief@example.org>" and kw["timeout"]
    assert "re_123" in caplog.text
    assert ADDR not in caplog.text and "Marta Ejemplo" not in caplog.text and "What to talk about" not in caplog.text


@pytest.mark.parametrize("raw,ok", [("  a@b.co ", "a@b.co"), ("", ""), (None, "")])
def test_clean_email_accepts(raw, ok):
    assert clean_email(raw) == ok


@pytest.mark.parametrize("raw", ["nope", "a@b", "a b@c.de", "x" * 250 + "@b.co", "a@b.co\nBcc: c@d.ef"])
def test_clean_email_rejects_without_echoing(raw):
    with pytest.raises(ValueError) as e:
        clean_email(raw)
    assert raw.strip() not in str(e.value)


def test_preview_script_writes_html(tmp_path):
    out = tmp_path / "sub" / "out.html"
    assert brief_email.main(["--preview", str(out)]) == 0
    html = out.read_text(encoding="utf-8")
    assert "What to talk about" in html and "example profile" in html and "Outside the room" in html
    assert "We meet at Table 3, next to the stage, Sat 12/12, 18:30" in html


# ---------- C9 (#170): the meeting point of a double yes ----------

def intro(other, status="accepted", meeting_status="confirmed", at="2026-12-12T17:30:00+00:00", sent=True):
    m = None if meeting_status is None else {"at": at, "place": "Table 3, next to the stage", "status": meeting_status}
    a, b = (ME.id, other) if sent else (other, ME.id)
    return {"id": f"i_{other}", "from_id": a, "to_id": b, "status": status, "meeting": m}


def test_render_shows_a_confirmed_meeting_on_that_person_only(brief):
    _, html, text = render(brief, ME, [intro("S1", sent=False)])
    line = "We meet at Table 3, next to the stage, Sat 12/12, 18:30"      # 17:30 UTC is 18:30 in Madrid
    assert html.count(line) == 1 and text.count(line) == 1
    s1, l2 = text.index("Marta Ejemplo"), text.index("Diego")
    assert s1 < text.index(line) < l2


def test_render_without_a_confirmed_meeting_is_unchanged(brief):
    plain = render(brief, ME, [])
    for i in ([intro("S1", meeting_status="proposed")], [intro("S1", meeting_status=None)],
              [intro("S1", status="requested")], [intro("S1", at="not a date")],
              [{**intro("S1"), "from_id": "X", "to_id": "S1"}]):           # someone else's intro
        assert render(brief, ME, i) == plain
    assert "We meet" not in plain[1] and "We meet" not in plain[2]


def test_render_reads_intro_objects_and_escapes_the_place(brief):
    from types import SimpleNamespace as NS
    m = NS(at=datetime(2026, 12, 13, 10, 0, tzinfo=timezone.utc), place="<b>Barra</b>", status="confirmed")
    i = NS(id="i", from_id="L2", to_id=ME.id, status="accepted", meeting=m)
    _, html, text = render(brief, ME, [i])
    assert "We meet at &lt;b&gt;Barra&lt;/b&gt;, Sun 13/12, 11:00" in html and "<b>Barra" not in html
    assert "We meet at <b>Barra</b>, Sun 13/12, 11:00" in text


# ---------- D10: "Request to meet" ----------

def test_every_person_has_a_quiero_quedar_button_to_the_app(brief, monkeypatch):
    monkeypatch.setenv("FRONT_URL", "https://app.example.org/")
    _, html, text = render(brief, ME, [])
    link = "https://app.example.org/results/L1"
    assert html.count(f'href="{link}"') == len(brief.items) and html.count("Request to meet") == len(brief.items)
    assert text.count(f"Request to meet: {link}") == len(brief.items)


def test_front_url_defaults_to_localhost_and_ignores_junk(brief, monkeypatch):
    monkeypatch.delenv("FRONT_URL", raising=False)
    assert 'href="http://localhost:3000/results/L1"' in render(brief, ME, [])[1]
    monkeypatch.setenv("FRONT_URL", "javascript:alert(1)")
    assert "javascript:" not in render(brief, ME, [])[1]


def test_brief_links_carry_no_edit_token(brief, monkeypatch):
    from app.platform import auth
    from app.platform.store import store
    token = auth.new_token(ME.id)
    try:
        _, html, text = render(brief, ME, [])
    finally:
        store.edit_tokens.pop(ME.id, None)
    assert token not in html and token not in text and "token" not in html.lower()


def test_simulated_person_is_never_emailed(live_send, brief):
    calls, answer = live_send
    answer(httpx.Response(200, json={"id": "re_1"}))
    sim = ME.model_copy(update={"source": "simulated"})
    assert send(sim, brief) is False and calls == []
