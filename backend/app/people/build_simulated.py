"""Build the committed fictional attendees from Nova (issue #35, C5).

    cd backend && .venv/bin/python -m app.people.build_simulated [--count 10]

Searches Nova with a few event-themed queries, turns each profile into a fictional attendee with
`simulate_from_nova` and writes `app/people/data/simulated_attendees.json` (committed: fictional).
The real Nova profiles are kept in memory only, never written to disk. Stdout shows the source
profile masked (initials, title, years) next to the fictional person, to review the output.

Reads `backend/.env` for ANTHROPIC_API_KEY and NOVA_MCP_URL if they are not set already; Nova needs
the OAuth login from `python -m app.people.nova_login`.
"""
from __future__ import annotations

import argparse
import json
import logging
import os
from pathlib import Path

from app.contracts import Person
from app.people.simulate import DATA_FILE, SimulationLeak, simulate_from_nova

QUERIES = (
    "artificial intelligence product startup Madrid",
    "machine learning engineer data Madrid",
    "founder venture capital technology Madrid",
)
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


def load_env(path: Path = ENV_FILE) -> None:
    """KEY=VALUE lines into os.environ, without overriding what is already set. Values never printed."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        key, sep, value = line.strip().partition("=")
        if sep and key and not key.startswith("#"):
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def masked(p: Person) -> str:
    """Initials, title (company redacted), years, city: enough to compare, not to identify."""
    from app.people.simulate import _redact, forbidden_terms
    initials = " ".join(w[0] + "***" for w in p.display_name.split() if w)
    title = _redact(str(p.extra.get("title", "")), forbidden_terms(p))
    return f"{initials} | {title} | {p.extra.get('years_experience')} years | {p.city}"


def nova_profiles(count: int) -> list[Person]:
    from app.people import search_nova
    seen: dict[str, Person] = {}
    per_query = -(-count // len(QUERIES)) + 2
    for q in QUERIES:
        for p in search_nova(q, per_query):
            seen.setdefault(str(p.extra.get("nova_id") or p.id), p)
    return list(seen.values())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", type=int, default=10)
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    load_env()
    os.environ.setdefault("NOVA_WAIT_S", "180")
    if os.getenv("MOCK_LLM") or not os.getenv("ANTHROPIC_API_KEY"):
        raise SystemExit("needs ANTHROPIC_API_KEY and MOCK_LLM unset: the mock would write the same person N times")

    sources = nova_profiles(args.count)
    print(f"nova: {len(sources)} profiles")
    out: list[Person] = []
    for src in sources:
        if len(out) >= args.count:
            break
        try:
            sim = simulate_from_nova(src, index=len(out) + 1, avoid_names=[p.display_name for p in out])
        except (SimulationLeak, RuntimeError) as e:
            print(f"skipped one profile: {type(e).__name__}")
            continue
        out.append(sim)
        print(f"\n{sim.id}  <-  {masked(src)}")
        print(json.dumps(sim.model_dump(), ensure_ascii=False, indent=1))

    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps([p.model_dump() for p in out], ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"\nwrote {len(out)} simulated attendees to {DATA_FILE.relative_to(Path.cwd()) if DATA_FILE.is_relative_to(Path.cwd()) else DATA_FILE}")


if __name__ == "__main__":
    main()
