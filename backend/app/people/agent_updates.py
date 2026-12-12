"""J6 (#162). What the user's own assistant (Instinct) tells them while their agent works: GET /a/<token>/updates.

Instinct cannot be written to; it only speaks while it works on something its user asked for. So the agent page asks it
to poll this feed during the run and pass every new line to the user in their chat. Each line is a short Spanish
sentence made from one event of the profile's latest run, numbered with that event's position (+1; #1 is "profile
received"), so the numbers only grow, gaps are allowed and a reader resumes with ?after=N.

Privacy: this text leaves the system for an agent we do not control. Only public fields are read, by name: the other
person's display_name and headline, a match's score, its first reason and the first question the user can ask. Never a card's private_goal,
dealbreakers or ask, never a verdict's evidence, never an email, never a turn's text. Every value is one clipped line.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from datetime import datetime

MAX_NAME = 80
MAX_HEADLINE = 120
MAX_TEXT = 220
DONE_MARK = "[fin]"            # the agent page tells the assistant to stop polling when a line carries it

WAITING_PROFILE = "Esperando a que envíes tu perfil."
WAITING_RUN = "Tu agente aún no ha empezado. Vuelve a mirar en unos segundos."
NOTHING_NEW = "Sin novedades todavía."


@dataclass
class Feed:
    status: str                                   # waiting_profile | waiting_run | running | done
    lines: list[tuple[int, str]] = field(default_factory=list)
    note: str = ""                                # an unnumbered line while there is nothing numbered to say

    @property
    def done(self) -> bool:
        return self.status == "done"

    def after(self, n: int) -> "Feed":
        return Feed(self.status, [(i, t) for i, t in self.lines if i > n], self.note)

    @property
    def last(self) -> int:
        return self.lines[-1][0] if self.lines else 0

    def text(self) -> str:
        """One `#N sentence` per line; with nothing new, one unnumbered line saying so."""
        out = [f"#{i} {t}" for i, t in self.lines]
        if not out:
            out.append(self.note or (f"Sin novedades: el run ha terminado. {DONE_MARK}" if self.done else NOTHING_NEW))
        return "\n".join(out) + "\n"

    def as_json(self) -> dict:
        return {"status": self.status, "done": self.done, "last": self.last, "note": self.note,
                "lines": [{"n": i, "text": t} for i, t in self.lines]}


def _one(v, limit: int) -> str:
    from app.platform.mcp_server import one_line
    return one_line(v, limit)


def _who(pid) -> tuple[str, str] | None:
    """(name, headline) of another attendee, public fields only. None when gone or deleted."""
    from app.platform import tombstone
    from app.platform.store import store
    if not isinstance(pid, str) or tombstone.is_erased(pid):
        return None
    p = store.people.get(pid)
    if p is None:
        return None
    return _one(p.display_name, MAX_NAME) or "alguien", _one(p.headline, MAX_HEADLINE)


def _named(pid) -> str:
    w = _who(pid)
    if w is None:
        return ""
    return f"{w[0]} ({w[1]})" if w[1] else w[0]


def _event_name(pid: str) -> str:
    from app.platform import events
    try:
        rec = events.record(events.event_of(pid))
        return _one(rec.event.name, MAX_NAME) if rec else ""
    except Exception:
        return ""


def _brief_url(pid: str) -> str:
    from app.people.brief_email import RESULTS_PATH, app_link
    return app_link(RESULTS_PATH, pid)


def _shortlist(data: dict) -> str:
    names = [n for n in (_named(c.get("person_id")) for c in data.get("candidates") or [] if isinstance(c, dict)) if n]
    if not names:
        return "Tu agente no ha encontrado a nadie con quien hablar en el evento por ahora."
    s = f"Tu agente ha elegido a {len(names)} {'persona' if len(names) == 1 else 'personas'} para hablar: {'; '.join(names)}."
    outside = [o for o in data.get("outside") or [] if isinstance(o, dict)]
    if outside:
        s += f" Y ha encontrado {len(outside)} {'perfil' if len(outside) == 1 else 'perfiles'} en Nova fuera del evento."
    return s


# "Alma could ask Marta:", "Marta could then ask Irene:", "Lucía podría preguntarle a Marta:": who asks whom.
_ASKS = re.compile(r"([^:.?!¿]{1,80}?)\s+(?:could|can|might|should)\s+(?:then\s+|also\s+|first\s+)?ask\s+([^:]{1,80}?)\s*:"
                   r"|([^:.?!¿]{1,80}?)\s+(?:podría|puede|debería)\s+(?:luego\s+|también\s+)?preguntar(?:le)?(?:\s+a)?\s+"
                   r"([^:]{1,80}?)\s*:", re.IGNORECASE)
_QUESTION = re.compile(r"¿[^?¿]{2,}\?|[^?¿.!:]{2,}\?")


def _names_in(text: str, name: str) -> bool:
    """Whether `text` (a short "Alma" or "Marta Salvador") names this person: a word of 3+ letters of their name."""
    words = {w for w in re.findall(r"\w+", name.lower()) if len(w) >= 3}
    return any(w in words for w in re.findall(r"\w+", text.lower()))


def _first_question(raw, me: str, other: str) -> str:
    """The judge's first_question as one question the user asks: `¿...?`, or "" when there is none on the user's side.
    "<X> could ask <Y>:" prefixes go; a part where the other person asks the user is skipped; of several, the first."""
    text = _one(raw, 2 * MAX_TEXT)
    marks = list(_ASKS.finditer(text))
    parts: list[tuple[str, str]] = [(text[:marks[0].start()] if marks else text, "me")]   # unprefixed: the user's
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        asker, target = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
        me_a, ot_a = _names_in(asker, me), _names_in(asker, other)
        me_t, ot_t = _names_in(target, me), _names_in(target, other)
        side = ("me" if (me_a and not ot_a) or (ot_t and not me_t) else
                "other" if (ot_a and not me_a) or (me_t and not ot_t) else "unclear")
        parts.append((text[m.end():end], side))
    for body, side in parts:
        if side != "me":
            continue
        q = _QUESTION.search(body)
        if q:
            q = q.group(0).strip()
            return _one(q if q.startswith("¿") else "¿" + q[0].lower() + q[1:], MAX_TEXT)
    return ""


def _result(data: dict, me: str) -> str:
    who = _who(data.get("with"))
    if who is None:
        return ""
    match = data.get("is_match") is True
    score = data.get("score")
    score = f" ({score}/100)" if isinstance(score, int) and not isinstance(score, bool) else ""
    v = data.get("verdict") if isinstance(data.get("verdict"), dict) else {}
    reasons = v.get("reasons") if isinstance(v.get("reasons"), list) else []
    reason = _one(reasons[0], MAX_TEXT) if reasons else ""
    s = f"{who[0]}: {'buen encaje' if match else 'esta vez no'}{score}."
    if reason:
        s += f" Por qué: {reason.rstrip('.')}."
    question = _first_question(v.get("first_question"), me, who[0]) if match else ""
    if question:
        s += f" Pregúntale: {question}"
    return s


_STAGES = {"converse": "la conversación", "judge": "la valoración", "decide": "la decisión"}


def _error(data: dict) -> str:
    stage = data.get("stage")
    if "with" in data:
        name = _who(data.get("with"))
        if name is None:
            return ""
        what = _STAGES.get(stage, "la conversación")
        late = "timed out" in str(data.get("message", ""))
        return f"{name[0]}: {what} {'no ha terminado a tiempo' if late else 'ha fallado'}; tu agente sigue con los demás."
    if stage == "nova":
        return "No hemos podido buscar en Nova; tu agente sigue con los asistentes del evento."
    return "Tu agente ha tenido un problema y no ha podido terminar. Prueba a enviar tu perfil otra vez en unos minutos."


def _done(pid: str, data: dict, any_result: bool) -> str:
    matches = data.get("matches") if isinstance(data.get("matches"), int) else 0
    if not any_result and data.get("errors"):
        return f"Tu agente ha terminado sin brief: algo ha fallado. Prueba otra vez en unos minutos. {DONE_MARK}"
    s = f"Tu brief está listo: {matches} {'persona' if matches == 1 else 'personas'}. Míralo en {_brief_url(pid)}"
    if data.get("emailed") is True:
        s += " Te lo hemos enviado también por correo."
    return f"{s} {DONE_MARK}"


TOGETHER_S = 3.0          # conversations that start within this many seconds of the first one share one line


def _ts(ev) -> float | None:
    at = getattr(ev, "at", None)
    if isinstance(at, str):
        try:
            at = datetime.fromisoformat(at)
        except ValueError:
            return None
    return at.timestamp() if isinstance(at, datetime) else None


def _talking(names: list[str]) -> str:
    """"Hablando con Ana Ruiz..." or "Hablando con 5 a la vez: Alma, Irene, Lucía, Julián y Marta." (first names, the
    full name when two share one)."""
    if len(names) == 1:
        return f"Hablando con {names[0]}..."
    firsts = [n.split(" ")[0] for n in names]
    shown = [f if firsts.count(f) == 1 else n for f, n in zip(firsts, names)]
    return f"Hablando con {len(names)} a la vez: {', '.join(shown[:-1])} y {shown[-1]}."


def lines(pid: str, events: list, now: float | None = None) -> list[tuple[int, str]]:
    """The feed of one run: (number, sentence). `events` is the run's event list (RunEvent-like: .type, .data, .at).
    Conversations that start together (within TOGETHER_S) are one line, numbered at the first of them. While such a
    group may still grow, it and every line after it are held back, so a line never changes once it has been read."""
    from app.platform.store import store
    now = time.time() if now is None else now
    name = _event_name(pid)
    me = store.people.get(pid)
    me_name = me.display_name if me is not None else ""
    out = [(1, f"Perfil recibido. Estás dentro del evento {name}." if name else "Perfil recibido. Estás dentro del evento.")]
    talking: set[str] = set()
    group: dict | None = None                     # {"n": line number, "at": first start, "names": [...]}
    any_result = False
    finished = bool(events) and events[-1].type == "done"

    def close() -> None:
        nonlocal group
        if group and group["names"]:
            out.append((group["n"], _talking(group["names"])))
        group = None

    for seq, ev in enumerate(events, 1):
        at = _ts(ev)
        if group and (at is None or group["at"] is None or at > group["at"] + TOGETHER_S):
            close()                               # this event comes after the window: the group can no longer grow
        data = ev.data if isinstance(ev.data, dict) else {}
        t = ""
        if ev.type == "shortlist":
            t = _shortlist(data)
        elif ev.type == "turn":
            cid = data.get("with")
            if isinstance(cid, str) and cid not in talking:
                talking.add(cid)
                who = _who(cid)
                if who is not None:
                    if group is None:
                        group = {"n": seq + 1, "at": at, "names": []}
                    group["names"].append(who[0])
        elif ev.type == "result":
            t = _result(data, me_name)
            any_result = any_result or bool(t)
        elif ev.type == "error":
            t = _error(data)
        elif ev.type == "done":
            t = _done(pid, data, any_result)
        if t:
            out.append((seq + 1, t))
    if group:
        if finished or group["at"] is None or now > group["at"] + TOGETHER_S:
            close()
        else:                                     # still open: hold it and everything numbered after it
            out = [x for x in out if x[0] < group["n"]]
    return sorted(out)


def feed(pid: str | None) -> Feed:
    """The whole feed for a profile (None: the token is valid but nothing is known yet)."""
    from app.platform.runs import runs
    from app.platform.store import store
    if pid is None or pid not in store.cards:
        return Feed("waiting_profile", note=WAITING_PROFILE)
    state = runs.latest(pid)
    if state is None:
        return Feed("waiting_run", lines(pid, []), note=WAITING_RUN)
    with state.cond:
        evs = list(state.events)
    out = lines(pid, evs)
    finished = bool(evs) and evs[-1].type == "done"
    return Feed("done" if finished else "running", out)


__all__ = ["Feed", "feed", "lines", "DONE_MARK", "WAITING_PROFILE"]
