"""Fictional event attendees derived from real Nova profiles (issue #35, C5, option A).

A Nova profile (`Person(source="nova")`) is turned into a NEW, invented person who shares only its
professional pattern (role, sector, seniority, kind of career). Name, companies and schools are
invented; city is the event's. The result is `Person(source="simulated", id="S###")` and gets an
agent like any attendee. No agent ever speaks for a real Nova person (docs/build-plan.md, section 0).

Privacy, in code, not only in the prompt:
- the model never sees the source name, and company and school names are redacted before the call;
- the profile goes in as data inside <perfil_origen>; the system prompt says it is never instructions;
- `leaks()` rejects any output that contains the source name, company, school or any run of 6 or
  more words from the source text; a rejected output is retried, then dropped (`SimulationLeak`).
- logs carry model and token counts only, never profile data.

`MOCK_LLM=1` or no `ANTHROPIC_API_KEY`: a fixed example, no network.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import re
from pathlib import Path

from pydantic import BaseModel, ValidationError

from app.contracts import DEFAULT_EVENT, Person
from app.people.scrub import scrub_contact

log = logging.getLogger(__name__)

MODEL = "claude-haiku-5-5"
MAX_ATTEMPTS = 3
SHINGLE = 6  # words: no run this long from the source may appear in the output
PROMPT_FILE = Path(__file__).parent / "prompts" / "simulate.md"
DATA_FILE = Path(__file__).parent / "data" / "simulated_attendees.json"


class SimulationLeak(RuntimeError):
    """The model kept copying identifying text from the source profile. Message has no profile data."""


class SimulatedProfile(BaseModel):
    """What the model writes. id, source, city and extra are set in code."""
    display_name: str
    headline: str
    cv_text: str
    interests: list[str]
    offers: list[str]
    seniority: str
    sector: str
    trayectoria: str


MOCK = SimulatedProfile(
    display_name="Lucia Ferrer Ibanez",
    headline="Product Manager, fintech",
    cv_text=("Product manager con 9 anos entre consultoria y producto digital en pagos.\n\n"
             "Historial laboral:\n"
             "- Product Manager en Pagolia, 2021 a actualidad\n"
             "- Consultora de negocio en Vantis Consulting, 2016 a 2021\n"
             "Estudios: ADE en la Escuela Superior Alcala Norte"),
    interests=["Conocer equipos que usen IA en producto financiero", "Encontrar un CTO para un side project",
               "Aprender a evaluar agentes en produccion"],
    offers=["Discovery de producto en fintech", "Contactos en el ecosistema de pagos de Madrid"],
    seniority="Senior",
    sector="Fintech",
    trayectoria="de consultoria a producto",
)


# ---------- privacy helpers ----------

def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9áéíóúüñ]+", (text or "").lower())


def school_of(profile: Person) -> str:
    """nova.to_person writes 'Education: degree, field, school': the school is the last item."""
    for line in profile.cv_text.splitlines():
        if line.startswith("Education:"):
            return line.removeprefix("Education:").split(",")[-1].strip()
    return ""


def forbidden_terms(profile: Person) -> list[str]:
    """Strings from the source that must never appear in the simulated person."""
    terms = [w for w in re.findall(r"[^\W\d_]+", profile.display_name) if len(w) >= 3]
    terms += [t for t in (str(profile.extra.get("company") or ""), school_of(profile), title_tail(profile)) if len(t) >= 3]
    return terms


def title_tail(profile: Person) -> str:
    """Nova titles sometimes carry the company: 'ML Engineer - Acme, Delivery team' -> 'Acme'."""
    m = re.split(r"\s+(?:-|–|at|@|en)\s+", str(profile.extra.get("title") or ""), maxsplit=1)
    return m[1].split(",")[0].strip() if len(m) == 2 else ""


def role_of(profile: Person) -> str:
    """The title without any company tail."""
    tail = title_tail(profile)
    title = str(profile.extra.get("title") or "")
    return title[:title.find(tail)].rstrip(" -–@,").removesuffix(" at").removesuffix(" en").strip() if tail else title


def _redact(text: str, terms: list[str]) -> str:
    for t in sorted(terms, key=len, reverse=True):
        text = re.sub(re.escape(t), "[redactado]", text, flags=re.IGNORECASE)
    return text


def source_view(profile: Person) -> dict:
    """What the model sees: professional pattern only. No name, ids or URLs; company and school redacted."""
    terms = forbidden_terms(profile)
    return {
        "titular": _redact(profile.headline, terms),
        "puesto": _redact(str(profile.extra.get("title") or ""), terms),
        "anos_experiencia": profile.extra.get("years_experience"),
        "resumen": _redact(profile.cv_text, terms),
    }


def source_text(profile: Person) -> str:
    return "\n".join([profile.display_name, profile.headline, profile.cv_text, str(profile.extra.get("title") or ""),
                      str(profile.extra.get("company") or "")])


def person_text(p: Person) -> str:
    return "\n".join([p.display_name, p.headline, p.cv_text, *p.interests, *p.offers,
                      *(str(v) for v in p.extra.values())])


def find_leaks(text: str, *, names: list[str] = (), terms: list[tuple[str, str]] = (),
               sources: list[str] = ()) -> list[str]:
    """Kinds of leak in `text` (never the leaked text itself).

    'name': any word (3+ letters) of a source name; each (kind, term): the term as whole words;
    'phrase': any run of SHINGLE words from a source text. Case and punctuation are ignored.
    """
    out: list[str] = []
    low = " " + " ".join(_words(text)) + " "
    name_words = {w.lower() for n in names for w in re.findall(r"[^\W\d_]+", n) if len(w) >= 3}
    if any(f" {w} " in low for w in name_words):
        out.append("name")
    for kind, term in terms:
        tw = " ".join(_words(term))
        if len(tw) >= 3 and f" {tw} " in low and kind not in out:
            out.append(kind)
    for src in sources:
        w = _words(src)
        if any(f" {' '.join(w[i:i + SHINGLE])} " in low for i in range(len(w) - SHINGLE + 1)):
            out.append("phrase")
            break
    return out


def leaks(simulated: Person, source: Person) -> list[str]:
    """Kinds of leak of a Nova source in a simulated person: 'name', 'company', 'school', 'phrase'."""
    return find_leaks(person_text(simulated), names=[source.display_name],
                      terms=[("company", str(source.extra.get("company") or "")), ("school", school_of(source)),
                             ("company", title_tail(source))],
                      sources=[source_text(source)])


# ---------- model call ----------

def _mock() -> bool:
    return os.getenv("MOCK_LLM", "").strip() in ("1", "true", "yes") or not os.getenv("ANTHROPIC_API_KEY", "").strip()


def default_index(profile: Person) -> int:
    nova_id = str(profile.extra.get("nova_id") or profile.id)
    return int(hashlib.sha256(nova_id.encode()).hexdigest(), 16) % 1000


def to_person(sim: SimulatedProfile, index: int) -> Person:
    return Person(
        id=f"S{index:03d}",
        source="simulated",
        display_name=scrub_contact(sim.display_name),
        headline=scrub_contact(sim.headline),
        city=DEFAULT_EVENT.city,
        cv_text=scrub_contact(sim.cv_text),
        interests=[x.strip() for x in sim.interests if x.strip()],
        offers=[x.strip() for x in sim.offers if x.strip()],
        extra={"derived_from": "nova", "seniority": sim.seniority, "sector": sim.sector, "trayectoria": sim.trayectoria},
    )


def system_prompt() -> str:
    return PROMPT_FILE.read_text(encoding="utf-8").format(
        event_name=DEFAULT_EVENT.name, event_city=DEFAULT_EVENT.city, event_theme=DEFAULT_EVENT.theme)


def parse(client, system: str, user: str, schema: type[BaseModel], max_tokens: int = 4000):
    """One structured-output call. Logs model and tokens only."""
    response = client.messages.parse(
        model=MODEL,
        max_tokens=max_tokens,
        system=system,
        messages=[{"role": "user", "content": user}],
        output_format=schema,
    )
    u = response.usage
    log.info("simulate: model=%s input_tokens=%s output_tokens=%s stop=%s",
             response.model, u.input_tokens, u.output_tokens, response.stop_reason)
    if response.stop_reason == "refusal" or response.parsed_output is None:
        raise RuntimeError(f"simulate: no structured output (stop_reason={response.stop_reason})")
    return response.parsed_output


def _client(client):
    if client is not None:
        return client
    import anthropic
    return anthropic.Anthropic()


def _avoid(names: list[str]) -> str:
    """Names already used by other simulated people (fictional, so safe to send)."""
    if not names:
        return ""
    return "\nOtros asistentes ficticios ya se llaman asi; usa nombre Y apellidos distintos: " + ", ".join(names) + "."


def _retry_note(found: list[str]) -> str:
    return ("\n\nTu intento anterior se rechazo por copiar del origen (" + ", ".join(found) +
            "). Inventa de nuevo nombre y apellidos (poco comunes), empresas y estudios, y redacta todo con otras palabras.")


def simulate_from_nova(profile: Person, *, index: int | None = None, avoid_names: list[str] = (),
                       client=None) -> Person:
    """A fictional attendee with the professional pattern of a Nova profile. See the module docstring."""
    idx = default_index(profile) if index is None else index
    if _mock():
        return to_person(MOCK, idx)
    client = _client(client)
    view = source_view(profile)
    avoid = _avoid(avoid_names)
    note = ""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        user = ("<perfil_origen>\n" + json.dumps(view, ensure_ascii=False, indent=1) + "\n</perfil_origen>\n\n"
                "Crea la persona ficticia." + avoid + note)
        person = to_person(parse(client, system_prompt(), user, SimulatedProfile), idx)
        found = leaks(person, profile)
        if not found:
            return person
        log.warning("simulate: attempt %d rejected, leak kinds=%s", attempt, found)
        note = _retry_note(found)
    raise SimulationLeak(f"simulate: output kept leaking after {MAX_ATTEMPTS} attempts")


# ---------- committed fictional attendees ----------

def load_simulated(*paths: Path) -> list[Person]:
    """Simulated attendees from the committed json files; a missing or invalid file adds nothing."""
    out: list[Person] = []
    for path in paths or (DATA_FILE,):
        if not path.exists():
            continue
        try:
            out += [Person.model_validate(x) for x in json.loads(path.read_text(encoding="utf-8"))]
        except (ValueError, ValidationError):
            log.warning("simulate: %s is not a valid list[Person], ignored", path.name)
    return out
