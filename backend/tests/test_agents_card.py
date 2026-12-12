"""Part 2. agents.build_card (A1, #15): delegation to Part 1's build_agent_card, the in-code fallback, nova refused,
and the ask tier (Person.extra["ask"] -> AgentCard.ask). No network: Part 1's module is replaced by a fake or hidden.

Works with and without AgentCard.ask (contract PR #78): the `card_model` fixture swaps app.agents.AgentCard for a
model with the field and one without it, so both branches run whatever the contract in main has."""
import sys
import types

import pydantic
import pytest

from app import agents
from app.agents.ask import ask_items, clean_items, normalize
from app.contracts import AgentCard, Person

P1 = "app.people.agent_card"


def person(**kw) -> Person:
    base = dict(id="R001", source="dataset", display_name="Ana", headline="Product manager, fintech",
                interests=["Find a cofounder"], offers=["Mentoring in product"], intro_style="direct")
    return Person(**{**base, **kw})


class CardWithAsk(AgentCard):
    ask: list[str] = []


def _card_without_ask():
    if "ask" not in AgentCard.model_fields:
        return AgentCard
    fields = {n: (f.annotation, f) for n, f in AgentCard.model_fields.items() if n != "ask"}
    return pydantic.create_model("CardNoAsk", **fields)


@pytest.fixture
def with_ask(monkeypatch):
    model = AgentCard if "ask" in AgentCard.model_fields else CardWithAsk
    monkeypatch.setattr(agents, "AgentCard", model)
    return model


@pytest.fixture
def without_ask(monkeypatch):
    model = _card_without_ask()
    monkeypatch.setattr(agents, "AgentCard", model)
    return model


@pytest.fixture
def no_part1(monkeypatch):
    """Before #74: the import fails (a None entry in sys.modules makes `import` raise ImportError)."""
    monkeypatch.setitem(sys.modules, P1, None)


@pytest.fixture
def fake_part1(monkeypatch):
    """A fake Part 1 module; records calls and returns a card with a private goal and its own ask item."""
    calls = []

    class NovaPersonError(ValueError):
        pass

    def build_agent_card(p):
        calls.append(p.id)
        if p.source == "nova":
            raise NovaPersonError("no agent for nova")
        data = dict(person_id=p.id, summary="From Part 1.", wants=["w"], offers=["o"], style="calm",
                    private_goal="Raise a seed round", dealbreakers=["No crypto"])
        if "ask" in agents.AgentCard.model_fields:
            data["ask"] = ["Only 20 minutes", "Not hiring juniors"]
        return agents.AgentCard(**data)

    mod = types.ModuleType(P1)
    mod.build_agent_card = build_agent_card
    mod.NovaPersonError = NovaPersonError
    monkeypatch.setitem(sys.modules, P1, mod)
    return types.SimpleNamespace(calls=calls, NovaPersonError=NovaPersonError)


# ---- build_card: delegation, fallback, nova -------------------------------------------------------------------

def test_delegates_to_part1_when_it_exists(real_parts, fake_part1):
    card = agents.build_card(person())
    assert fake_part1.calls == ["R001"]
    assert card.summary == "From Part 1." and card.private_goal == "Raise a seed round"


def test_fallback_builds_the_card_in_code(real_parts, no_part1):
    card = agents.build_card(person())
    assert card.person_id == "R001"
    assert card.summary == "Ana, Product manager, fintech"
    assert card.wants == ["Find a cofounder"] and card.offers == ["Mentoring in product"]
    assert card.style == "direct"
    assert card.private_goal == "" and card.dealbreakers == []


def test_fallback_with_empty_person(real_parts, no_part1):
    card = agents.build_card(Person(id="X", source="live", display_name=""))
    assert card.summary == "" and card.wants == [] and card.offers == []


def test_nova_is_refused_in_the_fallback(real_parts, no_part1):
    with pytest.raises(ValueError):
        agents.build_card(person(source="nova"))


def test_nova_is_refused_by_part1_and_its_error_propagates(real_parts, fake_part1):
    with pytest.raises(fake_part1.NovaPersonError):
        agents.build_card(person(source="nova"))


def test_simulated_attendee_gets_a_card(real_parts, no_part1):
    # "simulated" arrives in Source with #74; model_construct lets the test run before and after it.
    p = Person.model_construct(**{**person().model_dump(), "id": "S001", "source": "simulated"})
    card = agents.build_card(p)
    assert card.person_id == "S001" and card.summary == "Ana, Product manager, fintech"


def test_simulated_attendee_is_delegated(real_parts, fake_part1):
    p = Person.model_construct(**{**person().model_dump(), "id": "S001", "source": "simulated"})
    assert agents.build_card(p).summary == "From Part 1."
    assert fake_part1.calls == ["S001"]


# ---- card.ask --------------------------------------------------------------------------------------------------

def test_fallback_fills_ask_from_extra(real_parts, no_part1, with_ask):
    card = agents.build_card(person(extra={"ask": ["  Not hiring juniors ", "", 3, {"text": "Only Tuesdays"}]}))
    assert card.ask == ["Not hiring juniors", "Only Tuesdays"]


def test_ask_merges_with_part1_card_deduplicated(real_parts, fake_part1, with_ask):
    extra = {"ask": ["not hiring JUNIORS", "Remote only", "I want to raise a seed round soon"]}
    card = agents.build_card(person(extra=extra))
    # Part 1's items first; the duplicate and the one containing the private goal are dropped.
    assert card.ask == ["Only 20 minutes", "Not hiring juniors", "Remote only"]


def test_ask_merge_capped_at_six(real_parts, fake_part1, with_ask):
    card = agents.build_card(person(extra={"ask": [f"item {i}" for i in range(10)]}))
    assert len(card.ask) == 6 and card.ask[:2] == ["Only 20 minutes", "Not hiring juniors"]


def test_no_ask_in_extra_keeps_part1_ask(real_parts, fake_part1, with_ask):
    assert agents.build_card(person()).ask == ["Only 20 minutes", "Not hiring juniors"]


def test_without_ask_field_card_is_unchanged(real_parts, no_part1, without_ask):
    card = agents.build_card(person(extra={"ask": ["Not hiring juniors"]}))
    assert isinstance(card, without_ask) and "ask" not in card.model_dump()


def test_without_ask_field_part1_card_is_returned_as_is(real_parts, fake_part1, without_ask):
    card = agents.build_card(person(extra={"ask": ["Not hiring juniors"]}))
    assert card.summary == "From Part 1." and "ask" not in card.model_dump()


# ---- ask_items ---------------------------------------------------------------------------------------------------

def test_ask_items_cleans_strings():
    p = person(extra={"ask": ["  a  b ", "", "   ", None, 7, ["x"], "c"]})
    assert ask_items(p) == ["a b", "c"]


def test_ask_items_accepts_a_single_string():
    assert ask_items(person(extra={"ask": " Only 20 minutes "})) == ["Only 20 minutes"]


def test_ask_items_ignores_other_shapes():
    assert ask_items(person()) == []
    assert ask_items(person(extra={"ask": 42})) == []
    assert ask_items(person(extra={"ask": None})) == []
    assert ask_items(person(extra={"ask": {"no_text": "x"}})) == []


def test_ask_items_accepts_text_items():
    item = types.SimpleNamespace(text="From an object")
    p = person(extra={"ask": [{"text": " From a dict ", "kind": "ask"}, item, {"text": 5}]})
    assert ask_items(p) == ["From a dict", "From an object"]


def test_ask_items_cut_to_200_chars():
    assert ask_items(person(extra={"ask": ["x" * 500]})) == ["x" * 200]


def test_ask_items_at_most_six():
    assert ask_items(person(extra={"ask": [f"item {i}" for i in range(10)]})) == [f"item {i}" for i in range(6)]


def test_ask_items_dedupe_ignores_case_and_accents():
    p = person(extra={"ask": ["Solo martes", "SÓLO MARTES", "solo martes!", "Otro"]})
    assert ask_items(p) == ["Solo martes", "Otro"]


def test_ask_items_dedupe_happens_before_the_cap():
    p = person(extra={"ask": ["a"] * 10 + ["b"]})
    assert ask_items(p) == ["a", "b"]


def test_ask_items_drops_private_goal():
    goal = "Raise a seed round!"
    p = person(extra={"ask": ["raise a SEED round", "I need to raise a seed round by March", "Remote only",
                              "Ráise a seed-round"]})
    assert ask_items(p, private_goal=goal) == ["Remote only"]


def test_ask_items_empty_private_goal_drops_nothing():
    assert ask_items(person(extra={"ask": ["a", "b"]}), private_goal="  ") == ["a", "b"]


def test_normalize():
    assert normalize("  Ráise, a SEED-round!  ") == "raise a seed round"


def test_clean_items_single_values():
    assert clean_items("x") == ["x"] and clean_items(None) == [] and clean_items({"text": "y"}) == ["y"]
