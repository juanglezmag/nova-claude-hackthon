"""Part 1. D9 (#55): the brief by email, sent through Resend's HTTP API at the end of a live attendee's run.

    render(brief, person) -> (subject, html, text)
    send(person, brief) -> bool          True only when Resend accepted the email. Never raises.

Env: RESEND_API_KEY (no key: nothing is sent), EMAIL_FROM (default Resend's test sender), FRONT_URL (the app the
buttons open, default http://localhost:3000). With MOCK_LLM=1 or any MOCK_PARTS group active nothing is sent either.
The address and the body are never logged: only the person id and Resend's message id.

Links carry no secret (D10, #170): never the edit token, nothing that acts for someone. A button only opens a page of
the app, where the browser that made the profile already holds its token; the action happens there. The brief's
"Quiero quedar" opens /results/{pid}, the page with the "request an introduction" button of each match.

Preview without sending: python -m app.people.brief_email --preview out.html
"""
from __future__ import annotations

import argparse
import html
import logging
import os
import re
from pathlib import Path
from string import Template
from urllib.parse import quote

import httpx

from app.contracts import DEFAULT_EVENT, Brief, BriefItem, MatchResult, OutsideItem, Person, Verdict

logger = logging.getLogger(__name__)

RESEND_URL = "https://api.resend.com/emails"
DEFAULT_FROM = "Brief <onboarding@resend.dev>"
TIMEOUT_S = 8.0
TEMPLATE = Path(__file__).parent / "templates" / "brief_email.html"
EXAMPLE_LABEL = "perfil de ejemplo"
DEFAULT_FRONT_URL = "http://localhost:3000"
RESULTS_PATH = "/results/{pid}"      # web/app/results/[pid]: each match with its "request an introduction" button
_EMAIL = re.compile(r"[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,24}")


def clean_email(raw: str | None) -> str:
    """The address trimmed, or "" if none was given. ValueError if it is not a plausible address.
    The message never repeats the address."""
    v = (raw or "").strip()
    if not v:
        return ""
    if len(v) > 254 or not _EMAIL.fullmatch(v):
        raise ValueError("email is not valid")
    return v


# ---------- Render ----------

def app_link(path: str, pid: str) -> str:
    """FRONT_URL + `path` with the person id filled in. Only the public profile id goes in the URL, never a token."""
    base = os.getenv("FRONT_URL", "").strip().rstrip("/")
    if not base.startswith(("http://", "https://")):
        base = DEFAULT_FRONT_URL
    return base + path.format(pid=quote(pid, safe=""))


def button_html(label: str, url: str) -> str:
    return (f'<p style="margin:14px 0 0;"><a href="{_e(url)}" style="display:inline-block;padding:10px 16px;'
            f'border-radius:8px;background:#1a1a1a;color:#ffffff;text-decoration:none;font-weight:600;">{_e(label)}</a></p>')


def _e(s: str) -> str:
    return html.escape(s or "", quote=True)


def _first_name(person: Person) -> str:
    return (person.display_name or "").split(" ")[0] or "hola"


def _label(item: BriefItem) -> str:
    return EXAMPLE_LABEL if item.source == "simulated" else ""


_DAYS = ("lun", "mar", "mié", "jue", "vie", "sáb", "dom")


def _when(at) -> str:
    """'sáb 13/12, 18:30' in the event's time zone, from a datetime or an ISO string; "" if unreadable."""
    from app.people.meeting import EVENT_TZ, _as_dt
    dt = _as_dt(at)
    if dt is None:
        return ""
    t = dt.astimezone(EVENT_TZ)
    return f"{_DAYS[t.weekday()]} {t.day}/{t.month}, {t:%H:%M}"


def _field(obj, key: str):
    return obj.get(key) if isinstance(obj, dict) else getattr(obj, key, None)


def confirmed_meetings(person_id: str, intros) -> dict[str, str]:
    """{other person id: "Os vemos en {place}, {when}"} for the double yes of `person_id` whose meeting (Part 4,
    #179: Intro.meeting) is confirmed. Proposed meetings, open requests and intros without a meeting give nothing."""
    return {pid: f"Os vemos en {where}" for pid, where in confirmed_spots(person_id, intros).items()}


def confirmed_spots(person_id: str, intros) -> dict[str, str]:
    """{other person id: "{place}, {when}"}: the confirmed meetings of `person_id` (see confirmed_meetings)."""
    out: dict[str, str] = {}
    for i in intros or ():
        m = _field(i, "meeting")
        sides = (_field(i, "from_id"), _field(i, "to_id"))
        if m is None or _field(i, "status") != "accepted" or person_id not in sides:
            continue
        place, when = " ".join(str(_field(m, "place") or "").split()), _when(_field(m, "at"))
        if _field(m, "status") == "confirmed" and place and when:
            out[sides[1] if sides[0] == person_id else sides[0]] = f"{place}, {when}"
    return out


def _store_intros() -> list:
    """The intros in the platform store, [] if it cannot be read: the email never fails for this."""
    try:
        from app.platform.store import store
        return list(store.intros.values())
    except Exception:
        return []


def meeting_line(item: BriefItem, where: str) -> str:
    """The meeting line of an item: at a job fair stand (someone who can refer) or a plain meeting. "" if none."""
    if not where:
        return ""
    return f"Reunión en su stand: {where}" if getattr(item, "refer", "") else f"Os vemos en {where}"


def _refer_html(item: BriefItem) -> str:
    refer = getattr(item, "refer", "")
    return f'<p style="margin:8px 0 0;font-weight:600;color:#1d4d2b;">{_e(refer)}</p>' if refer else ""


def _meeting_html(line: str) -> str:
    return (f'<p style="margin:12px 0 0;padding:10px 12px;border-radius:8px;background:#e8f3ea;color:#1d4d2b;'
            f'font-weight:600;">{_e(line)}</p>') if line else ""


def _item_html(i: int, item: BriefItem, meeting: str = "", link: str = "") -> str:
    topics = getattr(item, "topics", []) or []
    label = _label(item)
    badge = (f' <span style="display:inline-block;margin-left:4px;padding:1px 8px;border-radius:999px;background:#ece8df;'
             f'color:#5a5a5a;font-size:12px;font-weight:400;vertical-align:middle;">{_e(label)}</span>') if label else ""
    why = "".join(f'<li style="margin:0 0 4px;">{_e(w)}</li>' for w in item.why)
    talk = "".join(f'<li style="margin:0 0 4px;">{_e(t)}</li>' for t in topics)
    talk_block = (f'<p style="margin:12px 0 4px;font-size:13px;font-weight:600;text-transform:uppercase;letter-spacing:.04em;'
                  f'color:#6b6b6b;">De qué hablar</p><ul style="margin:0;padding-left:18px;">{talk}</ul>') if talk else ""
    question = (f'<p style="margin:12px 0 0;padding:10px 12px;border-left:3px solid #1a1a1a;background:#f7f5f0;">'
                f'<strong>Pregunta para empezar:</strong> {_e(item.first_question)}</p>') if item.first_question else ""
    headline = f'<p style="margin:2px 0 0;color:#5a5a5a;">{_e(item.headline)}</p>' if item.headline else ""
    return (f'<tr><td style="padding:0 0 12px;"><div style="background:#fff;border-radius:12px;padding:16px;font-size:15px;line-height:1.5;">'
            f'<p style="margin:0;font-size:13px;color:#6b6b6b;">{i}. Encaje {item.score}/100</p>'
            f'<h2 style="margin:2px 0 0;font-size:18px;line-height:1.3;">{_e(item.display_name)}{badge}</h2>{headline}'
            f'{_refer_html(item)}{_meeting_html(meeting)}'
            f'<ul style="margin:10px 0 0;padding-left:18px;">{why}</ul>{talk_block}{question}'
            f'{button_html(MEET_LABEL, link) if link else ""}</div></td></tr>')


def _outside_html(outside: list[OutsideItem]) -> str:
    if not outside:
        return ""
    rows = "".join(
        f'<li style="margin:0 0 8px;"><strong>{_e(o.display_name)}</strong>'
        + (f' · {_e(o.headline)}' if o.headline else "")
        + (f'<br><span style="color:#5a5a5a;">{_e("; ".join(o.why))}</span>' if o.why else "")
        + "</li>" for o in outside)
    return (f'<tr><td style="padding:8px 0 12px;"><div style="background:#fff;border-radius:12px;padding:16px;font-size:15px;line-height:1.5;">'
            f'<h2 style="margin:0 0 4px;font-size:18px;">Fuera de la sala</h2>'
            f'<p style="margin:0 0 10px;color:#5a5a5a;">Personas reales de Nova que no están en el evento. Ningún agente habló con ellas.</p>'
            f'<ul style="margin:0;padding-left:18px;">{rows}</ul></div></td></tr>')


MEET_LABEL = "Quiero quedar"


def _item_text(i: int, item: BriefItem, meeting: str = "", link: str = "") -> str:
    label = f" ({_label(item)})" if _label(item) else ""
    lines = [f"{i}. {item.display_name}{label} · encaje {item.score}/100"]
    if item.headline:
        lines.append(f"   {item.headline}")
    if getattr(item, "refer", ""):
        lines.append(f"   {item.refer}")
    if meeting:
        lines.append(f"   {meeting}")
    lines += [f"   - {w}" for w in item.why]
    topics = getattr(item, "topics", []) or []
    if topics:
        lines.append("   De qué hablar:")
        lines += [f"   - {t}" for t in topics]
    if item.first_question:
        lines.append(f"   Pregunta para empezar: {item.first_question}")
    if link:
        lines.append(f"   {MEET_LABEL}: {link}")
    return "\n".join(lines)


def render(brief: Brief, person: Person, intros=None) -> tuple[str, str, str]:
    """(subject, html, text) of the brief email for `person`. Everything in it comes from the brief (public
    fields), the person's own name and, for a double yes with a confirmed meeting, where and when (C9, #170).
    `intros` defaults to the platform store's."""
    spots = confirmed_spots(person.id, _store_intros() if intros is None else intros)
    meet = {it.person_id: meeting_line(it, spots.get(it.person_id, "")) for it in brief.items}
    n = len(brief.items)
    subject = (f"Tu brief: {n} persona{'s' if n != 1 else ''} con las que hablar" if n
               else "Tu brief del evento")
    name = _first_name(person)
    intro = ("Tu agente habló con otros asistentes. Estas son las personas con las que más te conviene hablar, "
             "por qué y cómo empezar." if n else "Tu agente no encontró a nadie con quien hablar esta vez.")
    link = app_link(RESULTS_PATH, person.id)
    items = "".join(_item_html(i, it, meet.get(it.person_id, ""), link) for i, it in enumerate(brief.items, 1))
    page = Template(TEMPLATE.read_text(encoding="utf-8")).safe_substitute(
        subject=_e(subject), preheader=_e(intro), event=_e(DEFAULT_EVENT.name), name=_e(name), intro=_e(intro),
        items=items, outside=_outside_html(brief.outside))
    text = [f"Hola {name}, este es tu brief ({DEFAULT_EVENT.name}).", "", intro, ""]
    text += [_item_text(i, it, meet.get(it.person_id, ""), link) + "\n" for i, it in enumerate(brief.items, 1)]
    if brief.outside:
        text += ["Fuera de la sala (personas reales de Nova, sin agente):"]
        text += [f"- {o.display_name}" + (f" · {o.headline}" if o.headline else "") + (f": {'; '.join(o.why)}" if o.why else "")
                 for o in brief.outside]
    return subject, page, "\n".join(text).strip() + "\n"


# ---------- Send ----------

def _mocked() -> bool:
    from app.platform import settings
    return bool(settings.mock_parts())


def skip_reason(person: Person) -> str:
    """Why nothing would be sent to `person` ("" when it would): only live attendees with an address, a key and
    no mocks. Simulated, seeded and Nova people never get an email."""
    if getattr(person, "source", "") != "live":
        return "not a live attendee"
    if not person.email:
        return "no address"
    if not os.getenv("RESEND_API_KEY", "").strip():
        return "no RESEND_API_KEY"
    return "mock parts" if _mocked() else ""


def deliver(kind: str, person: Person, render_fn) -> str | None:
    """Sends render_fn() -> (subject, html, text) to person.email through Resend; Resend's message id, or None when
    skipped or refused. Never raises; logs "<kind> email ..." with the person id only, never the address or body."""
    try:
        why = skip_reason(person)
        if why:
            logger.warning("%s email skipped for %s (%s)", kind, person.id, why)
            return None
        subject, body_html, body_text = render_fn()
        r = httpx.post(RESEND_URL, timeout=TIMEOUT_S,
                       headers={"Authorization": f"Bearer {os.getenv('RESEND_API_KEY', '').strip()}"},
                       json={"from": os.getenv("EMAIL_FROM", "").strip() or DEFAULT_FROM, "to": [person.email],
                             "subject": subject, "html": body_html, "text": body_text})
        if r.status_code >= 300:
            logger.warning("%s email for %s refused by Resend: HTTP %s", kind, person.id, r.status_code)
            return None
        rid = str((r.json() or {}).get("id") or "?")
        logger.warning("%s email sent for %s (resend id %s)", kind, person.id, rid)
        return rid
    except Exception as e:      # the message of an httpx error can carry the request: log the type only
        logger.warning("%s email for %s failed: %s", kind, getattr(person, "id", "?"), type(e).__name__)
        return None


def send(person: Person, brief: Brief) -> bool:
    """Sends the brief to person.email through Resend. False (and nothing sent) for anyone but a live attendee with
    an address, without RESEND_API_KEY or with mocks on; False on any error. Never raises; never logs the address
    or the body."""
    return deliver("brief", person, lambda: render(brief, person)) is not None


# ---------- Preview ----------

def example_intros(me: Person) -> list[dict]:
    """A double yes with a confirmed meeting (Part 4's Intro.meeting shape) for the preview's first person."""
    from datetime import datetime
    return [{"id": "intro-demo", "from_id": me.id, "to_id": "S901", "status": "accepted",
             "meeting": {"at": datetime.fromisoformat("2026-12-12T18:30:00+01:00"),
                         "place": "Mesa 3, junto al escenario", "status": "confirmed"}}]


def example() -> tuple[Brief, Person]:
    """A brief with synthetic people, for the preview. Nobody here is real."""
    from app.people.brief import build_brief
    me = Person(id="L-demo", source="live", display_name="Lucía Prueba", interests=["agentes de IA", "cofundador técnico"],
                offers=["producto B2B", "contactos con inversores"])
    others = [
        Person(id="S901", source="simulated", display_name="Marta Ejemplo", headline="CTO en una startup de logística",
               interests=["producto B2B"], offers=["agentes de IA en producción", "Python"]),
        Person(id="L902", source="live", display_name="Diego Inventado", headline="Ingeniero de ML, busca proyecto",
               interests=["contactos con inversores"], offers=["cofundador técnico a tiempo parcial"]),
        Person(id="H903", source="simulated", display_name="Nora Ficticia", headline="Diseñadora de producto",
               interests=["salud digital"], offers=["research con usuarios"]),
    ]
    def r(b: str, score: int, reasons: list[str], q: str) -> MatchResult:
        v = Verdict(a_id=me.id, b_id=b, value_for_a=score // 20, value_for_b=3, dealbreaker_hit=False,
                    evidence=[], first_question=q, reasons=reasons, outcome="yes" if score >= 50 else "no")
        return MatchResult(a_id=me.id, b_id=b, is_match=score >= 50, score=score, verdict=v, conversation_id=f"conv_{b}")
    results = [
        r("S901", 86, ["Ya tiene agentes en producción, justo lo que quieres aprender.",
                       "Busca a alguien de producto B2B como tú.", "Ambos estáis en Madrid esta semana."],
          "¿Qué fue lo más difícil de llevar vuestros agentes a producción?"),
        r("L902", 72, ["Busca un proyecto y podría ser el cofundador técnico que buscas."],
          "¿Cuántas horas a la semana podrías dedicar a un proyecto nuevo?"),
        r("H903", 31, ["Su foco es salud digital, lejos de lo que buscas."], "¿En qué estás trabajando ahora?"),
    ]
    outside = [{"person_id": "N-demo", "display_name": "A*** R.", "headline": "Partner en un fondo seed",
                "why": ["Invierte en herramientas B2B con IA"]}]
    return build_brief(me.id, results, [me, *others], outside), me


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Render the brief email with synthetic people.")
    ap.add_argument("--preview", metavar="OUT.html", required=True, help="where to write the HTML")
    args = ap.parse_args(argv)
    brief, me = example()
    subject, page, _ = render(brief, me, example_intros(me))
    out = Path(args.preview)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    print(f"{subject}\n-> {args.preview}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
