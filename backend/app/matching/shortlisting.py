"""Shortlist: who should one person meet first. Hard exclusions in code, one Haiku call to rank, a word-overlap fallback."""
from __future__ import annotations

import logging
import math
import re
from pathlib import Path

from pydantic import BaseModel

from app.contracts import AgentCard, Candidate
from app.interview.card import normalize
from app.matching import claude_client, leak, vault

log = logging.getLogger(__name__)

PROMPT_PATH = Path(__file__).parent / "prompts" / "shortlist.v1.md"
GENERIC_WHY = "Shared professional interests"
MAX_RECRUITERS = 2
_STOP = {"the", "and", "for", "with", "that", "this", "from", "into", "con", "los", "las", "una", "uno", "para", "por", "del", "que"}


class Pick(BaseModel):
    person_id: str
    score: float
    why: str


class Picks(BaseModel):
    picks: list[Pick]


def _system_prompt() -> str:
    lines = PROMPT_PATH.read_text(encoding="utf-8").splitlines()
    return "\n".join(lines[1:]).strip() if lines and lines[0].startswith("#") else "\n".join(lines)  # drop the version header


def _contains(haystack: str, needles: list[str]) -> bool:
    """Any non-empty normalized needle is a substring of the normalized haystack (fail-safe: over-excludes)."""
    h = normalize(haystack)
    return any(n and n in h for n in (normalize(x) for x in needles))


def hard_excluded(me_id: str, other_id: str) -> bool:
    """True if the two share an employer, or either side's do_not_tell appears in the other's public text. Vault data only."""
    me, other = vault.get(me_id), vault.get(other_id)
    if me is None or other is None:
        return False
    if set(me.employer_ids) & set(other.employer_ids):
        return True
    return _contains(other.public_text, me.do_not_tell) or _contains(me.public_text, other.do_not_tell)


def _excluded(me: AgentCard, other: AgentCard) -> bool:
    if hard_excluded(me.person_id, other.person_id):
        return True
    # A side with no vault entry (live sign-up) has only its card: check the other's do_not_tell against its summary.
    me_e, other_e = vault.get(me.person_id), vault.get(other.person_id)
    if me_e is None and other_e is not None and _contains(me.summary, other_e.do_not_tell):
        return True
    if other_e is None and me_e is not None and _contains(other.summary, me_e.do_not_tell):
        return True
    return False


def _is_recruiter(pid: str) -> bool:
    e = vault.get(pid)
    return pid in vault.RECRUITERS or bool(e and e.is_recruiter)


def _cap(cands: list[Candidate], k: int) -> list[Candidate]:
    out: list[Candidate] = []
    recruiters = 0
    for c in cands:
        if len(out) >= k:
            break
        if _is_recruiter(c.person_id):
            if recruiters >= MAX_RECRUITERS:
                continue
            recruiters += 1
        out.append(c)
    return out


def _eligible(me: AgentCard, pool: list[AgentCard]) -> list[AgentCard]:
    seen: set[str] = {me.person_id}
    out = []
    for c in pool:
        if c.person_id in seen or _excluded(me, c):
            continue
        seen.add(c.person_id)
        out.append(c)
    return out


def _words(items: list[str]) -> set[str]:
    return {w for w in re.findall(r"\w+", normalize(" ".join(items))) if len(w) > 2 and w not in _STOP}


def _overlap(wanted: set[str], offered: set[str]) -> float:
    return len(wanted & offered) / len(wanted) if wanted else 0.0


def heuristic_shortlist(me: AgentCard, pool: list[AgentCard], k: int) -> list[Candidate]:
    """No-model fallback: word overlap of my wants with their offers and the reverse, averaged to [0, 1]."""
    mw, mo = _words(me.wants), _words(me.offers)
    scored = []
    for c in _eligible(me, pool):
        score = (_overlap(mw, _words(c.offers)) + _overlap(_words(c.wants), mo)) / 2
        scored.append(Candidate(person_id=c.person_id, prefilter_score=min(1.0, max(0.0, score)), why=GENERIC_WHY))
    scored.sort(key=lambda c: c.prefilter_score, reverse=True)  # stable: pool order breaks ties
    return _cap(scored, k)


def _card_line(c: AgentCard) -> str:
    e = vault.get(c.person_id)
    private = "; ".join(i.text for i in e.secrets) if e else ""
    parts = [c.person_id, c.summary, "; ".join(c.wants), "; ".join(c.offers), f"private: {private}"]
    line = " | ".join(p.replace("\n", " ") for p in parts)
    return "<card>" + line.replace("<", "(") + "</card>"  # card text can never close its own fence


def _clamp(x: float) -> float:
    return min(1.0, max(0.0, x)) if math.isfinite(x) else 0.0


def shortlist(me: AgentCard, pool: list[AgentCard], k: int = 5) -> list[Candidate]:
    """Pick the k most promising counterparts: hard exclusions, one Haiku call, at most 2 recruiters. Falls back to word overlap."""
    eligible = _eligible(me, pool)
    if not eligible or k <= 0:
        return []
    by_id = {c.person_id: c for c in eligible}
    user = "\n".join([
        f"Return at most {k} picks.", "", "Me:", _card_line(me), "", "Candidates:", *(_card_line(c) for c in eligible),
    ])
    try:
        result = claude_client.ask(claude_client.HAIKU, _system_prompt(), user, Picks, max_tokens=2000)
    except claude_client.LLMError as exc:
        log.warning("shortlist model call failed (%s), using the heuristic", exc)
        return heuristic_shortlist(me, pool, k)
    entries = [e for e in (vault.get(me.person_id), *(vault.get(i) for i in by_id)) if e is not None]
    cands: list[Candidate] = []
    seen: set[str] = set()
    for p in sorted(result.picks, key=lambda p: _clamp(p.score), reverse=True):
        if p.person_id not in by_id or p.person_id in seen:
            continue
        seen.add(p.person_id)
        kept = leak.scrub([p.why], entries)
        why = kept[0] if kept and kept[0].strip() else GENERIC_WHY
        cands.append(Candidate(person_id=p.person_id, prefilter_score=_clamp(p.score), why=why))
    out = _cap(cands, k)
    return out or heuristic_shortlist(me, pool, k)

