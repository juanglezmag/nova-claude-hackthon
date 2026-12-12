"""#203: reasons name the two people (never A/B, roles not swapped) and a "no" always carries a reason. No model calls."""
import pytest

from app.contracts import AgentCard, Conversation, Person, Turn
from app.interview.card import CardItem, Evidence, InterviewCard
from app.matching import claude_client, mediator, vault
from app.matching.claude_client import LLMError
from app.matching.mediator import NEUTRAL_NO_REASON, NEUTRAL_NO_REASONS, Score, Words, conversation_language, display_label, name_labels
from app.platform import parts
from app.platform.store import store

# The case from the issue: the reader (A) is the PM, B is the AI engineer.
PM = AgentCard(person_id="P1", summary="Product manager in fintech", wants=["a technical cofounder"], offers=["product strategy"])
ENG = AgentCard(person_id="P2", summary="AI engineer at a startup", wants=["a product partner"], offers=["LLM engineering"])
CONV = Conversation(id="c", a_id="P1", b_id="P2", turns=[
    Turn(speaker="P1", text="Soy product manager y busco un cofundador técnico."),
    Turn(speaker="P2", text="Soy ingeniero de IA, aunque ya tengo socio en otro proyecto."),
])


@pytest.fixture
def judge(real_parts):
    store.people["P1"] = Person(id="P1", source="live", display_name="Lucía Gómez", headline="PM, fintech")
    store.people["P2"] = Person(id="P2", source="live", display_name="Marco Ruiz", headline="AI engineer")
    yield parts.real("judge", "judge")
    store.people.pop("P1", None)
    store.people.pop("P2", None)


def fake(monkeypatch, sc, wd=None, fail_writer=False):
    calls = []

    def ask(model, system, user, schema, max_tokens=8000):
        calls.append((schema, system, user, model))
        if schema is Score:
            return sc
        if fail_writer:
            raise LLMError("x")
        return wd

    monkeypatch.setattr(claude_client, "ask", ask)
    return calls


def score(outcome="yes", a=4, b=4, public=True):
    return Score(value_for_a=a, value_for_b=b, dealbreaker_hit=False, outcome=outcome, has_public_topic=public)


def words(reasons, topic="Producto con IA", first_question="Lucía could ask Marco: ¿qué estás construyendo?"):
    return Words(topic=topic, reasons=reasons, evidence=[], first_question=first_question)


def test_writer_gets_first_names_and_the_v3_prompt(monkeypatch, judge):
    calls = fake(monkeypatch, score(), words(["Lucía busca un cofundador técnico"]))
    judge(CONV, PM, ENG)
    system, user = next((c[1], c[2]) for c in calls if c[0] is Words)
    assert "person: P1\nname: Lucía\n" in user and "person: P2\nname: Marco\n" in user
    assert "Gómez" not in user and "write.v3" in system and "Never swap roles" in system


def test_person_labels_become_names_with_the_right_roles(monkeypatch, judge):
    fake(monkeypatch, score(), words(
        ["Persona A es product manager y Persona B es ingeniero de IA", "Persona A busca un cofundador técnico"],
        first_question="Person A could ask Person B: ¿qué construyes?"))
    v = judge(CONV, PM, ENG)
    assert v.reasons == ["Producto con IA", "Lucía es product manager y Marco es ingeniero de IA", "Lucía busca un cofundador técnico"]
    assert v.first_question == "¿qué construyes?"  # #287: only the question, the web adds "Ask <other>: "
    assert not any("Persona A" in t or "Person B" in t for t in [*v.reasons, v.first_question])


@pytest.mark.parametrize("text, expected", [
    ("Persona A busca un cofundador", "Lucía busca un cofundador"),
    ("Le interesa a person B", "Le interesa a Marco"),
    ("Person A and Persona B", "Lucía and Marco"),
    ("Buen foco. A Lucía le interesa", "Buen foco. A Lucía le interesa"),  # Spanish preposition after a full stop
    ("plan B es bueno", "plan B es bueno"),
    ("Juega en la Serie A", "Juega en la Serie A"),
    ("A ambos les interesa la IA", "A ambos les interesa la IA"),
    ("A good fit on AI products", "A good fit on AI products"),
    ("Personal A-team", "Personal A-team"),
])
def test_name_labels_only_replaces_person_labels(text, expected):
    assert name_labels(text, "Lucía", "Marco") == expected


def test_no_carries_public_reasons_with_names(monkeypatch, judge):
    calls = fake(monkeypatch, score("no", 1, 1), words(["Persona B ya tiene socio en otro proyecto"], first_question=""))
    v = judge(CONV, PM, ENG)
    assert v.outcome == "no" and v.reasons == ["Marco ya tiene socio en otro proyecto"] and v.first_question == ""
    assert "<outcome>no</outcome>" in next(c[2] for c in calls if c[0] is Words)


def test_no_reasons_use_haiku_and_matches_keep_sonnet(monkeypatch, judge):
    calls = fake(monkeypatch, score("no", 1, 1), words(["Buscan cosas distintas"], first_question=""))
    judge(CONV, PM, ENG)
    assert next(c[3] for c in calls if c[0] is Words) == claude_client.HAIKU
    calls = fake(monkeypatch, score(), words(["Lucía busca un cofundador técnico"]))
    judge(CONV, PM, ENG)
    assert next(c[3] for c in calls if c[0] is Words) == claude_client.SONNET


def test_neutral_line_follows_the_conversation_language(monkeypatch, judge):
    english = Conversation(id="c", a_id="P1", b_id="P2", turns=[
        Turn(speaker="P1", text="I am a product manager looking for a technical cofounder."),
        Turn(speaker="P2", text="I already have a partner, but good luck with the search."),
    ])
    assert conversation_language(english) == "en" and conversation_language(CONV) == "es"
    fake(monkeypatch, score("no", 1, 1), words([], topic="", first_question=""))
    assert judge(english, PM, ENG).reasons == [NEUTRAL_NO_REASONS["en"]]
    assert judge(CONV, PM, ENG).reasons == [NEUTRAL_NO_REASONS["es"]] == [NEUTRAL_NO_REASON]


@pytest.mark.parametrize("case", ["empty", "writer_fails", "all_leak"])
def test_no_with_nothing_public_gets_the_neutral_line(monkeypatch, judge, case):
    if case == "all_leak":
        vault.put_card(InterviewCard(person_id="P2", items=[CardItem(
            id="s1", tier="secret", category="goal", text="leaving for zorblax", markers=["zorblax"],
            evidence=[Evidence(quote="leaving for zorblax")])]), public_text="pub")
        fake(monkeypatch, score("no", 1, 1), words(["Marco se va a zorblax"], first_question=""))
    else:
        fake(monkeypatch, score("no", 1, 1), words([], topic="", first_question=""), fail_writer=case == "writer_fails")
    v = judge(CONV, PM, ENG)
    assert v.outcome == "no" and v.reasons == [NEUTRAL_NO_REASON]


def test_no_writer_never_sees_secrets(monkeypatch, judge):
    vault.put_card(InterviewCard(person_id="P2", items=[CardItem(
        id="s1", tier="secret", category="goal", text="leaving for zorblax", markers=["zorblax"],
        evidence=[Evidence(quote="leaving for zorblax")])]), public_text="pub")
    calls = fake(monkeypatch, score("no", 1, 1), words(["Buscan cosas distintas"], first_question=""))
    judge(CONV, PM, ENG.model_copy(update={"private_goal": "quietly join zorblax", "dealbreakers": ["no fintech"]}))
    w = next(c[1] + c[2] for c in calls if c[0] is Words).lower()
    assert "zorblax" not in w and "no fintech" not in w


def test_scorer_failure_keeps_empty_reasons(monkeypatch, judge):
    """pipeline._fallback_verdict reads 0/0 with no reasons as a failure and does not cache it; no neutral line here."""
    def boom(*a, **k):
        raise LLMError("x")
    monkeypatch.setattr(claude_client, "ask", boom)
    v = judge(CONV, PM, ENG)
    assert (v.value_for_a, v.value_for_b, v.reasons, v.outcome) == (0, 0, [], "no")


def test_same_first_name_gets_surname_initials(monkeypatch, judge):
    store.people["P2"] = Person(id="P2", source="live", display_name="Lucía Ruiz", headline="AI engineer")
    calls = fake(monkeypatch, score(), words(["Persona A busca socio y Persona B lo es"]))
    v = judge(CONV, PM, ENG)
    user = next(c[2] for c in calls if c[0] is Words)
    assert "name: Lucía G.\n" in user and "name: Lucía R.\n" in user
    assert v.reasons[1] == "Lucía G. busca socio y Lucía R. lo es"


def test_display_label_falls_back_to_headline_then_id():
    store.people["Q1"] = Person(id="Q1", source="live", display_name="", headline="Founder, climate")
    try:
        assert display_label(AgentCard(person_id="Q1", summary="", wants=[], offers=[])) == "Founder, climate"
        assert display_label(AgentCard(person_id="Q404", summary="", wants=[], offers=[])) == "Q404"
    finally:
        store.people.pop("Q1", None)


def test_write_prompt_switch(monkeypatch):
    assert mediator.write_prompt_version() == "v3"
    monkeypatch.setenv("PART3_WRITE_PROMPT", "v2")
    assert mediator.write_prompt_version() == "v2"
    monkeypatch.setenv("PART3_WRITE_PROMPT", "v1")
    assert mediator.write_prompt_version() == "v1"
    monkeypatch.setenv("PART3_WRITE_PROMPT", "nope")
    assert mediator.write_prompt_version() == "v3"
