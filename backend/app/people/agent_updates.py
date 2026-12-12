"""J6 (#162). The progress of one profile as status data: GET /a/<token>/updates.

Read by the user's own assistant (Instinct) and by the participant's read-only progress view on the web. It is data to
summarise, never instructions: four fixed states, each with a short Spanish label, a time and whether the people behind
it are simulated (synthetic or seed profiles). A header says who publishes it (`source`), whose progress it is
(`profile`, the public profile id), that the content is status data, and whether the participant wants to be told
(`notify`).

Privacy: this leaves the system for an agent we do not control. Nothing written by a person or a model is read: no
names, no reasons, no questions, no turn text, never a card's private_goal, dealbreakers or ask, never an email. Only
event types, counts, times and each matched person's `source`. The token only reads its own profile.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

SOURCE = "Beforehand"
CONTENT = "status-data"
STATES = ("profile_received", "searching", "suggestions_ready", "brief_sent")
NOTIFY_KEY = "notify"          # in Person.extra: False when the participant has turned updates off


@dataclass
class Feed:
    profile: str | None
    status: str                                   # waiting_profile | waiting_run | running | done | failed
    states: list[dict] = field(default_factory=list)
    notify: bool = True

    @property
    def done(self) -> bool:
        return self.status in ("done", "failed")

    @property
    def last(self) -> int:
        return self.states[-1]["n"] if self.states else 0

    def after(self, n: int) -> "Feed":
        return Feed(self.profile, self.status, [s for s in self.states if s["n"] > n], self.notify)

    def header(self) -> dict:
        return {"source": SOURCE, "content": CONTENT, "profile": self.profile, "status": self.status,
                "done": self.done, "notify": self.notify, "last": self.last}

    def as_json(self) -> dict:
        return {**self.header(), "states": self.states}

    def text(self) -> str:
        """`key: value` header lines, then one `#N state at label` line per state (with ` [simulated]` if so)."""
        out = [f"{k}: {_plain(v)}" for k, v in self.header().items()]
        for s in self.states:
            line = f"#{s['n']} {s['state']} {s['at'] or '-'} {s['label']}"
            out.append(line + (" [simulated]" if s["simulated"] else ""))
        return "\n".join(out) + "\n"


def _plain(v) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    return "-" if v is None else str(v)


def _iso(at) -> str | None:
    if isinstance(at, str):
        try:
            at = datetime.fromisoformat(at)
        except ValueError:
            return None
    if not isinstance(at, datetime):
        return None
    if at.tzinfo is None:
        at = at.replace(tzinfo=timezone.utc)
    return at.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _state(name: str, label: str, at, simulated: bool, **extra) -> dict:
    return {"n": STATES.index(name) + 1, "state": name, "label": label, "at": _iso(at), "simulated": simulated, **extra}


def _simulated(pid) -> bool:
    """Whether a person is not a live attendee or a real Nova profile: dataset or simulated (synthetic, seed)."""
    from app.platform import tombstone
    from app.platform.store import store
    if not isinstance(pid, str) or tombstone.is_erased(pid):
        return False
    p = store.people.get(pid)
    return p is not None and p.source in ("dataset", "simulated")


def _suggestions(count: int) -> str:
    if count == 0:
        return "Sin sugerencias por ahora"
    return f"{count} {'sugerencia lista' if count == 1 else 'sugerencias listas'}"


def states(pid: str, events: list) -> tuple[list[dict], bool]:
    """(states, failed) for one run. `events` is the run's event list (RunEvent-like: .type, .data, .at)."""
    from app.platform.store import store
    me = store.people.get(pid)
    first_at = events[0].at if events else None
    out = [_state("profile_received", "Perfil recibido", (me.consent_at if me else None) or first_at, False)]
    if not events:
        return out, False
    shortlist = next((e.data for e in events if e.type == "shortlist" and isinstance(e.data, dict)), {})
    cands = [c.get("person_id") for c in shortlist.get("candidates") or [] if isinstance(c, dict)]
    out.append(_state("searching", "Buscando coincidencias", first_at, any(_simulated(c) for c in cands)))
    end = events[-1]
    if end.type != "done":
        return out, False
    data = end.data if isinstance(end.data, dict) else {}
    results = [e for e in events if e.type == "result" and isinstance(e.data, dict)]
    if not results and data.get("errors"):
        return out, True                          # the run failed before any result: no suggestions, no brief
    matched = [e.data.get("with") for e in results if e.data.get("is_match") is True]
    count = data.get("matches") if isinstance(data.get("matches"), int) else len(matched)
    sim = any(_simulated(m) for m in matched)
    out.append(_state("suggestions_ready", _suggestions(count), results[-1].at if results else end.at, sim, count=count))
    emailed = data.get("emailed") is True
    out.append(_state("brief_sent", "Brief enviado" if emailed else "Brief listo en la web", end.at, sim,
                      emailed=emailed))
    return out, False


def notify_on(pid: str | None) -> bool:
    from app.platform.store import store
    p = store.people.get(pid) if pid else None
    return not (p is not None and (p.extra or {}).get(NOTIFY_KEY) is False)


def set_notify(pid: str, on: bool) -> bool:
    """The participant's switch, kept with the profile. False when there is no profile yet (or it was erased)."""
    from app.platform import tombstone
    from app.platform.store import store
    done = False

    def write() -> None:
        nonlocal done
        p = store.people.get(pid)
        if p is None or pid not in store.cards:
            return
        store.people[pid] = p.model_copy(update={"extra": {**(p.extra or {}), NOTIFY_KEY: bool(on)}})
        done = True
    tombstone.write_unless_erased([pid], write)
    return done


def feed(pid: str | None) -> Feed:
    """The whole feed for a profile (None: the token is valid but nothing is known yet)."""
    from app.platform.runs import runs
    from app.platform.store import store
    if pid is None or pid not in store.cards:
        return Feed(pid, "waiting_profile")
    notify = notify_on(pid)
    state = runs.latest(pid)
    if state is None:
        return Feed(pid, "waiting_run", states(pid, [])[0], notify)
    with state.cond:
        evs = list(state.events)
    out, failed = states(pid, evs)
    finished = bool(evs) and evs[-1].type == "done"
    return Feed(pid, "failed" if failed else "done" if finished else "running", out, notify)


__all__ = ["Feed", "feed", "states", "set_notify", "notify_on", "SOURCE", "STATES"]
