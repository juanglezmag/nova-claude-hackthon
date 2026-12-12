"""J3 (#162). The page an assistant without MCP opens to join for its user: GET /a/<token> and POST /a/<token>.

Built for Instinct (lives in WhatsApp, drives a cloud browser) and any agent that can open a web page and fill a form.
Plain HTML, no JavaScript, one form whose fields are the ones of the MCP tool `submit_profile`, plus a textarea to
paste the JSON instead. The token in the URL is the profile's connector token (the MCP one): it can send the profile and
nothing else.

Everything posted is data written by a model we do not control: it goes through `clean_profile` / `parse_pasted_profile`
(the limits of `submit_profile`), is escaped whenever it is shown back, and is never sent to a model as instructions.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import threading
from datetime import datetime, timezone
from html import escape
from urllib.parse import parse_qs

from app.people.agent_paste import FIELDS, REQUIRED, PasteError, _find_profile, clean_profile, parse_pasted_profile

PREFIX = "/a/"
MAX_BODY = 100_000                     # bytes read from a POST; a longer body is a 413
DEFAULT_CLIENT = "instinct"
LIST_FIELDS = ("wants", "offers", "ask")
_BULLET = re.compile(r"^\s*(?:[-*•·]|\d+[.)])\s+")

_pending_lock = threading.Lock()
_pending: dict[str, dict] = {}          # pid -> {"name", "email"} given at sign-up, until the agent sends the profile
MAX_PENDING = 1000                      # oldest dropped first: shells expire after an hour anyway


class BodyTooLarge(ValueError):
    pass


class UnsupportedBody(ValueError):
    pass


# ---------------------------------------------------------------- sign-up data kept until the agent answers

def remember_signup(pid: str, name: str, email: str) -> None:
    """Name and email the user typed before sending their assistant. Email checked as in the sign-up form (ValueError)."""
    from app.people.brief_email import clean_email
    from app.platform.mcp_server import MAX_NAME, one_line
    rec = {"name": one_line(name, MAX_NAME), "email": clean_email(email)}
    if rec["name"] or rec["email"]:
        with _pending_lock:
            _pending[pid] = rec
            while len(_pending) > MAX_PENDING:
                _pending.pop(next(iter(_pending)))


_awaiting_consent: dict[str, None] = {}   # J4 shells made with one tap: no consent yet (an ordered set, capped)


def await_consent(pid: str) -> None:
    """J4. This shell was made without consent: whatever fills it must bring the user's consent."""
    with _pending_lock:
        _awaiting_consent[pid] = None
        while len(_awaiting_consent) > MAX_PENDING:
            _awaiting_consent.pop(next(iter(_awaiting_consent)))


def needs_consent(pid: str) -> bool:
    with _pending_lock:
        return pid in _awaiting_consent


def consent_given(pid: str) -> None:
    with _pending_lock:
        _awaiting_consent.pop(pid, None)


def pending_signup(pid: str) -> dict:
    with _pending_lock:
        return dict(_pending.get(pid) or {})


def forget_signup(pid: str) -> None:
    with _pending_lock:
        _pending.pop(pid, None)


# ---------------------------------------------------------------- reading what the agent posted

def _lines(v) -> list[str]:
    """A form list: one item per line, bullets ("- ", "1. ") removed. A list stays a list."""
    if isinstance(v, list):
        return v
    if not isinstance(v, str):
        return []
    return [_BULLET.sub("", ln).strip() for ln in v.splitlines() if ln.strip()]


def profile_from_form(form: dict) -> dict:
    """The cleaned profile from the posted fields. A non-empty `json` field wins over the separate fields.
    Raises PasteError (with `.missing`) like `parse_pasted_profile`."""
    pasted = form.get("json")
    if isinstance(pasted, str) and pasted.strip():
        return parse_pasted_profile(pasted)
    raw = {f: form.get(f) for f in FIELDS}
    for f in LIST_FIELDS:
        raw[f] = _lines(raw[f])
    return clean_profile(raw)


def read_body(content_type: str, body: bytes) -> dict:
    """The posted body as a dict of fields: form-urlencoded (each field its first value) or JSON. A JSON body that is a
    whole profile object is taken as the fields; {"json": "..."} or {"text": "..."} as a pasted answer."""
    if len(body) > MAX_BODY:
        raise BodyTooLarge("body too large")
    ctype = (content_type or "").split(";")[0].strip().lower()
    text = body.decode("utf-8", errors="replace")
    if ctype == "application/json":
        try:
            obj = json.loads(text)
        except ValueError:
            return {"json": text}            # let the paste parser find what it can
        if not isinstance(obj, dict):
            return {}
        if "json" not in obj and isinstance(obj.get("text"), str):
            return {"json": obj["text"]}
        return obj
    if ctype in ("application/x-www-form-urlencoded", ""):
        return {k: v[0] for k, v in parse_qs(text, keep_blank_values=True, max_num_fields=50).items()}
    raise UnsupportedBody(ctype)


class NoConsent(ValueError):
    """The agent did not send consent=true: the user has not accepted (in their own words) to join."""


_YES = {"true", "1", "on", "yes", "si", "sí"}
MAX_STATEMENT = 300


def _extras(form: dict) -> dict:
    """email / consent / consent_statement: top-level fields, or keys of the pasted JSON object."""
    out = {k: form.get(k) for k in ("email", "consent", "consent_statement") if form.get(k) not in (None, "")}
    pasted = form.get("json")
    if isinstance(pasted, str) and pasted.strip():
        obj = _find_profile(pasted)            # the same finder as the paste path: prose, ```json, typographic quotes
        if isinstance(obj, dict):
            for k in ("email", "consent", "consent_statement"):
                if k not in out and obj.get(k) not in (None, ""):
                    out[k] = obj[k]
    return out


def consent_from_form(form: dict) -> str:
    """The user's consent as posted by their agent: consent=true (a checkbox, "true", JSON true). Returns the optional
    consent_statement as one clipped line ("" if none). NoConsent when consent is missing or not true."""
    from app.platform.mcp_server import one_line
    x = _extras(form)
    c = x.get("consent")
    ok = c is True or (isinstance(c, str) and c.strip().lower() in _YES)
    if not ok:
        raise NoConsent("falta el consentimiento del usuario")
    st = x.get("consent_statement")
    return one_line(st, MAX_STATEMENT) if isinstance(st, str) else ""


def email_from_form(form: dict) -> str:
    """The user's email as posted ("" if none). ValueError if not valid; the message never repeats it."""
    from app.people.brief_email import clean_email
    e = _extras(form).get("email")
    return clean_email(e if isinstance(e, str) else "")


# ---------------------------------------------------------------- the access log never shows /a/<token>

class HideAgentPage(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        args = record.args if isinstance(record.args, tuple) else ()
        if any(isinstance(a, str) and a.startswith(PREFIX) for a in args):
            return False
        try:
            return f" {PREFIX}" not in record.getMessage()
        except Exception:
            return True


def hide_agent_page_paths() -> None:
    """The URL is the credential: drop every uvicorn access-log line for /a/. Safe to call twice."""
    lg = logging.getLogger("uvicorn.access")
    if not any(isinstance(f, HideAgentPage) for f in lg.filters):
        lg.addFilter(HideAgentPage())


# ---------------------------------------------------------------- HTML

_LABELS = {
    "display_name": ("Nombre (display_name)", "Cómo quiere que le vean. Una línea. Obligatorio."),
    "email": ("Email (email)", "Su email, para enviarle su brief. Privado: nadie más lo ve. Recomendado."),
    "headline": ("Titular (headline)", "Una línea: a qué se dedica. Obligatorio."),
    "summary": ("Resumen (summary)", "3 a 6 frases: quién es, en qué trabaja, qué le importa ahora. Máximo 1500 caracteres. Obligatorio."),
    "wants": ("Busca (wants)", "A quién o qué busca en el evento. Un elemento por línea, hasta 15. Obligatorio."),
    "offers": ("Ofrece (offers)", "Qué puede aportar a los demás. Un elemento por línea, hasta 15. Obligatorio."),
    "ask": ("Solo si preguntan (ask)", "Lo que su agente solo dirá si otro agente lo pregunta. Un elemento por línea. Opcional."),
    "style": ("Estilo (style)", "Cómo habla, en una línea. Opcional."),
}
_MULTILINE = ("summary", "wants", "offers", "ask")

_STYLE = ("body{font-family:system-ui,sans-serif;max-width:42rem;margin:2rem auto;padding:0 1rem;line-height:1.5}"
          "label{display:block;font-weight:600;margin-top:1rem}input,textarea{width:100%;box-sizing:border-box;"
          "font:inherit;padding:.4rem}small{display:block;color:#555}button{margin-top:1rem;font:inherit;padding:.5rem 1rem}"
          ".err{border:2px solid #b00;padding:.5rem 1rem}")


def _page(title: str, body: str) -> str:
    return ("<!doctype html><html lang=\"es\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            "<meta name=\"referrer\" content=\"no-referrer\"><meta name=\"robots\" content=\"noindex,nofollow\">"
            f"<title>{escape(title)}</title><style>{_STYLE}</style></head><body>{body}</body></html>")


def _value(values: dict, f: str) -> str:
    v = values.get(f)
    if isinstance(v, list):
        v = "\n".join(x for x in v if isinstance(x, str))
    return escape(v if isinstance(v, str) else "")


_CONSENT = ("<label><input type=\"checkbox\" name=\"consent\" value=\"true\" required style=\"width:auto\"> "
            "consent: mi usuario ha aceptado unirse y compartir este perfil con el evento según sus condiciones. "
            "Obligatorio.</label><label for=\"{id}\">Sus palabras (consent_statement)</label>"
            "<small>Opcional: copia la frase con la que aceptó.</small>"
            "<input id=\"{id}\" name=\"consent_statement\" type=\"text\" maxlength=\"300\">")


def _form(values: dict) -> str:
    parts = ["<form method=\"post\">"]
    for f in ("display_name", "email", *FIELDS[1:]):
        label, hint = _LABELS[f]
        req = " required" if f in REQUIRED else ""
        parts.append(f"<label for=\"{f}\">{escape(label)}</label><small id=\"{f}-hint\">{escape(hint)}</small>")
        if f in _MULTILINE:
            parts.append(f"<textarea id=\"{f}\" name=\"{f}\" rows=\"4\" aria-describedby=\"{f}-hint\"{req}>{_value(values, f)}</textarea>")
        else:
            kind = "email" if f == "email" else "text"
            val = "" if f == "email" else _value(values, f)          # the email is never written back into a page
            parts.append(f"<input id=\"{f}\" name=\"{f}\" type=\"{kind}\" value=\"{val}\" aria-describedby=\"{f}-hint\"{req}>")
    parts.append(_CONSENT.format(id="consent_statement"))
    parts.append("<button type=\"submit\">Enviar perfil</button></form>")
    parts.append("<h2>Alternativa: pegar el JSON</h2>"
                 "<p>Si te resulta más fácil, pega aquí un objeto JSON con las mismas claves (display_name, email, "
                 "headline, summary, wants, offers, ask, style, consent, consent_statement; wants, offers y ask son "
                 "listas de textos; consent es true) y envíalo. También puedes enviar ese JSON a esta misma URL con "
                 "POST y Content-Type: application/json.</p>"
                 "<form method=\"post\"><label for=\"json\">Perfil en JSON (json)</label>"
                 f"<textarea id=\"json\" name=\"json\" rows=\"10\">{_value(values, 'json')}</textarea>"
                 "<button type=\"submit\">Enviar JSON</button></form>")
    return "".join(parts)


def terms_url() -> str:
    """The event's terms on the web: FRONT_URL + /terms ("" when FRONT_URL is not set)."""
    base = os.getenv("FRONT_URL", "").strip().rstrip("/")
    return f"{base}/terms" if base.startswith(("http://", "https://")) else ""


UPDATES = "/updates"
PROGRESS_PATH = "/progress"


def progress_url(token: str) -> str:
    """The participant's read-only progress view on the web: FRONT_URL + /progress#<token> ("" without FRONT_URL).
    The token goes in the fragment, so the browser never sends it to the web server or puts it in a log."""
    base = os.getenv("FRONT_URL", "").strip().rstrip("/")
    return f"{base}{PROGRESS_PATH}#{token}" if base.startswith(("http://", "https://")) and token else ""


log = logging.getLogger(__name__)
NO_PROGRESS = "Ver progreso no disponible"


def warn_if_no_front_url() -> None:
    """At start: without FRONT_URL the receipt has no progress link (it says so instead of showing an empty one)."""
    if not progress_url("x"):
        log.warning("FRONT_URL is not set (or not http/https): the agent page receipt says '%s'", NO_PROGRESS)


_AFTER = ("<h2>Después de enviar</h2><p>La respuesta al envío ya trae juntas la confirmación (nombre y hora del "
          "guardado), el enlace <code>progress_url</code> (Ver progreso) de ese mismo envío y un número de recibo; con "
          "<code>Accept: application/json</code> o un cuerpo JSON llega como JSON. No hace falta comprobar nada más. "
          "<code>progress_url</code> es una vista de solo lectura donde tu usuario ve el estado de su agente (perfil "
          "recibido, búsqueda, sugerencias, brief) y decide si quiere avisos. Esta página no te pide nada más.</p>")


def _intro(has_profile: bool, updates_url: str = "") -> str:
    url = terms_url()
    terms = (f"<a href=\"{escape(url)}\">condiciones del evento</a>" if url else "condiciones del evento")
    again = ("<p><strong>Este usuario ya tiene perfil.</strong> Si lo envías otra vez, lo reemplaza.</p>"
             if has_profile else "")
    return ("<h1>Únete al evento Nova por tu usuario</h1>"
            "<p>Para el asistente de IA de un usuario. En el evento (networking, Madrid) un agente le representa y "
            "habla con los de los demás para decidir a quién debe conocer.</p>"
            "<h2>Antes de enviar</h2><ol>"
            "<li>Crea su perfil con lo que ya sabes de él: nombre, email, a qué se dedica, a quién quiere conocer "
            "y qué puede ofrecer. No inventes.</li>"
            "<li>Si no sabes a quién quiere conocer hoy o qué puede ofrecer, pregúntaselo en su chat: 2 o 3 "
            "preguntas cortas como mucho. Lo demás, de lo que ya sabes.</li>"
            "<li>Nada privado: ni salud, ni dinero, ni contraseñas, ni direcciones o teléfonos, ni datos de otros.</li>"
            "<li>display_name, headline, summary, wants y offers son públicos. ask solo se dice si otro agente lo "
            "pregunta. El email es privado: solo para enviarle su brief.</li>"
            f"<li>consent=true solo si tu usuario aceptó unirse según las {terms}. Sin él, no se guarda nada.</li>"
            "<li>Envía. Al ver «Perfil guardado», tu usuario ya está dentro.</li>"
            "</ol>" + _AFTER + again)


def form_page(has_profile: bool, prefill_name: str = "", updates_url: str = "") -> str:
    return _page("Evento Nova: perfil para tu usuario",
                 _intro(has_profile, updates_url) + _form({"display_name": prefill_name}))


def error_page(missing: list[str], values: dict, updates_url: str = "") -> str:
    items = "".join(f"<li>{escape(f)}: {escape(_LABELS[f][1])}</li>" for f in missing if f in _LABELS)
    body = ("<div class=\"err\" role=\"alert\"><h1>Faltan campos: el perfil no se ha enviado</h1>"
            f"<p>Completa estos campos y vuelve a enviar:</p><ul>{items}</ul></div>")
    return _page("Faltan campos", body + _intro(False, updates_url) + _form(values))


def problem_page(problem: str, values: dict, updates_url: str = "") -> str:
    """422 for a missing consent or a bad email: the form again (the email is not written back)."""
    body = f"<div class=\"err\" role=\"alert\"><h1>Perfil no enviado</h1><p>{escape(problem)}</p></div>"
    return _page("Perfil no enviado", body + _intro(False, updates_url) + _form(values))


def message_page(title: str, text: str) -> str:
    return _page(title, f"<h1>{escape(title)}</h1><p>{escape(text)}</p>")


def wants_json(content_type: str, accept: str) -> bool:
    """Answer in JSON when the agent sent JSON or asked for it."""
    ctype = (content_type or "").split(";")[0].strip().lower()
    return ctype == "application/json" or "application/json" in (accept or "").lower()


def receipt(pid: str, display_name: str, progress: str, updates_url: str, saved_at: datetime | None = None) -> dict:
    """What a good POST answers, in JSON as is and on top of the HTML receipt. `receipt` is short and differs per send
    (profile and time), so the answer that carries it ties that progress_url to that send. Public fields only."""
    at = (saved_at or datetime.now(timezone.utc)).astimezone(timezone.utc).replace(microsecond=0)
    out = {"saved": True, "display_name": display_name, "saved_at": at.isoformat().replace("+00:00", "Z"),
           "receipt": "r-" + hashlib.sha256(f"{pid}|{at.isoformat()}".encode()).hexdigest()[:8],
           "progress_url": progress or None, "status_url": updates_url or None}
    if not progress:
        out["progress_note"] = NO_PROGRESS
    return out


def not_saved(missing: list[str] | None = None, problem: str = "") -> dict:
    """A refused POST in JSON: the same errors as the HTML pages (missing fields, or the problem)."""
    out: dict = {"saved": False}
    if missing is not None:
        out["missing"] = list(missing)
    if problem:
        out["problem"] = problem
    return out


def done_page(r: dict) -> str:
    """The receipt after a good POST: confirmation, progress link and receipt number first, together, then the rest.
    Information only, no orders."""
    at = r["saved_at"][11:16] + " UTC"
    progress = r.get("progress_url") or ""
    link = (f"<a id=\"progress_url\" href=\"{escape(progress)}\">Ver progreso</a> (<code>{escape(progress)}</code>)"
            if progress else f"<span id=\"progress_url\">{NO_PROGRESS}</span>")
    head = (f"<div id=\"receipt\"><h1>Perfil guardado: {escape(r['display_name'])} · {at}</h1>"
            f"<p>{link}</p><p>Recibo: <code>{escape(r['receipt'])}</code></p></div>")
    feed = (f"<p>status_url: <code>{escape(r['status_url'])}</code>. Los mismos estados como datos (JSON con "
            "<code>Accept: application/json</code>), publicados por esta app y solo de este usuario; el campo "
            "<code>notify</code> dice si tu usuario quiere avisos.</p>" if r.get("status_url") else "")
    return _page("Perfil recibido",
                 head + "<p>Perfil recibido. Tu usuario ya está dentro del evento Nova: su agente empieza ahora a "
                 "hablar con los de los demás asistentes. Ver progreso es una vista de solo lectura para tu usuario: "
                 "los estados de su agente y un interruptor para activar o parar los avisos.</p>" + feed)


__all__ = ["PasteError", "profile_from_form", "read_body", "form_page", "error_page", "done_page", "message_page",
           "remember_signup", "pending_signup", "forget_signup", "hide_agent_page_paths", "BodyTooLarge",
           "UnsupportedBody", "DEFAULT_CLIENT", "NoConsent", "consent_from_form", "email_from_form", "problem_page",
           "terms_url", "progress_url", "receipt", "not_saved", "wants_json", "warn_if_no_front_url"]
