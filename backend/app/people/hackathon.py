"""Synthetic hackathon attendees (#35): 42 fictional people shaped like this event's crowd.

`data/hackathon_synthetic.json` is already synthetic (fictional names, no URLs; checked against the
real attendee list, which never enters the repo). Mapped to Person in code, no LLM.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path

from pydantic import ValidationError

from app.contracts import DEFAULT_EVENT, Person
from app.people.scrub import scrub_contact

log = logging.getLogger(__name__)

SYNTHETIC_FILE = Path(__file__).parent / "data" / "hackathon_synthetic.json"


def _list(v) -> list[str]:
    return [str(x).strip() for x in (v or []) if str(x).strip()]


def to_person(row: dict) -> Person:
    num = "".join(c for c in str(row["id"]) if c.isdigit())
    skills = _list(row.get("skills"))
    cv = (row.get("bio") or "").strip()
    if skills:
        cv += ("\n\n" if cv else "") + "Skills: " + ", ".join(skills)
    goal = (row.get("event_goal") or "").strip()
    return Person(
        id=f"H{int(num):03d}",
        source="simulated",
        display_name=scrub_contact(row["name"]),
        headline=scrub_contact(", ".join(x for x in (row.get("role"), row.get("industry")) if x)),
        city=DEFAULT_EVENT.city,
        cv_text=scrub_contact(cv),
        interests=_list(row.get("seeking")) + ([goal] if goal else []),
        offers=_list(row.get("offering")),
        extra={
            "derived_from": "hackathon_synthetic",
            "segment": row.get("segment", ""),
            "seniority": row.get("seniority", ""),
            "private_motivation": (row.get("simulation_only") or {}).get("private_motivation", ""),
            "icebreaker": row.get("icebreaker", ""),
            "interaction_preference": row.get("interaction_preference", ""),
            "success_criterion": row.get("success_criterion", ""),
            "ask": [pref] if (pref := (row.get("interaction_preference") or "").strip()) else [],
            "hobbies": [scrub_contact(h) for h in _list(row.get("hobbies"))],    # BEER4 (#337): public, for the 🍺 tab
        },
    )


def load_hackathon_synthetic(path: Path = SYNTHETIC_FILE) -> list[Person]:
    """The synthetic attendees, [] if the file is missing or invalid."""
    if not path.exists():
        return []
    try:
        return [to_person(r) for r in json.loads(path.read_text(encoding="utf-8"))]
    except (ValueError, KeyError, TypeError, ValidationError):
        log.warning("hackathon: %s is not valid, ignored", path.name)
        return []
