"""Regenerate data/attendees.json from the synthetic kit.

Run from backend/:  python -m app.people.build_attendees
The kit is read from PEOPLE_DATASET_DIR (default: <repo>/kit_hackathon_networking/json).
"""
from __future__ import annotations

from app.people.seed import ATTENDEES, DATASET_DIR, build_attendees, dump_people


def main() -> None:
    people = build_attendees(DATASET_DIR)
    ATTENDEES.parent.mkdir(parents=True, exist_ok=True)
    ATTENDEES.write_text(dump_people(people), encoding="utf-8")
    print(f"{len(people)} attendees -> {ATTENDEES}")


if __name__ == "__main__":
    main()
