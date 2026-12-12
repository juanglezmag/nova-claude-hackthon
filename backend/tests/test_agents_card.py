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


# ---- goal wording kept out of the public fields (card_guard) ---------------------------------------------------

GOAL = "Quiero levantar una ronda seed para mi startup de fintech este año"


def _part1_card(monkeypatch, **fields):
    """A fake Part 1 whose card copies whatever the test asks for."""
    def build_agent_card(p):
        data = dict(person_id=p.id, summary="Ana, product manager.", wants=["w"], offers=["o"], style="calm",
                    private_goal=GOAL)
        data.update(fields)
        return agents.AgentCard(**data)

    mod = types.ModuleType(P1)
    mod.build_agent_card = build_agent_card
    monkeypatch.setitem(sys.modules, P1, mod)


@pytest.fixture
def no_vault(monkeypatch):
    from app.agents import card_guard
    monkeypatch.setattr(card_guard, "vault_ask", lambda pid: [])


def test_goal_wording_in_wants_and_offers_is_dropped(real_parts, monkeypatch, no_vault):
    _part1_card(monkeypatch, wants=["Levantar una RONDA seed para mi startup", "Meet fintech founders"],
                offers=["Product mentoring", "Help with una ronda seed para mi startup de fintech"])
    card = agents.build_card(person())
    assert card.wants == ["Meet fintech founders"] and card.offers == ["Product mentoring"]
    assert card.private_goal == GOAL


def test_unrelated_wants_are_kept(real_parts, monkeypatch, no_vault):
    # Four goal words in a row, or goal words out of order, are not a 5-word sequence.
    wants = ["Una ronda seed pronto", "Fintech startup founders", "Seed round advice for my startup"]
    _part1_card(monkeypatch, wants=wants, offers=["Mentoring"])
    card = agents.build_card(person())
    assert card.wants == wants and card.offers == ["Mentoring"]


def test_stopword_only_sequences_do_not_count(real_parts, monkeypatch, no_vault):
    _part1_card(monkeypatch, private_goal="Raise money and it is for the company", wants=["and it is for the kids"],
                offers=["Raise money and it is for good"])
    card = agents.build_card(person())
    # "and it is for the" is only stopwords: kept. "money and it is for" has a content word: dropped.
    assert card.wants == ["and it is for the kids"] and card.offers == []


def test_goal_sentence_removed_from_summary(real_parts, monkeypatch, no_vault):
    _part1_card(monkeypatch, summary="Ana is a product manager. Quiere levantar una ronda seed para mi startup ya! "
                                     "She likes direct talk.")
    card = agents.build_card(person())
    assert card.summary == "Ana is a product manager. She likes direct talk."


def test_summary_falls_back_to_neutral_when_empty(real_parts, monkeypatch, no_vault):
    _part1_card(monkeypatch, summary="Busca levantar una ronda seed para mi startup de fintech.",
                wants=["Meet investors", "una ronda seed para mi startup"], offers=["Product mentoring"])
    card = agents.build_card(person())
    assert card.summary == "Ana, Product manager, fintech. Looking for: Meet investors. Can offer: Product mentoring."
    assert not agents.card_guard.shares_goal(card.summary, GOAL)


def test_goal_wording_dropped_from_ask(real_parts, monkeypatch, with_ask, no_vault):
    fields = {"ask": ["Ask me about una ronda seed para mi startup", "Only 20 minutes"]}
    _part1_card(monkeypatch, **fields)
    card = agents.build_card(person(extra={"ask": ["Levantar una ronda seed para mi startup", "Remote only"]}))
    assert card.ask == ["Only 20 minutes", "Remote only"]


def test_no_private_goal_changes_nothing(real_parts, monkeypatch, no_vault):
    _part1_card(monkeypatch, private_goal="", wants=["una ronda seed para mi startup"])
    assert agents.build_card(person()).wants == ["una ronda seed para mi startup"]


def test_guard_logs_counts_never_text(real_parts, monkeypatch, no_vault, caplog):
    _part1_card(monkeypatch, wants=["una ronda seed para mi startup de fintech"])
    with caplog.at_level("INFO", logger="app.agents.card_guard"):
        agents.build_card(person())
    assert "wants=1" in caplog.text and "ronda" not in caplog.text.lower()


# ---- fix 4: a goal 5-gram across two public fields; fix 5: neutral summary language -------------------------------

def _public_grams(card) -> set:
    from app.agents.conversation import _ngrams, _public_text
    return _ngrams(_public_text(card).split())


def _goal_grams(goal: str) -> set:
    from app.agents.card_guard import _grams
    return _grams(goal)


def test_goal_split_across_two_wants_is_dropped(real_parts, monkeypatch):
    # "levantar una ronda" + "seed para mi startup": each item has under 5 goal words, joined they share a 5-gram.
    _part1_card(monkeypatch, wants=["Meet fintech founders", "levantar una ronda", "seed para mi startup", "Coffee"])
    card = agents.build_card(person())
    assert card.wants == ["Meet fintech founders", "levantar una ronda", "Coffee"]
    assert not _goal_grams(GOAL) & _public_grams(card)


def test_goal_split_across_style_and_wants_is_dropped(real_parts, monkeypatch):
    # _public_text order: summary, style, wants, offers, ask. style ends the gram's first half, wants[0] the rest.
    _part1_card(monkeypatch, style="calm, wants to levantar una", wants=["ronda seed para mi", "Coffee"])
    card = agents.build_card(person())
    assert card.style == "calm, wants to levantar una" and card.wants == ["Coffee"]
    assert not _goal_grams(GOAL) & _public_grams(card)


def test_goal_split_across_offers_and_ask_drops_the_ask_item(real_parts, monkeypatch, with_ask):
    _part1_card(monkeypatch, offers=["Product mentoring", "una ronda seed"], **{"ask": ["para mi startup ya", "Remote"]})
    card = agents.build_card(person())
    assert card.offers == ["Product mentoring", "una ronda seed"] and card.ask == ["Remote"]
    assert not _goal_grams(GOAL) & _public_grams(card)


def test_goal_split_across_summary_and_style_blanks_style(real_parts, monkeypatch):
    _part1_card(monkeypatch, summary="Ana quiere levantar una ronda", style="seed para mi startup")
    card = agents.build_card(person())
    assert card.summary == "Ana quiere levantar una ronda" and card.style == ""


def test_neighbouring_items_without_a_shared_gram_are_kept(real_parts, monkeypatch):
    wants = ["una ronda", "Coffee chats", "seed para mi startup"]
    _part1_card(monkeypatch, wants=wants)
    assert agents.build_card(person()).wants == wants


def test_neutral_summary_in_spanish_for_a_spanish_card(real_parts, monkeypatch):
    _part1_card(monkeypatch, summary="Busca levantar una ronda seed para mi startup de fintech.",
                wants=["Conocer a inversores de la zona", "Socios para el proyecto"], offers=["Mentoría en producto"])
    card = agents.build_card(person(headline="Directora de producto en una fintech"))
    assert card.summary == ("Ana, Directora de producto en una fintech. Busca: Conocer a inversores de la zona; "
                            "Socios para el proyecto. Ofrece: Mentoría en producto.")


def test_neutral_summary_language_detection():
    from app.agents.card_guard import language, neutral_summary
    assert language(["Busca socios para el proyecto"]) == "es"
    assert language(["Looking for a cofounder with the right skills"]) == "en"
    assert language(["", "fintech"]) == "en"                      # tie: English
    assert neutral_summary("Ana", "", ["socios"], ["mentoría"], "", lang="es") == "Ana. Busca: socios. Ofrece: mentoría."
    assert neutral_summary("Ana", "", ["x"], [], "") == "Ana. Looking for: x."


# ---- the stored card carries no vault data (#125 reverted for build_card) ------------------------------------

def test_build_card_never_reads_the_vault(real_parts, no_part1, with_ask, monkeypatch):
    from app.agents import card_guard

    def boom(pid):
        raise AssertionError("build_card must not read the vault")

    monkeypatch.setattr(card_guard, "vault_ask", boom)
    monkeypatch.setattr(card_guard, "_vault_get", lambda: boom)
    assert agents.build_card(person(id="R151")).ask == []
    assert agents.build_card(person(id="R151", extra={"ask": ["Remote only"]})).ask == ["Remote only"]


def test_real_seed_cards_carry_no_vault_ask(real_parts, no_part1, with_ask, monkeypatch):
    """Offline: real seed R151 and R153 with the real kit-seeded vault. The stored card's ask stays empty, so Part 3's
    mediator (use_vault=False) and Part 4's card cache see no vault data."""
    from app.contracts import DEFAULT_EVENT
    from app.matching import vault
    from app.people import load_event_attendees

    monkeypatch.delenv("PART3_STATE", raising=False)
    vault._reset()
    try:
        people = {p.id: p for p in load_event_attendees(DEFAULT_EVENT.id) if p.id in ("R151", "R153")}
        cards = {pid: agents.build_card(p) for pid, p in people.items()}
    finally:
        vault._reset()
    assert set(cards) == {"R151", "R153"}
    assert all(c.ask == [] for c in cards.values())


# ---- vault_ask: reading the vault ------------------------------------------------------------------------------

def test_vault_ask_reads_item_text(monkeypatch):
    from app.agents import card_guard
    entry = types.SimpleNamespace(ask=[types.SimpleNamespace(text="Hiring now"), types.SimpleNamespace(text=3)])
    monkeypatch.setattr(card_guard, "_vault_get", lambda: lambda pid: entry)
    assert card_guard.vault_ask("R151") == ["Hiring now"]


def test_vault_missing_entry_gives_empty(monkeypatch):
    from app.agents import card_guard
    monkeypatch.setattr(card_guard, "_vault_get", lambda: lambda pid: None)
    assert card_guard.vault_ask("R999") == []


def test_vault_read_failure_gives_empty(monkeypatch):
    from app.agents import card_guard

    def boom(pid):
        raise RuntimeError("vault down")

    monkeypatch.setattr(card_guard, "_vault_get", lambda: boom)
    assert card_guard.vault_ask("R151") == []


def test_vault_import_failure_gives_empty(monkeypatch):
    from app.agents import card_guard
    card_guard._vault_get.cache_clear()
    monkeypatch.setitem(sys.modules, "app.matching.vault", None)
    try:
        assert card_guard.vault_ask("R151") == []
    finally:
        card_guard._vault_get.cache_clear()
