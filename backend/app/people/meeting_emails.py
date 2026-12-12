"""Part 1. Meetings v2: the emails around a meeting (written from Part 2 at the team's request).

    send_reminder(intro, kind)  -> {key: Resend id}     "24h" or "1h" before a confirmed meeting, to both sides
    send_cancelled(intro, by)   -> {key: Resend id}     tells the side that did NOT cancel
    send_spot_offer(offer)      -> {key: Resend id}     a freed spot at a company, 15 minutes, to offer.candidate_id
    send_contacts(intro)        -> {key: Resend id}     after the meeting: each side gets the other's contact

Keys are the person id, or "recruiter" for the company side of a stand. A stand's address is `intro.recruiter_email`
(the work email its recruiter typed at sign-in); a person's is `Person.email`, live attendees only (`skip_reason`).
Every function never raises and sends only what it can: without an address, a key, or with mocks on, that side is
skipped and logged by person id (never an address or a body). Links carry no token: /meetings/{pid} and /spot/{id}.

Reads the intro, meeting and offer with getattr/dict access, so it works with the platform models or plain objects.

Preview without sending: python -m app.people.meeting_emails --preview DIR
"""
from __future__ import annotations

import argparse
import logging
from pathlib import Path

from app.contracts import DEFAULT_EVENT, Person
from app.people.brief_email import _e, _first_name, _when, app_link, button_html, clean_email, deliver, skip_reason

logger = logging.getLogger(__name__)

MEETINGS_PATH = "/meetings/{pid}"
SPOT_PATH = "/spot/{pid}"            # the offer id fills the slot; the page uses the token already in the browser
RECRUITER = "recruiter"
SPOT_MINUTES = 15
COMPANY_SEP = " · "


def _get(obj, key: str, default=None):
    v = obj.get(key) if isinstance(obj, dict) else getattr(obj, key, None)
    return default if v is None else v


def _plain(s) -> str:
    return " ".join(str(s or "").split())


# ---------- Sides of an intro ----------

class _Side:
    """One side of an intro: who it is, how it is emailed and what the other side may learn about it."""

    def __init__(self, key: str, pid: str, person, stand: bool, recruiter_email: str) -> None:
        self.key, self.pid, self.person, self.stand = key, pid, person, stand
        self.name = _plain(_get(person, "display_name", "")) or ("el stand" if stand else "la otra persona")
        email = ""
        if stand:
            try:
                email = clean_email(recruiter_email)
            except ValueError:
                email = ""
        elif person is not None and getattr(person, "source", "") == "live":
            email = _plain(_get(person, "email", ""))
        self.contact = email                      # what the other side is told, "" if none
        # The Person that `deliver` emails: a stand's is built from the recruiter's address.
        if stand:
            self.mail = Person(id=RECRUITER, source="live", display_name=self.name, email=email) if email else None
        else:
            self.mail = person

    def skip(self) -> str:
        return skip_reason(self.mail) if self.mail is not None else "no address"


def _is_stand(pid: str, person) -> bool:
    try:
        from app.matching.mediator import is_stand
        return bool(is_stand(pid))
    except Exception:
        return COMPANY_SEP in _plain(_get(person, "display_name", ""))


def _sides(intro) -> list[_Side]:
    """The two sides, in from/to order. At most one is the stand (the company side), keyed "recruiter"."""
    from app.platform.store import store
    ids = [str(_get(intro, "from_id", "")), str(_get(intro, "to_id", ""))]
    people = [store.people.get(i) for i in ids]
    stands = [_is_stand(i, p) for i, p in zip(ids, people)]
    if all(stands):
        stands = [False, False]                    # two stands: nobody to treat as a recruiter
    rec = _plain(_get(intro, "recruiter_email", ""))
    return [_Side(RECRUITER if s else i, i, p, s, rec) for i, p, s in zip(ids, people, stands)]


def _company(side: _Side) -> str:
    """The company of a stand as shown: company_route's name (organiser's StandInfo, else the dataset's), else the
    part before " · ". company_route.company_of is the lower-case grouping key (or the pid), so it is not shown."""
    try:
        from app.platform import company_route, events
        rec = events.record(events.event_of(side.pid))
        if rec is not None:
            c = _plain(company_route.company_name(rec, side.pid))
            if c:
                return c
    except Exception:
        pass
    head, sep, _ = side.name.partition(COMPANY_SEP)
    return head.strip() if sep else ""


def render_login_code(email: str, code: str, company: str) -> tuple[str, str, str]:
    who, digits = _plain(company) or "tu equipo", _plain(code)
    subject = f"Tu código para {who}: {digits}"
    text = f"Tu código para {who}: {digits}. Caduca en 10 minutos. Si no lo pediste, ignora este correo."
    body = (f'<p style="font-size:16px;margin:0 0 12px">Tu código para {_e(who)}:</p>'
            f'<p style="font-size:28px;font-weight:700;letter-spacing:4px;margin:0 0 12px">{_e(digits)}</p>'
            '<p style="font-size:14px;color:#666;margin:0">Caduca en 10 minutos. '
            'Si no lo pediste, ignora este correo.</p>')
    return subject, body, text


def send_login_code(email: str, code: str, company: str) -> str | None:
    """The 6-digit code that verifies a recruiter's work email, sent to that address. Returns the Resend id, or None
    (bad address, no key, mocks on). Never raises; the address and the code are never logged."""
    try:
        to = clean_email(email)
        who = _plain(company) or "tu equipo"
        person = Person(id=RECRUITER, source="live", display_name=who, email=to)
        return deliver("login code", person, lambda: render_login_code(to, code, who))
    except Exception as e:
        logger.warning("login code email failed: %s", type(e).__name__)
        return None


def _meeting_text(meeting) -> str:
    place, when = _plain(_get(meeting, "place", "")), _when(_get(meeting, "at"))
    return f"{place}, {when}" if place and when else (place or when)


# ---------- Rendering ----------

def _page(subject: str, heading: str, lead: str, box: list[str], note: str = "", button: tuple[str, str] | None = None,
          footer: str = "Te llega porque nos diste tu dirección; no la compartimos con nadie.") -> tuple[str, str, str]:
    """(subject, html, text) in the look of the match email: a heading, one line, a box of lines, an optional note
    and button."""
    box_html = "".join(f'<p style="margin:{0 if i == 0 else 4}px 0 0;{"font-weight:600;" if i == 0 else ""}">{_e(x)}</p>'
                       for i, x in enumerate(box))
    note_html = (f'<p style="margin:12px 0 0;padding:10px 12px;border-left:3px solid #1a1a1a;background:#f7f5f0;">'
                 f'{_e(note)}</p>') if note else ""
    btn = button_html(*button) if button else ""
    html_page = (
        '<!doctype html><html lang="es"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1"><meta name="color-scheme" content="light">'
        f'<title>{_e(subject)}</title></head>'
        '<body style="margin:0;padding:0;background:#f4f2ee;color:#1a1a1a;font-family:-apple-system,BlinkMacSystemFont,'
        "'Segoe UI',Roboto,Helvetica,Arial,sans-serif;\">"
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f4f2ee;">'
        '<tr><td align="center" style="padding:16px;">'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;">'
        '<tr><td style="padding:8px 4px 16px;">'
        f'<p style="margin:0 0 4px;font-size:13px;letter-spacing:.04em;text-transform:uppercase;color:#6b6b6b;">{_e(DEFAULT_EVENT.name)}</p>'
        f'<h1 style="margin:0 0 8px;font-size:24px;line-height:1.25;">{_e(heading)}</h1>'
        f'<p style="margin:0;font-size:16px;line-height:1.5;color:#3a3a3a;">{_e(lead)}</p></td></tr>'
        '<tr><td style="padding:0 0 12px;"><div style="background:#fff;border-radius:12px;padding:16px;font-size:15px;line-height:1.5;">'
        f'<div style="padding:12px;border-radius:8px;background:#e8f3ea;color:#1d4d2b;">{box_html}</div>'
        f'{note_html}{btn}</div></td></tr>'
        f'<tr><td style="padding:16px 4px 32px;font-size:13px;line-height:1.5;color:#6b6b6b;">{_e(footer)}</td></tr>'
        '</table></td></tr></table></body></html>')
    text = [heading, "", lead, ""] + box
    if note:
        text += ["", note]
    if button:
        text += ["", f"{button[0]}: {button[1]}"]
    return subject, html_page, "\n".join(text).strip() + "\n"


def _first_name_of(side: _Side) -> str:
    if side.stand:
        return "equipo"
    return _first_name(side.person) if side.person is not None else "hola"


def render_reminder(me: _Side, other: _Side, meeting, kind: str, question: str = "") -> tuple[str, str, str]:
    when_word = "en una hora" if kind == "1h" else "mañana"
    them = other.name
    box = [f"Quedada {when_word}", _meeting_text(meeting) or "Mira sitio y hora en la app.", f"Con {them}"]
    note = f"Para empezar: {question}" if question else ""
    link = app_link(MEETINGS_PATH, me.pid)
    return _page(f"Quedas {when_word} con {them}", f"Hola {_first_name_of(me)}, quedáis {when_word}",
                 "Un recordatorio de vuestra quedada.", box, note, ("Ver la quedada", link))


def render_cancelled(me: _Side, other: _Side, meeting) -> tuple[str, str, str]:
    them = other.name
    where = _meeting_text(meeting)
    box = ["Quedada cancelada"] + ([where] if where else []) + [f"Con {them}"]
    link = app_link(MEETINGS_PATH, me.pid)
    return _page(f"{them} ha cancelado la quedada", f"Hola {_first_name_of(me)}, se ha cancelado la quedada",
                 f"{them} ya no puede quedar.", box, "", ("Ver mis quedadas", link))


def render_spot_offer(person: Person, offer) -> tuple[str, str, str]:
    company = _plain(_get(offer, "company", "")) or "la empresa"
    where = _meeting_text(offer)
    box = [f"Hueco con {company}"] + ([where] if where else []) + [f"Tienes {SPOT_MINUTES} minutos para cogerlo."]
    link = app_link(SPOT_PATH, str(_get(offer, "id", "")))
    return _page(f"Se ha liberado un hueco con {company}", f"Hola {_first_name(person)}, se ha liberado un hueco",
                 f"Se ha liberado un hueco con {company} y eres el siguiente.", box,
                 f"Tienes {SPOT_MINUTES} minutos: después pasa a otra persona.", ("Elegir hora", link))


def render_contacts(me: _Side, other: _Side) -> tuple[str, str, str]:
    """`other`'s name and contact for `me`; never `me`'s own."""
    them = other.name
    company = _company(other) if other.stand else ""
    box = [f"Contacto de {them}"] + ([f"Empresa: {company}"] if company else [])
    if other.contact:
        box.append(f"Email: {other.contact}")
        note = "Escríbele cuando quieras: ya tenéis el sí de los dos."
    else:
        box.append("Su email de contacto no está disponible por ahora.")
        note = "Si quieres seguir en contacto, vuelve a la app."
    link = app_link(MEETINGS_PATH, me.pid)
    return _page(f"Gracias por quedar con {them}", f"Hola {_first_name_of(me)}, gracias por quedar",
                 f"Gracias por quedar con {them}. Aquí tienes cómo seguir en contacto.", box, note,
                 ("Ver mis quedadas", link))


# ---------- Senders ----------

def _send(kind: str, side: _Side, render_fn, sent: dict[str, str]) -> None:
    if side.mail is None:
        logger.warning("%s email skipped for %s (no address)", kind, side.key)
        return
    rid = deliver(kind, side.mail, render_fn)
    if rid:
        sent[side.key] = rid


def _meeting_of(intro):
    m = _get(intro, "meeting")
    return m if m is not None and _get(m, "at") is not None else None


def send_reminder(intro, kind: str) -> dict[str, str]:
    """The 24 h ("mañana") or 1 h ("en una hora") reminder to both sides of a confirmed meeting. Never raises."""
    sent: dict[str, str] = {}
    try:
        if kind not in ("24h", "1h"):
            return sent
        meeting = _meeting_of(intro)
        if meeting is None or _get(meeting, "status") != "confirmed":
            logger.warning("reminder email skipped for intro %s (no confirmed meeting)", _get(intro, "id"))
            return sent
        sides = _sides(intro)
        question = _plain(_get(intro, "first_question", ""))
        asker = str(_get(intro, "a_id", ""))
        for me, other in (sides, sides[::-1]):
            q = question if me.pid == asker else ""     # the first question is what a_id asks b_id
            _send("reminder", me, lambda me=me, other=other, q=q: render_reminder(me, other, meeting, kind, q), sent)
    except Exception as e:
        logger.warning("reminder email for intro %s failed: %s", _get(intro, "id"), type(e).__name__)
    return sent


def send_cancelled(intro, by: str) -> dict[str, str]:
    """Tells the side that did NOT cancel. `by` is the canceller's person id (or "recruiter"). Never raises."""
    sent: dict[str, str] = {}
    try:
        sides = _sides(intro)
        who = [s for s in sides if by in (s.pid, s.key)]
        if len(who) != 1:
            logger.warning("cancelled email skipped for intro %s (canceller not a side)", _get(intro, "id"))
            return sent
        other = who[0]
        me = sides[1] if other is sides[0] else sides[0]
        meeting = _get(intro, "meeting")
        _send("cancelled", me, lambda: render_cancelled(me, other, meeting), sent)
    except Exception as e:
        logger.warning("cancelled email for intro %s failed: %s", _get(intro, "id"), type(e).__name__)
    return sent


def send_spot_offer(offer) -> dict[str, str]:
    """"Se ha liberado un hueco con <company>" to offer.candidate_id, with 15 minutes to take it. Never raises."""
    sent: dict[str, str] = {}
    try:
        from app.platform.store import store
        pid = str(_get(offer, "candidate_id", ""))
        person = store.people.get(pid)
        if person is None:
            logger.warning("spot offer email skipped for %s (person not found)", pid)
            return sent
        rid = deliver("spot offer", person, lambda: render_spot_offer(person, offer))
        if rid:
            sent[pid] = rid
    except Exception as e:
        logger.warning("spot offer email failed: %s", type(e).__name__)
    return sent


def send_contacts(intro) -> dict[str, str]:
    """After the meeting: each side gets the other's name and contact email (the candidate also the company).
    A side without an address gets nothing, and the other is told its contact is not available. Never raises."""
    sent: dict[str, str] = {}
    try:
        sides = _sides(intro)
        for me, other in (sides, sides[::-1]):
            _send("contacts", me, lambda me=me, other=other: render_contacts(me, other), sent)
    except Exception as e:
        logger.warning("contacts email for intro %s failed: %s", _get(intro, "id"), type(e).__name__)
    return sent


# ---------- Preview ----------

def main(argv: list[str] | None = None) -> int:
    from types import SimpleNamespace as NS
    ap = argparse.ArgumentParser(description="Render the five meeting emails with fictional people.")
    ap.add_argument("--preview", metavar="DIR", required=True, help="folder to write the HTML files in")
    args = ap.parse_args(argv)
    cand = Person(id="L-demo", source="live", display_name="Lucía Prueba", email="lucia@example.com")
    stand = Person(id="S-demo", source="simulated", display_name="Acme Inventada · Hiring")
    meeting = NS(at="2026-12-12T18:30:00+01:00", place="Mesa 2, zona central", status="confirmed")
    me_c = _Side("L-demo", cand.id, cand, False, "")
    me_s = _Side(RECRUITER, stand.id, stand, True, "marta.ficticia@example.com")
    offer = NS(id="0123456789abcdef", company="Acme Inventada", at=meeting.at, place=meeting.place)
    out = Path(args.preview)
    out.mkdir(parents=True, exist_ok=True)
    files = {
        "reminder-24h": render_reminder(me_c, me_s, meeting, "24h", "¿Cuántas horas a la semana podrías dedicar?"),
        "cancelled": render_cancelled(me_c, me_s, meeting),
        "spot-offer": render_spot_offer(cand, offer),
        "contacts": render_contacts(me_c, me_s),
        "login-code": render_login_code("marta.ficticia@example.com", "123456", "Acme Inventada"),
    }
    for name, (subject, page, _) in files.items():
        (out / f"{name}.html").write_text(page, encoding="utf-8")
        print(f"{subject}\n-> {out / f'{name}.html'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
