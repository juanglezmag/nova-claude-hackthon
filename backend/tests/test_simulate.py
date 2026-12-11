"""Part 1, #35 (C5): fictional attendees derived from Nova profiles. No network: a fake client stands in."""
import json
from types import SimpleNamespace

import pytest

from app.contracts import Person
from app import people as people_part
from app.people import simulate
from app.people.simulate import (DATA_FILE, MOCK, SimulatedProfile, SimulationLeak, leaks, load_simulated,
                                 simulate_from_nova, source_view)

# Masked, made-up stand-in for a Nova row mapped by nova.to_person (no real person).
SOURCE = Person(
    id="Nzzzzzzzzzzzz",
    source="nova",
    display_name="Xabiera Q.",
    headline="Senior Product Manager at Quokkapay · Fintech & Digital Product",
    city="Madrid",
    cv_text=("Senior Product Manager at Quokkapay · Fintech & Digital Product\n"
             "Building payment products for small European businesses since 2015\n"
             "Current: Senior Product Manager at Quokkapay\n"
             "12 years of experience\n"
             "Education: MBA, Business, Zentralia Business School"),
    extra={"nova_id": "anon-zzzzzzzzzzzzzz", "title": "Senior Product Manager", "company": "Quokkapay",
           "years_experience": 12, "nova_url": "https://example.invalid/p/anon-zzzz"},
)

GOOD = SimulatedProfile(
    display_name="Marta Gil Soler",
    headline="Product manager senior en pagos",
    cv_text="Lleva doce anos construyendo producto financiero.\n- Product lead en Pagaris, 2019 a actualidad",
    interests=["Equipos que usen IA en banca"], offers=["Discovery en fintech"],
    seniority="Senior", sector="Fintech", trayectoria="producto en scaleup",
)


class FakeClient:
    """Returns the given outputs in order; records what was sent."""

    def __init__(self, *outputs: SimulatedProfile):
        self.outputs = list(outputs)
        self.sent: list[dict] = []
        self.messages = self

    def parse(self, **kw):
        self.sent.append(kw)
        out = self.outputs.pop(0)
        return SimpleNamespace(parsed_output=out, stop_reason="end_turn", model=kw["model"],
                               usage=SimpleNamespace(input_tokens=10, output_tokens=20))


@pytest.fixture
def live(monkeypatch):
    monkeypatch.delenv("MOCK_LLM", raising=False)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-not-a-key")


def test_mock_mode_returns_fixed_example_without_network(monkeypatch):
    monkeypatch.setenv("MOCK_LLM", "1")
    p = simulate_from_nova(SOURCE, index=7, client=object())  # client unused: would fail if called
    assert p.id == "S007" and p.source == "simulated" and p.extra["derived_from"] == "nova"
    assert p.display_name == MOCK.display_name and p.city == "Madrid"


def test_no_api_key_is_mock(monkeypatch):
    monkeypatch.delenv("MOCK_LLM", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert simulate_from_nova(SOURCE, index=1).display_name == MOCK.display_name


def test_source_and_extra_and_id(live):
    p = simulate_from_nova(SOURCE, index=3, client=FakeClient(GOOD))
    assert p.id == "S003" and p.source == "simulated" and p.city == "Madrid"
    assert p.extra["derived_from"] == "nova" and "nova_id" not in p.extra and "nova_url" not in p.extra
    assert p.display_name == "Marta Gil Soler"


def test_model_never_sees_name_company_school_or_ids(live):
    client = FakeClient(GOOD)
    simulate_from_nova(SOURCE, index=1, client=client)
    sent = json.dumps(client.sent[0], ensure_ascii=False, default=str)
    for secret in ("Xabiera", "Quokkapay", "Zentralia", "anon-zzzz", "example.invalid"):
        assert secret not in sent
    assert client.sent[0]["model"] == "claude-haiku-5-5"
    user = client.sent[0]["messages"][0]["content"]
    assert user.startswith("<perfil_origen>") and "</perfil_origen>" in user
    assert "Senior Product Manager" in source_view(SOURCE)["puesto"]


@pytest.mark.parametrize("field,value,kind", [
    ("display_name", "Xabiera Gil", "name"),
    ("cv_text", "- Product lead en Quokkapay, 2019 a actualidad", "company"),
    ("cv_text", "Estudio en Zentralia Business School", "school"),
    ("headline", "senior product manager at quokkapay fintech digital", "phrase"),
    ("cv_text", "Lleva anos building payment products for small European businesses.", "phrase"),
])
def test_privacy_guard_detects_each_leak(field, value, kind):
    sim = simulate.to_person(GOOD.model_copy(update={field: value}), 1)
    assert kind in leaks(sim, SOURCE)


def test_privacy_guard_passes_clean_output():
    assert leaks(simulate.to_person(GOOD, 1), SOURCE) == []


def test_leaking_output_is_retried_then_accepted(live):
    bad = GOOD.model_copy(update={"display_name": "Xabiera Q. Ruiz"})
    client = FakeClient(bad, GOOD)
    p = simulate_from_nova(SOURCE, index=1, client=client)
    assert p.display_name == "Marta Gil Soler" and len(client.sent) == 2
    assert "rechazo" in client.sent[1]["messages"][0]["content"]


def test_always_leaking_output_is_dropped(live):
    bad = GOOD.model_copy(update={"cv_text": "Trabaja en Quokkapay"})
    with pytest.raises(SimulationLeak) as e:
        simulate_from_nova(SOURCE, index=1, client=FakeClient(bad, bad, bad))
    assert "Quokkapay" not in str(e.value)


def test_committed_json_is_valid_fictional_people():
    raw = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    people = [Person.model_validate(x) for x in raw]
    assert len(people) >= 8
    assert len({p.id for p in people}) == len(people)
    for p in people:
        assert p.source == "simulated" and p.id[0] == "S" and p.id[1:].isdigit() and len(p.id) == 4
        assert p.extra.get("derived_from") == "nova" and p.city == "Madrid"
        assert not {"nova_id", "nova_url", "company"} & p.extra.keys()
        assert p.display_name and p.headline and p.cv_text and p.interests and p.offers


def test_attendees_are_dataset_plus_simulated_never_nova(real_parts):
    people = people_part.load_event_attendees("nova-claude-hackathon")
    sources = [p.source for p in people]
    assert sources.count("dataset") == 30
    assert sources.count("simulated") == len(load_simulated()) + 42 and len(load_simulated()) >= 8
    assert "nova" not in sources
    assert len({p.id for p in people}) == len(people)


def test_missing_or_broken_json_is_ignored(tmp_path):
    assert load_simulated(tmp_path / "none.json") == []
    bad = tmp_path / "bad.json"
    bad.write_text('[{"id": "S001"}]')
    assert load_simulated(bad) == []


def test_company_in_title_is_redacted_and_checked(live):
    src = SOURCE.model_copy(update={"extra": {**SOURCE.extra, "title": "ML Engineer - Brontivex, Delivery team"}})
    assert "Brontivex" not in json.dumps(source_view(src), ensure_ascii=False)
    assert "company" in leaks(simulate.to_person(GOOD.model_copy(update={"cv_text": "En Brontivex"}), 1), src)
    assert simulate.role_of(src) == "ML Engineer"
