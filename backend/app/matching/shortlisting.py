"""Shortlist: who should one person meet first. Hard exclusions in code, one Haiku call to rank, a word-overlap fallback."""
from __future__ import annotations

import logging
import math
import re
from collections.abc import Iterable
from pathlib import Path

from pydantic import BaseModel

from app.contracts import AgentCard, Candidate
from app.interview.card import normalize
from app.matching import claude_client, kit, leak, vault

log = logging.getLogger(__name__)

PROMPT_PATH = Path(__file__).parent / "prompts" / "shortlist.v1.md"
GENERIC_WHY = "Shared professional interests"
STAND_WHY = "A stand at this event"
MAX_RECRUITERS = 2
MAX_WHY = 160
MAX_FIELD = 500
RESERVED_SLOTS = 2  # of the k slots, kept for deterministic kit picks so one model call cannot drop them
BIG_POOL, BIG_POOL_K = 50, 8  # a pool larger than BIG_POOL gets at least BIG_POOL_K slots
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
    """Any non-empty normalized needle appears, on word boundaries, in the normalized haystack."""
    h = f" {normalize(haystack)} "
    return any(n and f" {n} " in h for n in (normalize(x) for x in needles))


def _public_identity(person_id: str) -> list[str]:
    """Display name and headline from the platform store (read-only); empty if the person is unknown."""
    from app.platform.store import store

    p = store.people.get(person_id)
    return [x for x in (p.display_name, p.headline) if x and x.strip()] if p else []


def _names_in_do_not_tell(do_not_tell: list[str], other_id: str) -> bool:
    ident = _public_identity(other_id)
    return any(_contains(t, ident) for t in do_not_tell)


def employer_ids(person_id: str) -> set[str]:
    """Current employers from every source that knows them: the kit (current jobs) for kit people,
    Person.extra["employer_ids"] in the store, and the vault entry. Does not need a vault entry."""
    from app.platform.store import store

    out: set[str] = set()
    f = kit.facts(person_id)
    if f:
        out |= f.employer_ids
    p = store.people.get(person_id)
    extra = (p.extra or {}).get("employer_ids") if p else None
    if isinstance(extra, list):
        out |= {e for e in extra if isinstance(e, str) and e}
    e = vault.get(person_id)
    if e:
        out |= set(e.employer_ids)
    return out


def hard_excluded(me_id: str, other_id: str) -> bool:
    """True if the two share a current employer, or one side's do_not_tell names or appears in the other's public data.

    Employers come from `employer_ids` (kit, store, vault), so two colleagues are excluded even when one of them has
    no vault entry. The do_not_tell checks use vault data plus the store's display name and headline."""
    if employer_ids(me_id) & employer_ids(other_id):
        return True
    me, other = vault.get(me_id), vault.get(other_id)
    if me and other:
        if _contains(other.public_text, me.do_not_tell) or _contains(me.public_text, other.do_not_tell):
            return True
    if me and _names_in_do_not_tell(me.do_not_tell, other_id):
        return True
    return bool(other and _names_in_do_not_tell(other.do_not_tell, me_id))


MIN_MARKER = 3  # shorter normalized exclusion markers ("ai", "x") would exclude far too much


def _markers_hit(entry: "vault.VaultEntry | None", other: AgentCard, other_entry: "vault.VaultEntry | None") -> bool:
    """One side's exclusion markers, on word boundaries, in the other's display name, headline, public text or summary."""
    markers = [m for m in (entry.do_not_tell_markers if entry else []) if len(normalize(m)) >= MIN_MARKER]
    if not markers:
        return False
    texts = [*_public_identity(other.person_id), other_entry.public_text if other_entry else "", other.summary]
    return any(_contains(t, markers) for t in texts if t)


def _excluded(me: AgentCard, other: AgentCard) -> bool:
    if hard_excluded(me.person_id, other.person_id):
        return True
    me_e, other_e = vault.get(me.person_id), vault.get(other.person_id)
    if _markers_hit(me_e, other, other_e) or _markers_hit(other_e, me, me_e):
        return True
    # A side with no vault entry (live sign-up) has only its card: check the other's do_not_tell against its summary.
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


# ---- deterministic picks from kit facts (both directions) ----

_RULE_STOP = _STOP | {"algun", "alguna", "alguien", "gente", "personas", "persona", "como", "pero", "este", "esta",
                      "estos", "haya", "hayan", "sepa", "tengan", "madrid", "empresa", "empresas", "trabajo", "sobre"}
TARGET_POINTS, TOPIC_POINTS, HIRING_POINTS = 100, 10, 5
MIN_TOPIC_WORDS = 2


def _stems(text: str) -> set[str]:
    """Content words cut to 6 letters, so "entrevistas" meets "entrevista" and "prepare" meets "preparar"."""
    return {w[:6] for w in re.findall(r"\w+", normalize(text)) if len(w) > 3 and w not in _RULE_STOP}


def rule_score(me_id: str, other_id: str) -> int:
    """0 unless both are kit people. Highest first: one side's target company (p26) is the other's current employer;
    one side's p11 shares at least two words with the other's p22 mentoring topic; one side hires and the other
    wants a job change at the same level. Symmetric."""
    a, b = kit.facts(me_id), kit.facts(other_id)
    if a is None or b is None:
        return 0
    score = 0
    if a.target_ids & b.employer_ids or b.target_ids & a.employer_ids:
        score += TARGET_POINTS
    topic = max(len(_stems(a.wants_text) & _stems(b.mentoring_text)), len(_stems(b.wants_text) & _stems(a.mentoring_text)))
    if topic >= MIN_TOPIC_WORDS:
        score += TOPIC_POINTS * topic
    if a.seniority and a.seniority == b.seniority and ((a.hiring and b.job_change) or (b.hiring and a.job_change)):
        score += HIRING_POINTS
    return score


def rule_picks(me: AgentCard, eligible: list[AgentCard], n: int = RESERVED_SLOTS) -> list[Candidate]:
    """The n eligible people with the highest rule_score above 0, best first (pool order breaks ties)."""
    scored = [(rule_score(me.person_id, c.person_id), i, c) for i, c in enumerate(eligible)]
    best = sorted((t for t in scored if t[0] > 0), key=lambda t: (-t[0], t[1]))[:max(0, n)]
    return [Candidate(person_id=c.person_id, prefilter_score=1.0, why=GENERIC_WHY) for _, _, c in best]


def slots(k: int, pool_size: int) -> int:
    return max(k, BIG_POOL_K) if pool_size > BIG_POOL and k > 0 else k


def _merge(reserved: list[Candidate], rest: list[Candidate], k: int) -> list[Candidate]:
    """Reserved picks first, then the others without repeats; the recruiter cap still applies."""
    ids = {c.person_id for c in reserved}
    return _cap(reserved + [c for c in rest if c.person_id not in ids], k)


def _card_line(c: AgentCard) -> str:
    e = vault.get(c.person_id)
    private = "; ".join(i.text for i in e.secrets) if e else ""
    parts = [c.person_id, c.summary, "; ".join(c.wants), "; ".join(c.offers), f"private: {private}"]
    line = " | ".join(" ".join(p.split())[:MAX_FIELD] for p in parts)
    return "<card>" + line.replace("<", "(") + "</card>"  # card text can never close its own fence


def _clamp(x: float) -> float:
    return min(1.0, max(0.0, x)) if math.isfinite(x) else 0.0


def shortlist(me: AgentCard, pool: list[AgentCard], k: int = 5) -> list[Candidate]:
    """Public signature, unchanged: shortlist_with_stands with the default stands (vault.RECRUITERS)."""
    return shortlist_with_stands(me, pool, k)


def shortlist_with_stands(me: AgentCard, pool: list[AgentCard], k: int = 5,
                          stands: Iterable[str] | None = None) -> list[Candidate]:
    """Pick the most promising counterparts. k grows to BIG_POOL_K for a pool over BIG_POOL.

    Job fair (#6): every stand of the event (`stands`, default vault.RECRUITERS) always enters the shortlist of a
    candidate who is not a stand, after the hard exclusions and outside k and MAX_RECRUITERS. A stand never gets other
    stands. The k other picks: RESERVED_SLOTS deterministic kit picks, one Haiku call for the rest, at most
    MAX_RECRUITERS recruiters among them, word overlap if the model fails. `stands=()` means no stands."""
    stand_ids = set(vault.RECRUITERS if stands is None else stands)
    k = slots(k, len(pool))
    if k <= 0:
        return []
    others = [c for c in pool if c.person_id not in stand_ids]
    if me.person_id in stand_ids or not stand_ids:
        return _ranked(me, others, k)
    fixed = [Candidate(person_id=c.person_id, prefilter_score=1.0, why=STAND_WHY)
             for c in _eligible(me, pool) if c.person_id in stand_ids]
    return fixed + _ranked(me, others, k)


def _ranked(me: AgentCard, pool: list[AgentCard], k: int) -> list[Candidate]:
    """The k ranked picks from pool (no stands in it): reserved kit picks, Haiku, heuristic top-up, recruiter cap."""
    eligible = _eligible(me, pool)
    if not eligible or k <= 0:
        return []
    reserved = rule_picks(me, eligible, min(RESERVED_SLOTS, k))
    by_id = {c.person_id: c for c in eligible}
    user = "\n".join([
        f"Return at most {k} picks.", "", "Me:", _card_line(me), "", "Candidates:", *(_card_line(c) for c in eligible),
    ])
    try:
        result = claude_client.ask(claude_client.HAIKU, _system_prompt(), user, Picks, max_tokens=2000)
    except claude_client.LLMError as exc:
        log.warning("shortlist model call failed (%s), using the heuristic", exc)
        return _merge(reserved, heuristic_shortlist(me, pool, len(pool)), k)
    entries = [e for e in (vault.get(me.person_id), *(vault.get(i) for i in by_id)) if e is not None]
    cands: list[Candidate] = []
    seen: set[str] = set()
    for p in sorted(result.picks, key=lambda p: _clamp(p.score), reverse=True):
        if p.person_id not in by_id or p.person_id in seen:
            continue
        seen.add(p.person_id)
        kept = leak.scrub([p.why], entries)
        why = " ".join(kept[0].split())[:MAX_WHY] if kept else ""
        why = why or GENERIC_WHY
        cands.append(Candidate(person_id=p.person_id, prefilter_score=_clamp(p.score), why=why))
    out = _merge(reserved, cands, k)
    if len(out) < k:  # top up from the heuristic, skipping ids already chosen; the cap still applies
        chosen = {c.person_id for c in out}
        extra = [c for c in heuristic_shortlist(me, pool, len(pool)) if c.person_id not in chosen]
        out = _cap(out + extra, k)
    return out

