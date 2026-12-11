"""Part 1, #35: synthetic hackathon attendees, mapped without an LLM."""
import json
import re
from pathlib import Path

import pytest

from app.people import load_event_attendees
from app.people.hackathon import SYNTHETIC_FILE, load_hackathon_synthetic

REAL_LIST = Path("/Users/juanin/Documents/jlab/nova-claude-hackthon/docs/attendes/hackathon_linkedin.json")


def test_maps_all_rows_to_simulated_people():
    people = load_hackathon_synthetic()
    rows = json.loads(SYNTHETIC_FILE.read_text(encoding="utf-8"))
    assert len(people) == len(rows) == 42 and len({p.id for p in people}) == 42
    for p, r in zip(people, rows):
        assert re.fullmatch(r"H\d{3}", p.id) and p.source == "simulated" and p.display_name == r["name"]
        assert p.extra["derived_from"] == "hackathon_synthetic" and p.city == "Madrid"
        assert r["bio"] in p.cv_text and r["event_goal"] in p.interests and p.offers == r["offering"]


def test_attendees_include_dataset_nova_and_hackathon():
    sources = [p.extra.get("derived_from", p.source) for p in load_event_attendees("nova-claude-hackathon")]
    assert sources.count("dataset") == 30 and sources.count("hackathon_synthetic") == 42
    assert "nova" not in sources


@pytest.mark.skipif(not REAL_LIST.exists(), reason="local real attendee list not present (never in git)")
def test_no_real_name_token_in_committed_file():
    real = json.loads(REAL_LIST.read_text(encoding="utf-8"))
    tokens = {w.lower() for p in real for w in re.findall(r"[^\W\d_]+", p.get("name", "")) if len(w) >= 3}
    words = set(re.findall(r"[^\W\d_]+", SYNTHETIC_FILE.read_text(encoding="utf-8").lower()))
    assert not tokens & words
    assert "http" not in SYNTHETIC_FILE.read_text(encoding="utf-8")
