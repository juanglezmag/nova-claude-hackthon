"""D9 (#322): every email the app sends is in English. Renders each type with English sample data, no network."""
import re
from types import SimpleNamespace as NS

from app.contracts import MatchResult, Person, Verdict
from app.people import brief_email, match_email, meeting_emails
from app.people.brief import build_brief

SPANISH = re.compile(
    r"[¿¡áéíóúñ]|\b(hola|tu|tus|tienes|con|para|por|que|qué|quedada|quedar|quedas|reunión|mañana|hueco|código|gracias|"
    r"cancelada|cancelado|elegir|ver|empresa|equipo|persona|personas|encaje|sala|ejemplo|vemos|stand de|"
    r"escríbele|correo|dirección|apuntarte|agente|habló|hablar)\b", re.IGNORECASE)


def _check(label, subject, html, text):
    for part, s in (("subject", subject), ("html", html), ("text", text)):
        # the link and the doctype/CSS are not words; strip tags and attributes before looking
        visible = re.sub(r"<[^>]+>", " ", s) if part == "html" else s
        m = SPANISH.search(visible)
        assert m is None, f"{label} {part}: Spanish left: {m.group(0)!r}"
    assert 'lang="es"' not in html


def test_every_email_type_is_english():
    me = Person(id="L1", source="live", display_name="Lucy Test", email="lucy@example.org", interests=["AI"])
    other = Person(id="L2", source="live", display_name="Dan Madeup", headline="ML engineer", offers=["AI agents"])
    v = Verdict(a_id="L1", b_id="L2", value_for_a=4, value_for_b=3, dealbreaker_hit=False, evidence=[],
                first_question="How many hours a week could you give?", reasons=["Looking for a project."], outcome="yes")
    result = MatchResult(a_id="L1", b_id="L2", is_match=True, score=72, verdict=v, conversation_id="c")
    meeting = {"at": "2026-12-12T18:30:00+01:00", "place": "Coffee bar", "status": "confirmed"}

    brief = build_brief("L1", [result], [me, other], [{"person_id": "N1", "display_name": "A*** R.",
                                                          "headline": "Partner", "why": ["Invests in AI"]}])
    intro = {"from_id": "L1", "to_id": "L2", "status": "accepted", "meeting": meeting}
    _check("brief", *brief_email.render(brief, me, [intro]))
    _check("brief empty", *brief_email.render(build_brief("L1", [], [me]), me, []))
    ex_brief, ex_me = brief_email.example()
    _check("brief example", *brief_email.render(ex_brief, ex_me, brief_email.example_intros(ex_me)))
    assert "example profile" in brief_email.render(ex_brief, ex_me, [])[1]

    _check("match", *match_email.render_match(me, other, result, meeting))
    for status in ("proposed", "suggested"):
        _check(f"match {status}", *match_email.render_match(me, other, result, {**meeting, "status": status}))
    _check("match no meeting", *match_email.render_match(me, other, result, None))

    side_me = meeting_emails._Side("L1", "L1", me, False, "")
    side_other = meeting_emails._Side("recruiter", "S1", Person(id="S1", source="simulated", display_name="Acme · Hiring"),
                                      True, "rec@example.org")
    nameless = meeting_emails._Side("L9", "L9", None, False, "")
    for kind in ("24h", "1h"):
        _check(f"reminder {kind}", *meeting_emails.render_reminder(side_me, side_other, meeting, kind, "Why us?"))
    _check("reminder nameless", *meeting_emails.render_reminder(nameless, side_me, meeting, "24h"))
    _check("cancelled", *meeting_emails.render_cancelled(side_me, side_other, meeting))
    _check("spot offer", *meeting_emails.render_spot_offer(me, NS(id="o1", company="Acme", at=meeting["at"], place="Table 2")))
    _check("contacts", *meeting_emails.render_contacts(side_me, side_other))
    _check("contacts to stand", *meeting_emails.render_contacts(side_other, side_me))
    _check("contacts no address", *meeting_emails.render_contacts(side_me, nameless))
    _check("login code", *meeting_emails.render_login_code("rec@example.org", "123456", "Acme"))
    _check("login code no company", *meeting_emails.render_login_code("rec@example.org", "123456", ""))
    assert brief_email._when("2026-12-12T18:30:00+01:00") == "Sat 12/12, 18:30"


def test_meeting_places_are_english_also_the_ones_saved_before():
    from app.people.meeting import DEFAULT_SPOTS
    from app.platform.models import _OLD_PLACES, Meeting
    assert set(DEFAULT_SPOTS) <= set(_OLD_PLACES.values())
    for old, new in _OLD_PLACES.items():
        assert SPANISH.search(new) is None
        m = Meeting(at="2026-12-13T11:00:00+01:00", place=old, proposed_by="L1", status="confirmed", updated_at="2026-12-13T10:00:00+01:00")
        assert m.place == new


def test_footers_say_who_gets_the_address():
    """send_contacts gives each side the other's address after a confirmed meeting, so no footer may deny it."""
    b, me = brief_email.example()
    for _, html, _text in (brief_email.render(b, me, []), meeting_emails._page("s", "h", "l", ["x"], "", ("go", "https://example.org"))):
        assert "after a meeting you both confirmed" in html and "with anyone" not in html
