"""J3 (#162). The page an assistant without MCP opens to join for its user: GET /a/<token> and POST /a/<token>.

Built for Instinct (lives in WhatsApp, drives a cloud browser) and any agent that can open a web page and fill a form.
Plain HTML, no JavaScript, one form whose fields are the ones of the MCP tool `submit_profile`, plus a textarea to
paste the JSON instead. The token in the URL is the profile's connector token (the MCP one): it can send the profile and
nothing else.

Everything posted is data written by a model we do not control: it goes through `clean_profile` / `parse_pasted_profile`
(the limits of `submit_profile`), is escaped whenever it is shown back, and is never sent to a model as instructions.
"""
from __future__ import annotations

import json
import logging
import re
import threading
from html import escape
from urllib.parse import parse_qs

from app.people.agent_paste import FIELDS, REQUIRED, PasteError, clean_profile, parse_pasted_profile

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


def _form(values: dict) -> str:
    parts = ["<form method=\"post\">"]
    for f in FIELDS:
        label, hint = _LABELS[f]
        req = " required" if f in REQUIRED else ""
        parts.append(f"<label for=\"{f}\">{escape(label)}</label><small id=\"{f}-hint\">{escape(hint)}</small>")
        if f in _MULTILINE:
            parts.append(f"<textarea id=\"{f}\" name=\"{f}\" rows=\"4\" aria-describedby=\"{f}-hint\"{req}>{_value(values, f)}</textarea>")
        else:
            parts.append(f"<input id=\"{f}\" name=\"{f}\" type=\"text\" value=\"{_value(values, f)}\" aria-describedby=\"{f}-hint\"{req}>")
    parts.append("<button type=\"submit\">Enviar perfil</button></form>")
    parts.append("<h2>Alternativa: pegar el JSON</h2>"
                 "<p>Si te resulta más fácil, pega aquí un objeto JSON con las mismas claves (display_name, headline, "
                 "summary, wants, offers, ask, style; wants, offers y ask son listas de textos) y envíalo. Si rellenas "
                 "este campo, se usa en lugar del formulario de arriba.</p>"
                 "<form method=\"post\"><label for=\"json\">Perfil en JSON (json)</label>"
                 f"<textarea id=\"json\" name=\"json\" rows=\"10\">{_value(values, 'json')}</textarea>"
                 "<button type=\"submit\">Enviar JSON</button></form>")
    return "".join(parts)


def _intro(has_profile: bool) -> str:
    again = ("<p><strong>Este usuario ya tiene perfil.</strong> Si lo envías otra vez, lo reemplaza.</p>"
             if has_profile else "")
    return ("<h1>Conecta a tu usuario al evento Nova</h1>"
            "<p>Esta página es para un asistente de IA que actúa por su usuario.</p>"
            "<ol>"
            "<li>Nova es un evento de networking en Madrid. Allí un agente representa a tu usuario y habla con los "
            "agentes de los demás asistentes para encontrar a quién debería conocer.</li>"
            "<li>Rellena el formulario con lo que sabes de tu usuario de verdad. No inventes.</li>"
            "<li>Públicos: display_name, headline, summary, wants y offers. Los verán otros asistentes y sus agentes.</li>"
            "<li>ask: solo se dice si otro agente lo pregunta. NADA secreto: ni contraseñas, ni salud, ni dinero, ni "
            "direcciones o teléfonos, ni datos de otras personas. Si dudas, déjalo fuera.</li>"
            "<li>Pulsa «Enviar perfil». Cuando veas «Perfil recibido», dile a tu usuario que ya está conectado.</li>"
            "</ol>" + again)


def form_page(has_profile: bool, prefill_name: str = "") -> str:
    return _page("Evento Nova: perfil para tu usuario", _intro(has_profile) + _form({"display_name": prefill_name}))


def error_page(missing: list[str], values: dict) -> str:
    items = "".join(f"<li>{escape(f)}: {escape(_LABELS[f][1])}</li>" for f in missing if f in _LABELS)
    body = ("<div class=\"err\" role=\"alert\"><h1>Faltan campos: el perfil no se ha enviado</h1>"
            f"<p>Completa estos campos y vuelve a enviar:</p><ul>{items}</ul></div>")
    return _page("Faltan campos", body + _intro(False) + _form(values))


def message_page(title: str, text: str) -> str:
    return _page(title, f"<h1>{escape(title)}</h1><p>{escape(text)}</p>")


def done_page() -> str:
    return message_page("Perfil recibido",
                        "Perfil recibido. Dile a tu usuario que ya está conectado al evento Nova: su agente empieza "
                        "ahora a hablar con los de los demás asistentes y verá el resultado en la web.")


__all__ = ["PasteError", "profile_from_form", "read_body", "form_page", "error_page", "done_page", "message_page",
           "remember_signup", "pending_signup", "forget_signup", "hide_agent_page_paths", "BodyTooLarge",
           "UnsupportedBody", "DEFAULT_CLIENT"]
