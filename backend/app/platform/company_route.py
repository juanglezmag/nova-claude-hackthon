"""Part 4. Company route at a job fair (#214, docs/company-agents/plan.md): match by company, then the company routes you.

A company has a hiring agent ("Karumi · Hiring") and team agents ("Karumi · Engineering"), each a stand of the event. A
candidate talks only to the hiring agent, one per company. When it fits, the hiring agent names the team it passes the
candidate to; the meeting is booked with that team agent (intros.book with a route).

Which stand is which comes only from the organiser's StandInfo (company and role), never from an agent's own text: a
stand owner edits that text, so it must not decide who fronts a company. A company with no "hiring" stand is fronted by
its stands without a role, as before routing existed. Team names are matched in the hiring agent's closing turn, in code.
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field

from app.contracts import Conversation
from app.platform.models import EventRecord
from app.platform.store import store

logger = logging.getLogger(__name__)
_SEP = r"\s*[·•|:\-–—]?\s*"


@dataclass
class Company:
    key: str
    fronts: list[str] = field(default_factory=list)    # hiring agents: the candidate talks to the first one
    teams: list[str] = field(default_factory=list)     # team agents: never in a candidate's conversations


def _name(pid: str) -> str:
    p = store.people.get(pid)
    return (p.display_name if p else "") or ""


def company_name(rec: EventRecord | None, pid: str, person=None) -> str:
    """The company a stand works for, as shown: the organiser's (StandInfo.company), else Person.extra.company from the
    dataset. Empty when neither. One rule for the server's grouping and the web's company cards (#309 r2)."""
    info = rec.stand_info.get(pid) if rec is not None else None
    c = info.company if info is not None and info.company else None
    if not c:
        p = person if person is not None else store.people.get(pid)
        c = (p.extra or {}).get("company") if p is not None else None
    return c.strip()[:80] if isinstance(c, str) else ""


def company_of(rec: EventRecord | None, pid: str) -> str:
    """The grouping key: company_name lower case. None set: the stand is its own company."""
    return company_name(rec, pid).lower() or pid


def front_of(rec: EventRecord | None, stand_id: str, has_card: set[str]) -> str | None:
    """The stand a candidate books for this stand's company: the same choice fronts_with_card makes for a run."""
    if rec is None or not rec.stands:
        return None
    key = company_of(rec, stand_id)
    for c in companies(rec, rec.stands):
        if c.key == key:
            return next((s for s in c.fronts if s in has_card), None) or next((t for t in c.teams if t in has_card), None)
    return None


def role_of(rec: EventRecord | None, pid: str) -> str:
    """The organiser's role for the stand: "hiring", "team" or "" (none set)."""
    info = rec.stand_info.get(pid) if rec is not None else None
    return info.role if info is not None else ""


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


def companies(rec: EventRecord | None, stand_ids: list[str]) -> list[Company]:
    """The stands grouped by the organiser's company, in the order given. Fronts: the "hiring" stands, or the stands
    without a role when the company has no hiring stand. Teams: the "team" stands."""
    groups: dict[str, list[str]] = {}
    for s in stand_ids:
        groups.setdefault(company_of(rec, s), []).append(s)
    out = []
    for key, group in groups.items():
        hiring = [s for s in group if role_of(rec, s) == "hiring"]
        fronts = hiring or [s for s in group if role_of(rec, s) == ""]
        out.append(Company(key, fronts=fronts, teams=[s for s in group if role_of(rec, s) == "team"]))
    return out


def fronts_with_card(rec: EventRecord | None, has_card: set[str]) -> list[str]:
    """Who the candidate talks to, one per company in the organiser's order: its first hiring agent with a card; if none
    has one, its first team agent with a card fronts the company (it talks and gets the meeting, no routing); if no
    agent of the company has a card, the company is skipped with a log. A company never vanishes in silence."""
    if rec is None or not rec.stands:
        return []
    out = []
    for c in companies(rec, rec.stands):
        front = next((s for s in c.fronts if s in has_card), None)
        if front is None and (front := next((t for t in c.teams if t in has_card), None)) is not None:
            logger.warning("fair %s: company %r has no hiring agent with a card; its team agent %s fronts it",
                           rec.event.id, c.key, front)
        if front is None:
            logger.warning("fair %s: company %r skipped, none of its agents has a card", rec.event.id, c.key)
            continue
        out.append(front)
    return out


def team_ids(rec: EventRecord | None) -> set[str]:
    """Every team agent of the event: they leave the candidates' conversations."""
    if rec is None or not rec.stands:
        return set()
    return {t for c in companies(rec, rec.stands) for t in c.teams}


def _named(text: str, teams: list[str]) -> list[tuple[int, str]]:
    """Every team a turn names, with where: by its whole name, or by the team part alone ("Engineering")."""
    hits = {}
    for t in teams:
        for make in (_full, _suffix):
            pat = make(_name(t))
            if pat and (m := pat.search(text)):
                hits[t] = min(hits.get(t, m.start()), m.start())
    return sorted((at, t) for t, at in hits.items())


def route(rec: EventRecord | None, front_id: str, conv: Conversation | None) -> str | None:
    """The team agent `front_id` routes to, when it is a company's hiring agent with teams; None keeps the meeting with
    it. Only the hiring agent's closing turn (its last one) decides: if it names exactly one team, that team. If it names
    none or several, the company's only team; with several teams, None. No text of the conversation leaves here."""
    if rec is None or not rec.stands or front_id not in rec.stands:
        return None
    comp = next((c for c in companies(rec, rec.stands) if front_id in c.fronts), None)
    if comp is None or not comp.teams:
        return None
    mine = [t.text for t in (conv.turns if conv else []) if t.speaker == front_id and isinstance(t.text, str)]
    named = _named(mine[-1], comp.teams) if mine else []
    if len(named) == 1:
        return named[0][1]
    return comp.teams[0] if len(comp.teams) == 1 else None
