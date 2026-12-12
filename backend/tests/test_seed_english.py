"""#322: the live event's seeded people have English public fields, and nothing that reads their Spanish data (secrets,
ask filter, matching rules) gets weaker."""
import re
from types import SimpleNamespace

import pytest

from app.agents import card_guard
from app.agents.ask import normalize
from app.contracts import DEFAULT_EVENT, Person
from app.matching import vault
from app.matching.mediator import card_public_text
from app.people import _seed_originals, agent_card, seed_english

PRIVATE_EXTRA = ("p09_reto_profesional", "p12_mayor_frustracion", "p25_que_te_hace_contestar", "private_motivation",
                 "interaction_preference", "success_criterion", "ask")


@pytest.fixture
def pairs(real_parts):
    """(original, as loaded for the live event) for every seeded person."""
    from app import people
    old, new = _seed_originals(DEFAULT_EVENT.id), people.load_event_attendees(DEFAULT_EVENT.id)
    assert len(old) == len(new) == 82
    return list(zip(old, new))


def test_only_the_public_fields_change(pairs):
    for old, new in pairs:
        assert (new.id, new.display_name, new.source, new.city, new.cv_text) == (
            old.id, old.display_name, old.source, old.city, old.cv_text)
        assert {k: v for k, v in new.extra.items() if k not in ("language", "hobbies")} == {
            k: v for k, v in old.extra.items() if k != "hobbies"}
        # One translation per original item, so a change in the source files cannot go unnoticed.
        assert len(new.interests) == len(old.interests) and len(new.offers) == len(old.offers), new.id


def test_every_seeded_person_has_english_public_fields(pairs):
    for _, p in pairs:
        texts = [p.headline, *p.interests, *p.offers, *p.extra.get("hobbies", [])]
        assert all(t.strip() for t in texts), p.id
        assert not re.search(r"[áéíóúñ¿¡]", " ".join(texts).lower()), p.id
        words = re.sub(r"Cabo de Gata|Camino de Santiago", "", " ".join(texts))        # place names
        assert not set(normalize(words).split()) & card_guard.ES_ONLY, p.id


def test_the_overlay_holds_public_fields_only(pairs):
    rows = seed_english.overlay()
    assert set(rows) == {p.id for _, p in pairs}
    text = normalize(seed_english.ENGLISH_FILE.read_text(encoding="utf-8"))
    for old, _ in pairs:
        assert set(rows[old.id]) - {"hobbies"} == {"headline", "interests", "offers"}
        for key in PRIVATE_EXTRA:
            v = old.extra.get(key) or []
            for private in [v] if isinstance(v, str) else v:
                assert normalize(private) not in text, (old.id, key)


def test_english_fields_never_make_a_secret_public(pairs):
    """The leak filter skips a secret's marker when the person's own card shows it: the translation must not add one."""
    checked = 0
    for old, new in pairs:
        entry = vault.get(old.id)
        es, en = (normalize(card_public_text(agent_card.mock_card(p))) for p in (old, new))
        for secret in entry.secrets if entry else []:
            checked += 1
            if not any(normalize(m) in es for m in secret.markers):
                assert not any(normalize(m) in en for m in secret.markers), (old.id, secret.id)
    assert checked


def test_job_change_still_holds_back_the_target_companies(pairs):
    for old, new in pairs:
        if any(card_guard.points_to_job_change(w) for w in old.interests):
            assert any(card_guard.points_to_job_change(w) for w in new.interests), old.id
        before, after = (card_guard.with_vault_ask(agent_card.mock_card(p)).ask for p in (old, new))
        assert after == before, old.id


@pytest.mark.parametrize("source", ["live", "nova"])
def test_live_and_nova_people_never_get_authored_fields(source):
    p = Person(id="R004", source=source, display_name="X", extra={"language": "en"})
    assert seed_english.in_english(p) is p
    assert not seed_english.wants_english(p)
    if source == "live":
        assert agent_card.user_message(p).endswith("Write this person's agent card.")


def test_the_model_is_asked_for_english(pairs):
    p = pairs[0][1]
    draft = agent_card.CardDraft(summary="I build backends.", wants=["A mentor"], offers=["Mentoring"], style="",
                                 private_goal="", dealbreakers=[])
    calls = []
    client = SimpleNamespace(messages=SimpleNamespace(parse=lambda **kw: calls.append(kw) or SimpleNamespace(
        parsed_output=draft, stop_reason="end_turn", usage=SimpleNamespace(input_tokens=1, output_tokens=1))))
    agent_card.build_with_stats(p, client=client)
    sent = calls[0]["messages"][0]["content"]
    assert "Write every field in English" in sent.split("</person_data>")[1]


def test_the_card_built_in_code_has_no_spanish_summary(pairs):
    for _, p in pairs:
        assert agent_card.mock_card(p).summary == f"{p.display_name}, {p.headline}."


def test_a_reworded_sector_change_still_holds_back_the_target_companies(pairs):
    draft = agent_card.CardDraft(summary="", wants=["Move into digital health"], offers=[], style="", private_goal="",
                                 dealbreakers=[])
    client = SimpleNamespace(messages=SimpleNamespace(parse=lambda **kw: SimpleNamespace(
        parsed_output=draft, stop_reason="end_turn", usage=SimpleNamespace(input_tokens=1, output_tokens=1))))
    movers = [(old, new) for old, new in pairs if "Cambiar de sector" in old.interests]
    assert movers
    for old, new in movers:
        card, _ = agent_card.build_with_stats(new, client=client)
        assert card_guard.points_to_job_change(" ".join(card.wants)), old.id
        assert not any("contacts at" in a for a in card_guard.with_vault_ask(card).ask), old.id


def test_hobbies_are_translated_one_by_one_and_none_is_added(pairs, monkeypatch):
    """The same hobby reads the same on every card: the beer highlights compare them to find what two people share."""
    from app import agents
    monkeypatch.setenv("MOCK_LLM", "1")
    seen: dict[str, str] = {}
    for old, new in pairs:
        es, en = old.extra.get("hobbies", []), new.extra.get("hobbies", [])
        assert len(es) == len(en) and ("hobbies" in seed_english.overlay()[old.id]) == bool(es), old.id
        assert all(seen.setdefault(a, b) == b for a, b in zip(es, en)), old.id
        assert agents.build_card(new).interests == en
    assert len(seen) == len(set(seen.values())) > 0


def test_the_prompt_asks_for_one_language_only(pairs):
    """With the file's own rule still there, a real run wrote R022's whole card in Spanish."""
    from app.people import agent_card
    seeded = pairs[0][1]
    live = Person(id="L1", source="live", display_name="Ana", extra={"language": "en"})
    assert agent_card.LANGUAGE_RULE in agent_card.system_prompt() == agent_card.system_prompt(live)
    assert agent_card.LANGUAGE_RULE not in agent_card.system_prompt(seeded)
    assert agent_card.ENGLISH_RULE in agent_card.system_prompt(seeded)
