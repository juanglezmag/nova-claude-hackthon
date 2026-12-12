"""Organiser invites (Part 1, C8): who to invite from Nova to fill the room's gaps.

A gap is something many attendees look for (`interests`, plus the `wants` of their cards when given)
and few offer (`offers`). Gaps are computed in code with a small theme table (`THEMES`). Optionally one
`claude-haiku-5-5` call turns the top gaps into Nova search queries (`prompts/invites.md`); it only ever
sees theme labels and counts, never attendee data. `MOCK_LLM=1` or no `ANTHROPIC_API_KEY`: the table's
own queries, no network. Any model failure falls back to them too.

Nova is reached only through `app.people.search_nova` (its cache and allow list apply), at most
MAX_SEARCHES queries per run because every run spends Nova quota. Results are `Person(source="nova")`,
deduplicated, with `extra["gap"]` and `extra["why"]`. They never get an agent: they are suggestions
for the organiser.

    python -m app.people.invites --demo [-k 5]
"""
from __future__ import annotations

import logging
import os
import re
from collections import deque
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel

from app.contracts import DEFAULT_EVENT, AgentCard, Person

log = logging.getLogger(__name__)

MODEL = "claude-haiku-5-5"
PROMPT_FILE = Path(__file__).parent / "prompts" / "invites.md"
MAX_SEARCHES = 3
MIN_DEMAND = 2  # a theme needs at least this many attendees looking for it to count as a gap


@dataclass(frozen=True)
class Theme:
    key: str
    label: str      # singular noun phrase for the gap sentence: "12 de 82 buscan {label}"
    wants: str      # regex over interests / wants (lowercase)
    offers: str     # regex over offers (lowercase)
    query: str      # Nova query (English keywords)
    why: str


THEMES: tuple[Theme, ...] = (
    Theme("mentor", "un mentor", r"mentor", r"mentor",
          "senior engineering mentor leadership", "Perfil senior que puede mentorizar"),
    Theme("interview", "preparar entrevistas con alguien de dentro", r"entrevista", r"entrevista",
          "engineering manager interviewer big tech", "Entrevista a candidatos en una gran empresa"),
    Theme("job_change", "cambiar de trabajo o de sector", r"cambiar de (trabajo|sector)|oportunidades",
          r"dar trabajo|encargos|contrat|ofertas",
          "technical recruiter hiring manager software", "Puede abrir puertas a quien busca cambiar"),
    Theme("founder", "founders", r"founder|emprendedor|indie hacker|startups?\b",
          r"founder|inversi|socio|cofundador",
          "startup founder CEO", "Founder con empresa en marcha"),
    Theme("cto", "CTOs", r"\bctos?\b", r"\bcto\b", "CTO startup engineering leadership", "Lidera tecnologia en una startup"),
    Theme("ai", "perfiles de IA y datos", r"\bai engineers?|ml engineers?|data scien|investigador|\bfdes?\b",
          r"modelad|machine learning|\bml\b|datos|research|pipelines",
          "machine learning engineer applied AI", "Perfil de IA aplicada"),
    Theme("product", "product managers", r"product (managers?|teams?)|product owner", r"roadmap|producto|hipótesis|hipotesis",
          "senior product manager", "Producto con experiencia en lanzar"),
    Theme("design", "diseñadores", r"diseñador|designer", r"diseño|interfaces|frontend|ux\b",
          "senior product designer UX", "Diseno de producto con experiencia"),
    Theme("clients", "clientes o usuarios", r"cliente|usuarios potenciales|distribuci", r"canales de distribuci|comercial|introducciones de negocio",
          "head of sales B2B enterprise", "Perfil comercial con cartera B2B"),
    Theme("funding", "inversión", r"inversi", r"inversi", "venture capital investor early stage", "Inversion en fase temprana"),
    Theme("visibility", "visibilidad y comunidad", r"visibilidad|community|comunidad", r"facilitaci|comunidad",
          "community manager developer relations", "Conecta con comunidades"),
)


@dataclass(frozen=True)
class Gap:
    theme: Theme
    demand: int     # attendees looking for it
    supply: int     # attendees offering it
    total: int      # the base

    @property
    def sentence(self) -> str:
        """Always with its base: '12 de 82 buscan un mentor; 2 lo ofrecen'."""
        return f"{self.demand} de {self.total} buscan {self.theme.label}; {self.supply} lo ofrecen"


def _texts(values: list[str]) -> list[str]:
    return [v.lower() for v in values if v and v.strip()]


def _cards_by_person(cards) -> dict[str, AgentCard]:
    if not cards:
        return {}
    items = cards.values() if isinstance(cards, dict) else cards
    return {c.person_id: c for c in items}


def find_gaps(attendees: list[Person], cards=None, top: int = MAX_SEARCHES) -> list[Gap]:
    """The room's top gaps: themes with demand >= MIN_DEMAND and demand > supply, widest first.

    `cards`: optional AgentCards (list or dict by person id); their `wants` count as interests and
    their `offers` as offers. Each attendee counts once per theme.
    """
    by_id = _cards_by_person(cards)
    total = len(attendees)
    gaps: list[Gap] = []
    for theme in THEMES:
        want_re, offer_re = re.compile(theme.wants), re.compile(theme.offers)
        demand = supply = 0
        for p in attendees:
            card = by_id.get(p.id)
            wants = _texts(p.interests + (card.wants if card else []))
            offers = _texts(p.offers + (card.offers if card else []))
            demand += any(want_re.search(t) for t in wants)
            supply += any(offer_re.search(t) for t in offers)
        if demand >= MIN_DEMAND and demand > supply:
            gaps.append(Gap(theme, demand, supply, total))
    gaps.sort(key=lambda g: (-(g.demand - g.supply), g.supply, g.theme.key))
    return gaps[:top]


# ---------- optional model step: gaps -> Nova queries ----------

class _Query(BaseModel):
    gap: str
    query: str
    why: str


class _Queries(BaseModel):
    queries: list[_Query]


def _mock() -> bool:
    return os.getenv("MOCK_LLM", "").strip() in ("1", "true", "yes") or not os.getenv("ANTHROPIC_API_KEY", "").strip()


def _model_queries(gaps: list[Gap], client=None) -> dict[str, tuple[str, str]]:
    """theme key -> (query, why) from Haiku. {} on any problem: the caller uses the table."""
    if not gaps or (client is None and _mock()):
        return {}
    try:
        if client is None:
            import anthropic
            client = anthropic.Anthropic(timeout=30.0, max_retries=1)
        system = PROMPT_FILE.read_text(encoding="utf-8").format(
            event_name=DEFAULT_EVENT.name, event_city=DEFAULT_EVENT.city, event_theme=DEFAULT_EVENT.theme)
        listing = "\n".join(f"- gap={g.theme.key}: {g.sentence}" for g in gaps)
        response = client.messages.parse(
            model=MODEL, max_tokens=800, system=system,
            messages=[{"role": "user", "content": f"<huecos>\n{listing}\n</huecos>"}],
            output_format=_Queries)
        log.info("invites: model=%s input_tokens=%s output_tokens=%s", response.model,
                 response.usage.input_tokens, response.usage.output_tokens)
        parsed = response.parsed_output
        if parsed is None:
            return {}
        keys = {g.theme.key for g in gaps}
        return {q.gap: (q.query.strip(), q.why.strip()) for q in parsed.queries if q.gap in keys and q.query.strip()}
    except Exception as exc:  # noqa: BLE001 - the table is a good enough fallback
        log.warning("invites: model step failed (%s), using the table queries", type(exc).__name__)
        return {}


# ---------- public ----------

def suggest_invites(attendees: list[Person], k: int = 5, cards=None, client=None) -> list[Person]:
    """Up to k Nova people (source="nova") who fill the room's gaps, for the organiser.

    Each has `extra["gap"]` (e.g. "12 de 82 buscan un mentor; 2 lo ofrecen") and `extra["why"]`.
    At most MAX_SEARCHES Nova searches. No gaps or no Nova results: [].
    """
    if k <= 0 or not attendees:
        return []
    from app import people  # looked up at call time so the Part 4 mock and test patches apply

    gaps = find_gaps(attendees, cards)
    if not gaps:
        return []
    model = _model_queries(gaps, client)
    attendee_ids = {p.id for p in attendees}

    per_gap: list[tuple[Gap, str, list[Person]]] = []
    for gap in gaps[:MAX_SEARCHES]:
        query, why = model.get(gap.theme.key, (gap.theme.query, gap.theme.why))
        try:
            found = [p for p in people.search_nova(query, k) if p.source == "nova"]
        except Exception as exc:  # noqa: BLE001
            log.warning("invites: search failed (%s)", type(exc).__name__)
            found = []
        per_gap.append((gap, why, found))

    out: list[Person] = []
    seen: set[str] = set(attendee_ids)
    queues = [(gap, why, deque(found)) for gap, why, found in per_gap]
    # round robin over gaps so the invites cover several of them, not only the first
    while len(out) < k and any(q for _, _, q in queues):
        for gap, why, queue in queues:
            while queue and queue[0].id in seen:
                queue.popleft()
            if queue and len(out) < k:
                p = queue.popleft()
                seen.add(p.id)
                out.append(p.model_copy(update={"extra": {**p.extra, "gap": gap.sentence, "why": _join_why(why, p)}}))
    return out


def _join_why(why: str, p: Person) -> str:
    match = str(p.extra.get("why") or "").strip()
    return f"{why}. {match}" if match else why


# ---------- demo ----------

def _mask(name: str) -> str:
    """'Maria G.' -> 'M. G.' Nova already anonymises; this only keeps the demo output safe to paste."""
    return " ".join(part[0] + "." if part and part[0].isalpha() else part for part in name.split())


def _demo(k: int) -> int:
    from app.people import _seed_originals
    attendees = _seed_originals(DEFAULT_EVENT.id)          # the THEMES patterns read the Spanish fields
    gaps = find_gaps(attendees)
    print(f"Huecos de la sala ({len(attendees)} asistentes):")
    for g in gaps:
        print(f"  - {g.sentence}")
    if not gaps:
        print("  (ninguno)")
    print(f"\nSugerencias de Nova (k={k}, maximo {MAX_SEARCHES} busquedas):")
    invites = suggest_invites(attendees, k)
    if not invites:
        print("  (ninguna: sin login de Nova valido o sin resultados; ver python -m app.people.nova_login)")
    for p in invites:
        print(f"  - {_mask(p.display_name)} | {p.headline[:60]} | {p.extra['gap']}")
    return 0


def main(argv: list[str] | None = None) -> int:
    import argparse
    parser = argparse.ArgumentParser(description="Organiser invites from Nova for the room's gaps")
    parser.add_argument("--demo", action="store_true", help="gaps of the seed attendees and k suggestions")
    parser.add_argument("-k", type=int, default=5)
    args = parser.parse_args(argv)
    if not args.demo:
        parser.print_help()
        return 2
    return _demo(args.k)


if __name__ == "__main__":
    raise SystemExit(main())
