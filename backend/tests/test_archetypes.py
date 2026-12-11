"""Part 1, #35: hackathon archetypes. Synthetic fixture only (made-up people); never the real input."""
import json
from types import SimpleNamespace

import pytest

from app.contracts import Person
from app.people.archetypes import (ARCHETYPES_FILE, K, Archetype, ArchetypeDraft, ArchetypeSet, accept,
                                   build_archetypes, load_archetypes, load_inputs)
from app.people.simulate import HACKATHON_FILE, SimulatedProfile, SimulationLeak, simulate_from_archetype

STATUSES = ["unique_name_match", "probable", "unique_name_match", "probable", "unique_name_match",
            "probable", "unique_name_match", "ambiguous", "insufficient_name"]
NAMES = ["Zuriñe Qorvath", "Brisco Ylmaz", "Ondina Pferrel", "Tadeus Krummel", "Ilsabet Varnow",
         "Quillon Daskov", "Merrit Oxbay", "Yolanth Bramm", "Fennic Arvol"]


def url(i: int) -> str:
    return f"https://www.linkedin.com/in/synthetic-{i}-zq/"


def profile(i: int) -> dict:
    return {
        "linkedin_url": url(i).replace("www.", ""),
        "headline": f"Machine learning engineer at Glimmerdyne {i} building ranking systems for marketplaces",
        "about": "I design retrieval pipelines that turn messy catalogue data into useful search results",
        "experiences": [{"title": "ML Engineer", "company": f"Glimmerdyne {i}", "start": "2020", "end": "present"}],
        "education": [{"school": "Instituto Vorthaven", "degree": "MSc Computer Science"}],
        "skills": ["python", "pytorch"],
    }


@pytest.fixture
def input_dir(tmp_path):
    people = [{"name": n, "linkedin_url": url(i), "match_status": s, "candidate_urls": [], "notes": "", "source": "x"}
              for i, (n, s) in enumerate(zip(NAMES, STATUSES))]
    people.append({"name": "Noprofile Person", "linkedin_url": url(99), "match_status": "probable"})
    (tmp_path / "hackathon_linkedin.json").write_text(json.dumps(people))
    (tmp_path / "profiles.json").write_text(json.dumps([profile(i) for i in range(len(NAMES))]))
    return tmp_path


class FakeClient:
    def __init__(self, *outputs):
        self.outputs = list(outputs)
        self.sent: list[dict] = []
        self.messages = self

    def parse(self, **kw):
        self.sent.append(kw)
        return SimpleNamespace(parsed_output=self.outputs.pop(0), stop_reason="end_turn", model=kw["model"],
                               usage=SimpleNamespace(input_tokens=1, output_tokens=1))


@pytest.fixture
def live(monkeypatch):
    monkeypatch.delenv("MOCK_LLM", raising=False)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-not-a-key")


def draft(members, **kw):
    base = dict(role="ingeniero de machine learning", sector="tecnologia", seniority="mid",
                wants=["Conocer equipos de producto con IA"], offers=["Sistemas de recomendacion"])
    return ArchetypeDraft(members=members, **{**base, **kw})


def test_inputs_use_only_matched_people_and_hide_identity(input_dir):
    views, forbidden = load_inputs(input_dir)
    assert len(views) == 7                      # 7 usable statuses with a profile; no-profile one skipped
    sent = json.dumps(views, ensure_ascii=False)
    for secret in [*NAMES, "linkedin", "synthetic-", "Glimmerdyne", "Vorthaven"]:
        assert secret not in sent
    assert "ML Engineer" in sent and "python" in sent
    assert forbidden.check("Trabaja en Glimmerdyne 3") == ["company"]


def test_archetype_below_k_is_dropped_and_members_count_once(input_dir):
    _, forbidden = load_inputs(input_dir)
    labels = {f"P{i:02d}" for i in range(1, 8)}
    out, rejected = accept([draft(["P01", "P02", "P03"]),
                            draft(["P03", "P04", "P99"]),          # P03 taken, P99 invented: 1 real member
                            draft(["P04", "P05"]),                 # 2 < K
                            draft(["P05", "P06", "P07"], sector="Glimmerdyne 5")],   # leaks a company
                           labels, forbidden)
    assert [a.size for a in out] == [3] and all(a.size >= K for a in out)
    assert rejected.count("small") == 2 and "company" in rejected
    assert "members" not in out[0].model_dump()


@pytest.mark.parametrize("field,value,kind", [
    ("role", "Perfil tipo Zuriñe", "name"),
    ("sector", "linkedin.com/in/synthetic-0-zq", "url"),
    ("wants", ["Gente del Instituto Vorthaven"], "school"),
    ("offers", ["design retrieval pipelines that turn messy catalogue data"], "phrase"),
])
def test_leaking_archetype_is_rejected(input_dir, field, value, kind):
    _, forbidden = load_inputs(input_dir)
    out, rejected = accept([draft(["P01", "P02", "P03"], **{field: value})], {"P01", "P02", "P03"}, forbidden)
    assert out == [] and kind in rejected


def test_build_sends_labels_never_identity(input_dir, live):
    views, forbidden = load_inputs(input_dir)
    client = FakeClient(ArchetypeSet(archetypes=[draft(["P01", "P02", "P03"]), draft(["P04", "P05", "P06", "P07"])]))
    out = build_archetypes(views, forbidden, client=client)
    assert [a.id for a in out] == ["A01", "A02"] and [a.size for a in out] == [3, 4]
    sent = json.dumps(client.sent, ensure_ascii=False, default=str)
    for secret in [*NAMES, "synthetic-", "Glimmerdyne", "Vorthaven"]:
        assert secret not in sent
    assert "<asistentes>" in sent


ARCH = Archetype(id="A01", role="ingeniero de machine learning", sector="tecnologia", seniority="mid",
                 wants=["Conocer equipos de producto"], offers=["Recomendadores"], size=3)
CLEAN = SimulatedProfile(display_name="Pelayo Urquiza Ten", headline="Ingeniero de ML en marketplaces",
                         cv_text="- Ingeniero de ML en Rastrel, 2020 a actualidad", interests=["Equipos de IA"],
                         offers=["Ranking"], seniority="mid", sector="tecnologia", trayectoria="tecnica")


def test_simulated_from_archetype_is_checked_against_the_input(input_dir, live):
    _, forbidden = load_inputs(input_dir)
    leaky = CLEAN.model_copy(update={"display_name": "Brisco Ylmaz Ten"})
    client = FakeClient(leaky, CLEAN)
    p = simulate_from_archetype(ARCH, index=101, variant=1, forbidden=forbidden, client=client)
    assert len(client.sent) == 2 and p.display_name == "Pelayo Urquiza Ten"
    assert p.id == "S101" and p.source == "simulated" and p.city == "Madrid"
    assert p.extra["derived_from"] == "hackathon_archetype" and p.extra["archetype_id"] == "A01"
    with pytest.raises(SimulationLeak):
        simulate_from_archetype(ARCH, index=102, forbidden=forbidden, client=FakeClient(leaky, leaky, leaky))


def test_mock_mode(monkeypatch, input_dir):
    monkeypatch.setenv("MOCK_LLM", "1")
    views, forbidden = load_inputs(input_dir)
    assert all(a.size >= K for a in build_archetypes(views, forbidden))
    assert simulate_from_archetype(ARCH, index=101).extra["derived_from"] == "hackathon_archetype"


@pytest.mark.skipif(not ARCHETYPES_FILE.exists(), reason="hackathon archetypes not built yet (needs profiles.json)")
def test_committed_archetypes_and_people():
    archetypes = load_archetypes()
    assert archetypes and all(a.size >= K for a in archetypes)
    assert all("members" not in x for x in json.loads(ARCHETYPES_FILE.read_text(encoding="utf-8")))
    ids = {a.id for a in archetypes}
    people = [Person.model_validate(x) for x in json.loads(HACKATHON_FILE.read_text(encoding="utf-8"))]
    for p in people:
        assert p.source == "simulated" and p.extra["derived_from"] == "hackathon_archetype"
        assert p.extra["archetype_id"] in ids and p.id.startswith("S1")
