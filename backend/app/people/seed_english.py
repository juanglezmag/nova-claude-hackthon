"""Part 1. English public fields for the event's seeded people (#322).

`data/seed_public_en.json` is written by hand, keyed by person id: `headline`, `interests` and `offers` are translations
of the Person's public fields, item by item, and `hobbies` of extra["hobbies"] (#343) where it has them. Nothing private goes in that file: no survey
answers that are not already public, no goals, `ask` or dealbreakers.

Applied only by `app.people.load_event_attendees`. The kit, the vault and the kit facts keep reading the Spanish
originals, so secrets and the deterministic matching rules do not change. Live and Nova people are never touched.

`extra["language"] = "en"` tells the card builder (people/agent_card) to write the whole card in English, private fields
too, so the filters that compare the private goal with the public text keep working in one language.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from app.contracts import Person

ENGLISH_FILE = Path(__file__).parent / "data" / "seed_public_en.json"
SEED_SOURCES = ("dataset", "simulated")
# "Cambiar de sector" in the overlay. card_guard.JOB_CHANGE_PHRASES finds "new job" in it and then holds back the target
# companies; it has no English "change sector", so the card keeps this want word for word even if the model rewords it.
SECTOR_CHANGE = "New job in another sector"


@lru_cache(maxsize=1)
def overlay() -> dict[str, dict]:
    return json.loads(ENGLISH_FILE.read_text(encoding="utf-8"))


def in_english(person: Person) -> Person:
    """The seeded person with English public fields; anyone without an entry is returned as is."""
    row = overlay().get(person.id)
    if row is None or person.source not in SEED_SOURCES:
        return person
    extra = {**person.extra, "language": "en"}
    if extra.get("hobbies") and "hobbies" in row:
        extra["hobbies"] = list(row["hobbies"])
    return person.model_copy(update={
        "headline": row["headline"], "interests": list(row["interests"]), "offers": list(row["offers"]), "extra": extra})


def wants_english(person: Person) -> bool:
    """True for a seeded person whose public fields are in English while the rest of their data is in Spanish."""
    return person.source in SEED_SOURCES and person.extra.get("language") == "en"
