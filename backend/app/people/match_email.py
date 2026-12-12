"""Part 1. D10 (#170): the email both people get when an introduction becomes a double yes.

    render_match(me, other, result, meeting) -> (subject, html, text)
    send_match(intro, now=None) -> {person id: Resend message id}     only the sides actually emailed
    notify_match(intro) -> None                                         send_match in a thread; never blocks or raises

Content: who the other person is and why (public fields only, built like the brief: the verdict's reasons and first
question, the other's public profile, all scrubbed), the meeting and a "Confirm meeting" button. The meeting is
the intro's own (Part 4, #179) when one was proposed or confirmed; otherwise the default from
`meeting.suggest_meeting`, computed once so both people read the same place and time.

The button opens FRONT_URL/meetings/{pid}: the Meetings tab (web, #181) where that person proposes or confirms. No
token or anything that acts for someone goes in a link. Only live attendees with an address are emailed: never a
simulated, seeded or Nova person. Without RESEND_API_KEY or with mocks on nothing is sent ("match email skipped").
Never logs an address or a body.

Preview without sending: python -m app.people.match_email --preview out.html
"""
from __future__ import annotations

import argparse
import logging
import threading
from datetime import datetime, timezone
from pathlib import Path

from app.contracts import DEFAULT_EVENT, MatchResult, Person, Verdict
from app.people.brief import _item
from app.people.brief_email import _e, _first_name, _when, app_link, button_html, deliver, skip_reason

logger = logging.getLogger(__name__)

MEETINGS_PATH = "/meetings/{pid}"      # web/app/meetings/[pid] (#181): propose or confirm when and where
CONFIRM_LABEL = "Confirm meeting"


def _get(obj, key: str):
    return obj.get(key) if isinstance(obj, dict) else getattr(obj, key, None)


def _meeting_lines(meeting, stand: bool = False) -> tuple[str, str]:
    """(title, detail) of the meeting box. `meeting` has at, place and status (proposed, confirmed or suggested).
    `stand`: the other person is company staff who can refer (job fair, C10), so the meeting is at their stand."""
    place = " ".join(str(_get(meeting, "place") or "").split())
    when = _when(_get(meeting, "at"))
    status = _get(meeting, "status")
    name = "Meeting at their stand" if stand else "Meeting"
    if not place or not when:
        return name, "Choose a place and time in the app."
    where = f"{place}, {when}"
    if status == "confirmed":
        return (f"{name} (confirmed)" if stand else "Meeting confirmed"), where
    label = "proposed" if status == "proposed" else "suggested"
    return (f"{name} ({label})" if stand else f"Meeting {label}"), f"{where}. Confirm it or suggest another time in the app."


def render_match(me: Person, other: Person, result: MatchResult | None, meeting) -> tuple[str, str, str]:
    """(subject, html, text) of the match email for `me` about `other`. Only public fields: the verdict's reasons
    and first question (scrubbed, as in the brief) and `other`'s public profile; never evidence, card or vault."""
    if result is None:
        result = MatchResult(a_id=me.id, b_id=other.id, is_match=True, score=0, conversation_id="",
                             verdict=Verdict(a_id=me.id, b_id=other.id, value_for_a=0, value_for_b=0,
                                             dealbreaker_hit=False, evidence=[], first_question="", reasons=[]))
    item = _item(result, me, other)
    if not [r for r in result.verdict.reasons if r and r.strip()]:
        item.why = []                                  # no "weak fit" filler in a match email
    name, them = _first_name(me), item.display_name
    subject = f"Match with {them}: you both want to meet"
    title, detail = _meeting_lines(meeting, stand=bool(item.refer))
    link = app_link(MEETINGS_PATH, me.id)
    headline = f'<p style="margin:2px 0 0;color:#5a5a5a;">{_e(item.headline)}</p>' if item.headline else ""
    if item.refer:
        headline += f'<p style="margin:8px 0 0;font-weight:600;color:#1d4d2b;">{_e(item.refer)}</p>'
    why = "".join(f'<li style="margin:0 0 4px;">{_e(w)}</li>' for w in item.why)
    why_block = (f'<p style="margin:12px 0 4px;font-size:13px;font-weight:600;text-transform:uppercase;'
                 f'letter-spacing:.04em;color:#6b6b6b;">Why</p><ul style="margin:0;padding-left:18px;">{why}</ul>'
                 ) if why else ""
    question = (f'<p style="margin:12px 0 0;padding:10px 12px;border-left:3px solid #1a1a1a;background:#f7f5f0;">'
                f'<strong>A question to start:</strong> {_e(item.first_question)}</p>') if item.first_question else ""
    box = (f'<div style="margin:14px 0 0;padding:12px;border-radius:8px;background:#e8f3ea;color:#1d4d2b;">'
           f'<p style="margin:0;font-weight:600;">{_e(title)}</p><p style="margin:4px 0 0;">{_e(detail)}</p></div>')
    html_page = (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1"><meta name="color-scheme" content="light">'
        f'<title>{_e(subject)}</title></head>'
        '<body style="margin:0;padding:0;background:#f4f2ee;color:#1a1a1a;font-family:-apple-system,BlinkMacSystemFont,'
        "'Segoe UI',Roboto,Helvetica,Arial,sans-serif;\">"
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f4f2ee;">'
        '<tr><td align="center" style="padding:16px;">'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;">'
        '<tr><td style="padding:8px 4px 16px;">'
        f'<p style="margin:0 0 4px;font-size:13px;letter-spacing:.04em;text-transform:uppercase;color:#6b6b6b;">{_e(DEFAULT_EVENT.name)}</p>'
        f'<h1 style="margin:0 0 8px;font-size:24px;line-height:1.25;">Hi {_e(name)}, you have a match</h1>'
        f'<p style="margin:0;font-size:16px;line-height:1.5;color:#3a3a3a;">You and {_e(them)} both said yes. '
        'Here is where to meet and how to start.</p></td></tr>'
        '<tr><td style="padding:0 0 12px;"><div style="background:#fff;border-radius:12px;padding:16px;font-size:15px;line-height:1.5;">'
        f'<h2 style="margin:0;font-size:18px;line-height:1.3;">{_e(them)}</h2>{headline}'
        f'{box}{why_block}{question}{button_html(CONFIRM_LABEL, link)}</div></td></tr>'
        '<tr><td style="padding:16px 4px 32px;font-size:13px;line-height:1.5;color:#6b6b6b;">'
        'You get this because you gave us your address when you signed up; we only share it with someone you met, after a meeting you both confirmed. '
        'You can delete your profile any time in the app.</td></tr>'
        '</table></td></tr></table></body></html>')
    text = [f"Hi {name}, you have a match ({DEFAULT_EVENT.name}).", "",
            f"You and {them} both said yes.", ""]
    text += [them] + ([item.headline] if item.headline else []) + ([item.refer] if item.refer else [])
    text += ["", f"{title}: {detail}"]
    if item.why:
        text += ["", "Why:"] + [f"- {w}" for w in item.why]
    if item.first_question:
        text += ["", f"A question to start: {item.first_question}"]
    text += ["", f"{CONFIRM_LABEL}: {link}"]
    return subject, html_page, "\n".join(text).strip() + "\n"


def _result_for(me_id: str, other_id: str, intro, store) -> MatchResult | None:
    """The MatchResult of `me` about `other` from the run (`store.results[me]`), else the intro's own match.
    The intro's first question is what a_id asks b_id: it is kept only for a_id."""
    for r in store.results.get(me_id, None) or []:
        if r.a_id == me_id and r.b_id == other_id:
            return r
    from app.platform.intros import find_match
    m = find_match(_get(intro, "match_id") or "")
    if m is None:
        return None
    if m.a_id != me_id:
        m = m.model_copy(update={"verdict": m.verdict.model_copy(update={"first_question": ""})})
    return m


def _meeting_for(intro, now: datetime, store) -> dict | None:
    """The intro's meeting when it has one; otherwise the suggested default (status "suggested"). None if no
    suggestion is possible."""
    m = _get(intro, "meeting")
    if m is not None:
        return {"at": _get(m, "at"), "place": _get(m, "place"), "status": _get(m, "status")}
    from app.people.meeting import spots_for, suggest_meeting, taken_from_intros
    try:
        s = suggest_meeting(str(_get(intro, "id")), now, taken_from_intros(store.intros.values()), spots_for())
    except ValueError:
        return None
    return {**s, "status": "suggested"}


def send_match(intro, now: datetime | None = None) -> dict[str, str]:
    """Emails both sides of an accepted intro. {person id: Resend id} for those emailed; sides that are not live
    attendees with an address, or with no key or mocks on, are skipped ("match email skipped"). Never raises."""
    sent: dict[str, str] = {}
    try:
        from app.platform.store import store
        if _get(intro, "status") != "accepted":
            return sent
        sides = (_get(intro, "from_id"), _get(intro, "to_id"))
        people = {pid: store.people.get(pid) for pid in sides}
        if any(p is None for p in people.values()):
            logger.warning("match email skipped for intro %s (person not found)", _get(intro, "id"))
            return sent
        if all(skip_reason(p) for p in people.values()):     # nobody to email: do not compute anything else
            for p in people.values():
                logger.warning("match email skipped for %s (%s)", p.id, skip_reason(p))
            return sent
        meeting = _meeting_for(intro, now or datetime.now(timezone.utc), store)
        for me_id, other_id in (sides, sides[::-1]):
            me, other = people[me_id], people[other_id]
            result = _result_for(me_id, other_id, intro, store)
            rid = deliver("match", me, lambda: render_match(me, other, result, meeting))
            if rid:
                sent[me_id] = rid
    except Exception as e:
        logger.warning("match email for intro %s failed: %s", _get(intro, "id"), type(e).__name__)
    return sent


def notify_match(intro) -> None:
    """send_match in a daemon thread, so an accept never waits for Resend. Never raises."""
    try:
        threading.Thread(target=send_match, args=(intro,), name="match-email", daemon=True).start()
    except Exception as e:
        logger.warning("match email not started: %s", type(e).__name__)


# ---------- Preview ----------

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Render the match email with synthetic people.")
    ap.add_argument("--preview", metavar="OUT.html", required=True, help="where to write the HTML")
    args = ap.parse_args(argv)
    me = Person(id="L-demo", source="live", display_name="Lucia Test", interests=["AI agents"])
    other = Person(id="L902", source="live", display_name="Diego Madeup", headline="ML engineer, looking for a project",
                   offers=["AI agents in production"])
    v = Verdict(a_id=me.id, b_id=other.id, value_for_a=4, value_for_b=3, dealbreaker_hit=False, evidence=[],
                first_question="How many hours a week could you give to a new project?",
                reasons=["They are looking for a project and could be the technical cofounder you want."], outcome="yes")
    r = MatchResult(a_id=me.id, b_id=other.id, is_match=True, score=72, verdict=v, conversation_id="conv_demo")
    meeting = {"at": "2026-12-12T18:30:00+01:00", "place": "Coffee bar", "status": "suggested"}
    subject, page, _ = render_match(me, other, r, meeting)
    out = Path(args.preview)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    print(f"{subject}\n-> {args.preview}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
