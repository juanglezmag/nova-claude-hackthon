"""Part 4. Company route at a job fair (#214, docs/company-agents/plan.md): match by company, then the company routes you.

A company has a hiring agent ("Karumi · Hiring") and team agents ("Karumi · Engineering"), each a stand of the event. A
candidate talks only to the hiring agent, one per company. When it fits, the hiring agent names the team it passes the
candidate to; the meeting is booked with that team agent (intros.book with a route).

Which stand is which comes from the company agents' own profiles (docs/company-agents/company_agents.json): a hiring
agent's `offers` list its teams by their display name. A stand whose offers name another stand of its company fronts
that company; the company's other stands are its teams. A company whose stands name nobody has no teams: all its stands
front it and nobody is routed. Nothing here calls a model: names are matched in text.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.contracts import Conversation
from app.platform.models import EventRecord
from app.platform.store import store

REASON_MAX = 300
_SEP = r"\s*[·•|:\-–—]?\s*"


@dataclass
class Company:
    key: str
    fronts: list[str] = field(default_factory=list)    # hiring agents: the candidate talks to the first one
    teams: list[str] = field(default_factory=list)     # team agents: never in a candidate's conversations


def _name(pid: str) -> str:
    p = store.people.get(pid)
    return (p.display_name if p else "") or ""


def company_of(rec: EventRecord | None, pid: str) -> str:
    """The organiser's company for the stand, else Person.extra.company, else the lead of "Karumi · Hiring". A stand with
    none of these is its own company. Lower case, trimmed."""
    info = rec.stand_info.get(pid) if rec is not None else None
    if info is not None and info.company.strip():
        return info.company.strip().lower()
    p = store.people.get(pid)
    c = (p.extra or {}).get("company") if p else None
    if isinstance(c, str) and c.strip():
        return c.strip().lower()
    name = _name(pid)
    if "·" in name and name.split("·")[0].strip():
        return name.split("·")[0].strip().lower()
    return pid


def _full(name: str) -> re.Pattern | None:
    """The whole display name, any separator: "Karumi · Engineering", "Karumi - Engineering", "karumi engineering"."""
    parts = [p.strip() for p in name.split("·") if p.strip()]
    if not parts:
        return None
    return re.compile(r"(?<!\w)" + _SEP.join(re.escape(p) for p in parts) + r"(?!\w)", re.IGNORECASE)


def _suffix(name: str) -> re.Pattern | None:
    """The team part alone, as a word: "Engineering" for "Karumi · Engineering". None for a name without " · "."""
    if "·" not in name:
        return None
    tail = name.split("·")[-1].strip()
    return re.compile(r"(?<!\w)" + re.escape(tail) + r"(?!\w)", re.IGNORECASE) if tail else None


def _offers_text(pid: str) -> str:
    p = store.people.get(pid)
    return "\n".join(p.offers) if p else ""


def companies(rec: EventRecord | None, stand_ids: list[str]) -> list[Company]:
    """The stands grouped by company, in the order given, each split into fronts (hiring) and teams."""
    groups: dict[str, list[str]] = {}
    for s in stand_ids:
        groups.setdefault(company_of(rec, s), []).append(s)
    out = []
    for key, group in groups.items():
        fronts = []
        for s in group:
            text = _offers_text(s)
            if any(t != s and (pat := _full(_name(t))) and pat.search(text) for t in group):
                fronts.append(s)
        if not fronts:
            out.append(Company(key, fronts=list(group)))
        else:
            out.append(Company(key, fronts=fronts, teams=[s for s in group if s not in fronts]))
    return out


def team_ids(rec: EventRecord | None) -> set[str]:
    """Every team agent of the event: they leave the candidates' conversations."""
    if rec is None or not rec.stands:
        return set()
    return {t for c in companies(rec, rec.stands) for t in c.teams}


def _sentence(text: str, at: int) -> str:
    """The sentence of `text` around position `at`, one line, clipped."""
    start = max(text.rfind(m, 0, at) for m in (". ", "! ", "? ", "\n"))
    start = 0 if start < 0 else start + 1
    ends = [i for i in (text.find(m, at) for m in (". ", "! ", "? ", "\n")) if i >= 0]
    end = min(ends) + 1 if ends else len(text)
    s = " ".join(text[start:end].split())
    return s if len(s) <= REASON_MAX else s[: REASON_MAX - 1].rstrip() + "…"


def _named(text: str, teams: list[str]) -> tuple[str, int] | None:
    """The team a turn names, and where: the whole name first, then the team part alone; the earliest one wins."""
    for make in (_full, _suffix):
        hits = []
        for t in teams:
            pat = make(_name(t))
            if pat and (m := pat.search(text)):
                hits.append((m.start(), t))
        if hits:
            at, t = min(hits)
            return t, at
    return None


def route(rec: EventRecord | None, front_id: str, conv: Conversation | None) -> tuple[str, str] | None:
    """(team agent id, reason) when `front_id` is a company's hiring agent with teams; None keeps the meeting with it.
    The team is the one the hiring agent named in its latest turn that names one, the reason that sentence. If it named
    none and the company has a single team, that team (no reason). Several teams and no name: None."""
    if rec is None or not rec.stands or front_id not in rec.stands:
        return None
    comp = next((c for c in companies(rec, rec.stands) if front_id in c.fronts), None)
    if comp is None or not comp.teams:
        return None
    turns = [t.text for t in (conv.turns if conv else []) if t.speaker == front_id and isinstance(t.text, str)]
    for text in reversed(turns):
        if hit := _named(text, comp.teams):
            team, at = hit
            return team, _sentence(text, at)
    return (comp.teams[0], "") if len(comp.teams) == 1 else None
