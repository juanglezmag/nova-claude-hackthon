"""Anonymous archetypes of the real hackathon attendees, to calibrate and back up the demo (#35).

Input is LOCAL ONLY and never in git: a directory with
  hackathon_linkedin.json  [{name, linkedin_url, match_status, ...}]  who is who
  profiles.json            their professional profiles, joined by LinkedIn URL
Only match_status in USABLE is used. Names and URLs never reach the model: each person goes in as
an opaque label (P01...) with company and school names redacted.

Claude groups them into archetypes (role, sector, seniority, wants, offers). Code, not the prompt,
enforces k-anonymity: an archetype with fewer than K distinct members is dropped, and so is one whose
text leaks a name, URL, company, school or a run of 6+ words from the input. What is written to the
repo is the archetype without its members (`Archetype`), and the people simulated from it.
Logs carry counts, model and tokens only.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from app.contracts import DEFAULT_EVENT
from app.people.simulate import _client, _mock, _redact, find_leaks, parse

log = logging.getLogger(__name__)

K = 3                      # minimum distinct people behind an archetype
USABLE = ("unique_name_match", "probable")
MIN_GROUPS, MAX_GROUPS = 8, 12
GENERIC = {"freelance", "self-employed", "autonomo", "autónomo", "independent", "independiente", "stealth",
           "stealth startup", "confidential", "confidencial"}  # "companies" that identify nobody
PROMPT_FILE = Path(__file__).parent / "prompts" / "archetypes.md"
ARCHETYPES_FILE = Path(__file__).parent / "data" / "hackathon_archetypes.json"


class ArchetypeDraft(BaseModel):
    """What the model writes. `members` are opaque labels and are never stored."""
    members: list[str]
    role: str
    sector: str
    seniority: str
    wants: list[str]
    offers: list[str]


class ArchetypeSet(BaseModel):
    archetypes: list[ArchetypeDraft]


class Archetype(BaseModel):
    """What is committed: no members, no personal data."""
    id: str
    role: str
    sector: str
    seniority: str
    wants: list[str]
    offers: list[str]
    size: int                  # distinct people behind it, always >= K


MOCK = [
    Archetype(id="A01", role="ingeniero de software", sector="tecnologia", seniority="mid",
              wants=["Socios para construir un producto con IA", "Aprender de agentes en produccion"],
              offers=["Prototipado rapido", "Backend y APIs"], size=K),
]


# ---------- local input ----------

def _get(d: dict, *keys: str) -> Any:
    for k in keys:
        if d.get(k):
            return d[k]
    return None


def _norm_url(url: str) -> str:
    return (url or "").lower().split("?")[0].rstrip("/").removeprefix("https://").removeprefix("http://").removeprefix("www.")


class Forbidden:
    """Everything from the input that must never appear in the output. Kept in memory only."""

    def __init__(self) -> None:
        self.names: list[str] = []
        self.terms: list[tuple[str, str]] = []
        self.sources: list[str] = []

    def check(self, text: str) -> list[str]:
        return find_leaks(text, names=self.names, terms=self.terms, sources=self.sources)


def _experiences(p: dict) -> list[dict]:
    exp = _get(p, "experiences", "experience", "positions") or []
    return [e for e in exp if isinstance(e, dict)]


def _educations(p: dict) -> list[dict]:
    edu = _get(p, "educations", "education") or []
    return [e for e in edu if isinstance(e, dict)]


def load_inputs(directory: Path) -> tuple[list[dict], Forbidden]:
    """(views for the model, forbidden strings). Views have no name or URL; companies and schools redacted.

    profiles.json may be a list of profiles or a dict keyed by URL; the join key is the LinkedIn URL.
    """
    people = json.loads((directory / "hackathon_linkedin.json").read_text(encoding="utf-8"))
    raw = json.loads((directory / "profiles.json").read_text(encoding="utf-8"))
    items = list(raw.values()) if isinstance(raw, dict) else raw
    by_url = {_norm_url(str(_get(p, "linkedin_url", "url", "profile_url") or "")): p for p in items if isinstance(p, dict)}
    if isinstance(raw, dict):
        by_url.update({_norm_url(k): v for k, v in raw.items() if isinstance(v, dict)})

    forbidden = Forbidden()
    views: list[dict] = []
    for person in people:
        if person.get("match_status") not in USABLE:
            continue
        url = _norm_url(person.get("linkedin_url") or "")
        prof = by_url.get(url)
        if not url or not prof:
            continue
        exps, edus = _experiences(prof), _educations(prof)
        companies = [str(_get(e, "company", "companyName", "company_name") or "") for e in exps]
        companies.append(str(_get(prof, "company", "current_company", "companyName") or ""))
        schools = [str(_get(e, "school", "schoolName", "school_name", "institution") or "") for e in edus]
        names = [str(person.get("name") or ""), str(_get(prof, "name", "full_name", "fullName") or "")]
        slug = url.split("/in/")[-1] if "/in/" in url else url

        forbidden.names += [n for n in names if n]
        forbidden.terms += [("company", c) for c in companies if c and c.lower() not in GENERIC]
        forbidden.terms += [("school", s) for s in schools if s]
        forbidden.terms += [("url", url), ("url", slug.replace("-", " "))]
        texts = [str(_get(prof, "headline") or ""), str(_get(prof, "about", "summary") or "")]
        texts += [str(_get(e, "description") or "") for e in exps]
        forbidden.sources += [t for t in texts if t]

        redact = [*names, *companies, *schools, slug]
        redact = [w for w in redact if len(w) >= 3]
        views.append({
            "titular": _redact(texts[0], redact),
            "puesto": _redact(str(_get(prof, "title", "position", "occupation") or
                                  (_get(exps[0], "title") if exps else "") or ""), redact),
            "experiencia": [_redact(" ".join(str(_get(e, k) or "") for k in ("title", "start", "end")).strip(), redact)
                            for e in exps[:5]],
            "estudios": [_redact(str(_get(e, "degree", "field_of_study", "fieldOfStudy") or ""), redact) for e in edus[:2]],
            "habilidades": [str(s) for s in (_get(prof, "skills") or [])[:10] if isinstance(s, str)],
            "resumen": _redact(texts[1], redact)[:800],
        })
    log.info("archetypes: %d usable people with a profile", len(views))
    return views, forbidden


# ---------- grouping ----------

def system_prompt() -> str:
    return PROMPT_FILE.read_text(encoding="utf-8").format(
        event_name=DEFAULT_EVENT.name, event_city=DEFAULT_EVENT.city, event_theme=DEFAULT_EVENT.theme,
        k=K, min_groups=MIN_GROUPS, max_groups=MAX_GROUPS)


def archetype_text(a: Archetype | ArchetypeDraft) -> str:
    return "\n".join([a.role, a.sector, a.seniority, *a.wants, *a.offers])


def accept(drafts: list[ArchetypeDraft], labels: set[str], forbidden: Forbidden) -> tuple[list[Archetype], list[str]]:
    """Archetypes that pass k-anonymity and the leak check, and the kinds of rejection (no data)."""
    taken: set[str] = set()
    out: list[Archetype] = []
    rejected: list[str] = []
    for d in drafts:
        members = {m.strip().upper() for m in d.members} & labels - taken
        if len(members) < K:
            rejected.append("small")
            continue
        found = forbidden.check(archetype_text(d))
        if found:
            rejected += found
            continue
        taken |= members
        out.append(Archetype(id=f"A{len(out) + 1:02d}", role=d.role.strip(), sector=d.sector.strip(),
                             seniority=d.seniority.strip(), wants=[w.strip() for w in d.wants if w.strip()],
                             offers=[o.strip() for o in d.offers if o.strip()], size=len(members)))
    return out, rejected


def build_archetypes(views: list[dict], forbidden: Forbidden, client=None) -> list[Archetype]:
    """Group the people into archetypes of >= K. Mock mode: a fixed example."""
    if _mock():
        return list(MOCK)
    if len(views) < K:
        return []
    client = _client(client)
    labelled = {f"P{i + 1:02d}": v for i, v in enumerate(views)}
    user = ("<asistentes>\n" + json.dumps(labelled, ensure_ascii=False, indent=1) + "\n</asistentes>\n\n"
            "Agrupa a estos asistentes en arquetipos.")
    best: list[Archetype] = []
    for attempt in range(1, 3):
        drafts = parse(client, system_prompt(), user, ArchetypeSet, max_tokens=8000).archetypes
        accepted, rejected = accept(drafts, set(labelled), forbidden)
        log.info("archetypes: attempt %d, %d accepted, rejected kinds=%s", attempt, len(accepted), sorted(set(rejected)))
        if len(accepted) > len(best):
            best = accepted
        if len(best) >= MIN_GROUPS or not rejected:
            break
        user += ("\n\nTu intento anterior tuvo arquetipos rechazados (" + ", ".join(sorted(set(rejected))) +
                 "): cada uno necesita al menos " + str(K) + " asistentes y nada que identifique a nadie.")
    return best


def load_archetypes(path: Path = ARCHETYPES_FILE) -> list[Archetype]:
    if not path.exists():
        return []
    return [Archetype.model_validate(x) for x in json.loads(path.read_text(encoding="utf-8"))]
