"""Build hackathon archetypes and the fictional attendees simulated from them (#35).

    cd backend && .venv/bin/python -m app.people.build_archetypes --input <local dir> [--per 2]

<local dir> (or HACKATHON_ATTENDEES_DIR) holds hackathon_linkedin.json and profiles.json. It stays
outside git and is only read. Writes two files, nothing else:
  app/people/data/hackathon_archetypes.json   archetypes, no members, no personal data
  app/people/data/simulated_hackathon.json    Person(source="simulated", derived_from="hackathon_archetype")
Stdout shows counts, the archetypes and the simulated people, never input names or URLs.
"""
from __future__ import annotations

import argparse
import json
import logging
import os
from pathlib import Path

from app.people.archetypes import ARCHETYPES_FILE, build_archetypes, load_inputs
from app.people.build_simulated import load_env
from app.people.simulate import HACKATHON_FILE, SimulationLeak, simulate_from_archetype

FIRST_ID = 101  # S101...: Nova-derived ones use S001-S099


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default=os.getenv("HACKATHON_ATTENDEES_DIR", ""))
    ap.add_argument("--per", type=int, default=2, help="simulated people per archetype")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    load_env()
    if not args.input:
        raise SystemExit("--input or HACKATHON_ATTENDEES_DIR: the local folder with hackathon_linkedin.json and profiles.json")
    if os.getenv("MOCK_LLM") or not os.getenv("ANTHROPIC_API_KEY"):
        raise SystemExit("needs ANTHROPIC_API_KEY and MOCK_LLM unset")

    views, forbidden = load_inputs(Path(args.input))
    archetypes = build_archetypes(views, forbidden)
    print(f"{len(views)} usable people -> {len(archetypes)} archetypes (sizes {[a.size for a in archetypes]})")

    people = []
    for a in archetypes:
        print(f"\n{a.id} ({a.size}): {a.role} | {a.sector} | {a.seniority}")
        for v in range(1, args.per + 1):
            try:
                p = simulate_from_archetype(a, index=FIRST_ID + len(people), variant=v,
                                            avoid_names=[x.display_name for x in people], forbidden=forbidden)
            except (SimulationLeak, RuntimeError) as e:
                print(f"  skipped one: {type(e).__name__}")
                continue
            people.append(p)
            print(f"  {p.id} {p.display_name} | {p.headline}")

    ARCHETYPES_FILE.parent.mkdir(parents=True, exist_ok=True)
    ARCHETYPES_FILE.write_text(json.dumps([a.model_dump() for a in archetypes], ensure_ascii=False, indent=1) + "\n",
                               encoding="utf-8")
    HACKATHON_FILE.write_text(json.dumps([p.model_dump() for p in people], ensure_ascii=False, indent=1) + "\n",
                              encoding="utf-8")
    print(f"\nwrote {len(archetypes)} archetypes and {len(people)} simulated attendees")


if __name__ == "__main__":
    main()
