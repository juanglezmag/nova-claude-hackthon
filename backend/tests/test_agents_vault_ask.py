"""Part 2. Vault ask items reach only the agents' own prompts (agents.converse), never the stored card, and never an
item that hints at one of the person's secrets. No model call: conversation.converse is replaced by a fake that
captures the cards it is given."""
import sys
import types

import pytest

from app import agents
from app.agents import card_guard, conversation
from app.contracts import AgentCard, Conversation

P1 = "app.people.agent_card"
GOAL = "Quiero levantar una ronda seed para mi startup de fintech este año"


def item(text, category="other", tier="ask", id="x", markers=()):
    return types.SimpleNamespace(id=id, text=text, category=category, tier=tier, markers=list(markers))


def entry(ask, secrets=()):
    return types.SimpleNamespace(ask=list(ask), secrets=list(secrets))


@pytest.fixture
def vault_entry(monkeypatch):
    """Point vault_ask at a fake vault: set `holder["entry"]` in the test."""
    holder = {"entry": None}
    monkeypatch.setattr(card_guard, "_vault_get", lambda: lambda pid: holder["entry"])
    return holder


@pytest.fixture
def captured(monkeypatch):
    """Replace the real conversation loop: record the cards and return an empty conversation."""
    seen = []

    def fake(a, b, max_turns=8, on_turn=None, **kw):
        seen.append((a, b, max_turns, on_turn))
        return Conversation(id="c1", a_id=a.person_id, b_id=b.person_id, turns=[])

    monkeypatch.setattr(conversation, "converse", fake)
    return seen


def card(**kw) -> AgentCard:
    base = dict(person_id="R1", summary="Ana, product manager.", wants=["Meet founders"], offers=["Mentoring"],
                style="calm")
    return AgentCard(**{**base, **kw})


# ---- vault_ask: what can hint at a secret ----------------------------------------------------------------------

def test_no_secrets_keeps_every_ask_item(vault_entry):
    vault_entry["entry"] = entry([item("Hiring now", "offer"), item("would like contacts at: Lumio", "goal")])
    assert card_guard.vault_ask("R151") == ["Hiring now", "would like contacts at: Lumio"]


def test_job_change_secret_drops_goal_items(vault_entry):
    secret = item("Quietly open to a job change", "goal", tier="secret", id="job_change")
    vault_entry["entry"] = entry([item("would like contacts at: Lumio", "goal"), item("Only Tuesdays", "timing")],
                                 [secret])
    assert card_guard.vault_ask("R153") == ["Only Tuesdays"]


def test_job_change_drops_goal_items_whatever_its_category(vault_entry):
    secret = item("open to a move", "other", tier="secret", id="job_change")
    vault_entry["entry"] = entry([item("would like contacts at: Lumio", "goal"), item("Only Tuesdays", "timing")],
                                 [secret])
    assert card_guard.vault_ask("R153") == ["Only Tuesdays"]


def test_secret_category_drops_ask_items_of_that_category(vault_entry):
    secret = item("Hiring now", "offer", tier="secret", id="hiring")
    vault_entry["entry"] = entry([item("Can intro to my team", "offer"), item("would like contacts at: Lumio", "goal")],
                                 [secret])
    assert card_guard.vault_ask("R172") == ["would like contacts at: Lumio"]


def test_secret_marker_in_the_text_drops_the_item(vault_entry):
    secret = item("Selling the company", "other", tier="secret", markers=["vender la empresa"])
    vault_entry["entry"] = entry([item("Pregúntame si quiero VENDER la empresa", "timing"), item("Remote", "constraint")],
                                 [secret])
    assert card_guard.vault_ask("R9") == ["Remote"]


def test_non_ask_tier_items_are_dropped(vault_entry):
    vault_entry["entry"] = entry([item("A secret", tier="secret"), item("Remote")])
    assert card_guard.vault_ask("R9") == ["Remote"]


def test_real_seed_vault_ask(monkeypatch):
    """Offline, the real kit-seeded vault: R153 (job_change secret) loses its target companies; R151 keeps both."""
    from app.matching import vault

    monkeypatch.delenv("PART3_STATE", raising=False)
    vault._reset()
    try:
        r151, r153 = card_guard.vault_ask("R151"), card_guard.vault_ask("R153")
        assert [i.category for i in vault.get("R153").ask] == ["goal"]          # the item exists in the vault
    finally:
        vault._reset()
    assert r153 == []
    assert "Hiring now" in r151 and any(t.startswith("would like contacts at") for t in r151)


# ---- with_vault_ask: the conversation copy -----------------------------------------------------------------------

def test_empty_ask_is_filled_on_a_copy(vault_entry):
    vault_entry["entry"] = entry([item("Hiring now", "offer")])
    original = card()
    out = card_guard.with_vault_ask(original)
    assert out.ask == ["Hiring now"] and original.ask == [] and out is not original
    assert out.model_dump(exclude={"ask"}) == original.model_dump(exclude={"ask"})


def test_own_ask_wins_over_the_vault(vault_entry):
    vault_entry["entry"] = entry([item("Hiring now", "offer")])
    assert card_guard.with_vault_ask(card(ask=["Remote only"])).ask == ["Remote only"]


def test_vault_items_with_goal_wording_are_dropped(vault_entry):
    vault_entry["entry"] = entry([item(GOAL), item("Mi meta: levantar una ronda seed para mi startup"), item("Remote")])
    assert card_guard.with_vault_ask(card(private_goal=GOAL)).ask == ["Remote"]


def test_vault_item_forming_a_goal_gram_with_offers_is_dropped(vault_entry):
    vault_entry["entry"] = entry([item("seed para mi startup"), item("Remote")])
    c = card(private_goal=GOAL, offers=["Mentoring", "levantar una ronda"])
    out = card_guard.with_vault_ask(c)
    # "...levantar una ronda" + "seed para mi startup" would join into a goal 5-gram: the ask item goes, offers stay.
    assert out.ask == ["Remote"] and out.offers == c.offers


def test_no_vault_entry_gives_a_plain_copy(vault_entry):
    original = card()
    out = card_guard.with_vault_ask(original)
    assert out == original and out is not original


# ---- agents.converse ---------------------------------------------------------------------------------------------

def test_converse_passes_copies_and_never_mutates_the_callers_cards(real_parts, vault_entry, captured):
    vault_entry["entry"] = entry([item("Hiring now", "offer")])
    a, b = card(person_id="A"), card(person_id="B", ask=["Remote only"])
    before = (a.model_dump(), b.model_dump())
    turns = []
    agents.converse(a, b, max_turns=4, on_turn=turns.append)
    (ca, cb, max_turns, on_turn), = captured
    assert ca is not a and cb is not b
    assert ca.ask == ["Hiring now"] and cb.ask == ["Remote only"]
    assert (a.model_dump(), b.model_dump()) == before and a.ask == []
    assert max_turns == 4 and on_turn == turns.append


def test_real_seed_converse_cards(real_parts, captured, monkeypatch):
    """Offline: real seed R151 (recruiter) and R153 (job_change secret), real build_card (in-code card), real vault.
    R153's agent must not get its target companies (that reveals the job search to R151); R151 keeps "Hiring now"."""
    from app.contracts import DEFAULT_EVENT
    from app.matching import vault
    from app.people import load_event_attendees

    monkeypatch.setitem(sys.modules, P1, None)      # the in-code card: no Part 1 model call
    monkeypatch.delenv("PART3_STATE", raising=False)
    vault._reset()
    try:
        people = {p.id: p for p in load_event_attendees(DEFAULT_EVENT.id) if p.id in ("R151", "R153")}
        r151, r153 = agents.build_card(people["R151"]), agents.build_card(people["R153"])
        stored = (r151.model_dump(), r153.model_dump())
        agents.converse(r151, r153)
    finally:
        vault._reset()
    (ca, cb, _, _), = captured
    assert ca.person_id == "R151" and cb.person_id == "R153"
    assert "Hiring now" in ca.ask
    assert not any("contacts at" in x.lower() for x in cb.ask)
    assert (r151.model_dump(), r153.model_dump()) == stored and r151.ask == [] and r153.ask == []
