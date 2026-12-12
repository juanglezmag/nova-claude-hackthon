"""Part 1. D9 (#55): the brief by email, sent through Resend's HTTP API at the end of a live attendee's run.

    render(brief, person) -> (subject, html, text)
    send(person, brief) -> bool          True only when Resend accepted the email. Never raises.

Env: RESEND_API_KEY (no key: nothing is sent), EMAIL_FROM (default Resend's test sender). With MOCK_LLM=1 or any
MOCK_PARTS group active nothing is sent either. The address and the body are never logged: only the person id and
Resend's message id.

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

import httpx

from app.contracts import DEFAULT_EVENT, Brief, BriefItem, MatchResult, OutsideItem, Person, Verdict

logger = logging.getLogger(__name__)

RESEND_URL = "https://api.resend.com/emails"
DEFAULT_FROM = "Brief <onboarding@resend.dev>"
TIMEOUT_S = 8.0
TEMPLATE = Path(__file__).parent / "templates" / "brief_email.html"
EXAMPLE_LABEL = "perfil de ejemplo"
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

def _e(s: str) -> str:
    return html.escape(s or "", quote=True)


def _first_name(person: Person) -> str:
    return (person.display_name or "").split(" ")[0] or "hola"


def _label(item: BriefItem) -> str:
    return EXAMPLE_LABEL if item.source == "simulated" else ""


def _item_html(i: int, item: BriefItem) -> str:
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
            f'<ul style="margin:10px 0 0;padding-left:18px;">{why}</ul>{talk_block}{question}</div></td></tr>')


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


def _item_text(i: int, item: BriefItem) -> str:
    label = f" ({_label(item)})" if _label(item) else ""
    lines = [f"{i}. {item.display_name}{label} · encaje {item.score}/100"]
    if item.headline:
        lines.append(f"   {item.headline}")
    lines += [f"   - {w}" for w in item.why]
    topics = getattr(item, "topics", []) or []
    if topics:
        lines.append("   De qué hablar:")
        lines += [f"   - {t}" for t in topics]
    if item.first_question:
        lines.append(f"   Pregunta para empezar: {item.first_question}")
    return "\n".join(lines)


def render(brief: Brief, person: Person) -> tuple[str, str, str]:
    """(subject, html, text) of the brief email for `person`. Everything in it comes from the brief (public
    fields) and the person's own name."""
    n = len(brief.items)
    subject = (f"Tu brief: {n} persona{'s' if n != 1 else ''} con las que hablar" if n
               else "Tu brief del evento")
    name = _first_name(person)
    intro = ("Tu agente habló con otros asistentes. Estas son las personas con las que más te conviene hablar, "
             "por qué y cómo empezar." if n else "Tu agente no encontró a nadie con quien hablar esta vez.")
    items = "".join(_item_html(i, it) for i, it in enumerate(brief.items, 1))
    page = Template(TEMPLATE.read_text(encoding="utf-8")).safe_substitute(
        subject=_e(subject), preheader=_e(intro), event=_e(DEFAULT_EVENT.name), name=_e(name), intro=_e(intro),
        items=items, outside=_outside_html(brief.outside))
    text = [f"Hola {name}, este es tu brief ({DEFAULT_EVENT.name}).", "", intro, ""]
    text += [_item_text(i, it) + "\n" for i, it in enumerate(brief.items, 1)]
    if brief.outside:
        text += ["Fuera de la sala (personas reales de Nova, sin agente):"]
        text += [f"- {o.display_name}" + (f" · {o.headline}" if o.headline else "") + (f": {'; '.join(o.why)}" if o.why else "")
                 for o in brief.outside]
    return subject, page, "\n".join(text).strip() + "\n"


# ---------- Send ----------

def _mocked() -> bool:
    from app.platform import settings
    return bool(settings.mock_parts())


def send(person: Person, brief: Brief) -> bool:
    """Sends the brief to person.email through Resend. False (and nothing sent) without an address, without
    RESEND_API_KEY or with mocks on; False on any error. Never raises; never logs the address or the body."""
    try:
        key = os.getenv("RESEND_API_KEY", "").strip()
        if not person.email or not key or _mocked():
            logger.warning("brief email skipped for %s (%s)", person.id,
                        "no address" if not person.email else "no RESEND_API_KEY" if not key else "mock parts")
            return False
        subject, body_html, body_text = render(brief, person)
        r = httpx.post(RESEND_URL, timeout=TIMEOUT_S, headers={"Authorization": f"Bearer {key}"},
                       json={"from": os.getenv("EMAIL_FROM", "").strip() or DEFAULT_FROM, "to": [person.email],
                             "subject": subject, "html": body_html, "text": body_text})
        if r.status_code >= 300:
            logger.warning("brief email for %s refused by Resend: HTTP %s", person.id, r.status_code)
            return False
        logger.warning("brief email sent for %s (resend id %s)", person.id, (r.json() or {}).get("id", "?"))
        return True
    except Exception as e:      # the message of an httpx error can carry the request: log the type only
        logger.warning("brief email for %s failed: %s", getattr(person, "id", "?"), type(e).__name__)
        return False


# ---------- Preview ----------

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
    subject, page, _ = render(brief, me)
    out = Path(args.preview)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    print(f"{subject}\n-> {args.preview}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
