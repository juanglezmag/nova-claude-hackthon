"""#287: with company agents on the stands, the brief keeps the company's whole name, the first question goes from the
candidate to the stand and is only the question (the web adds "Ask <other>: "), and a candidate-stand brief is in the
candidate's profile language, not the language an agent happened to open with. No model calls."""
import pytest

from app.contracts import AgentCard, Conversation, Person, Turn
from app.interview import routes
from app.interview.writer import Interview
from app.matching import claude_client, mediator
from app.matching.claude_client import LLMError
from app.matching.mediator import (DEFAULT_QUESTIONS, NEUTRAL_NO_REASONS, STAND_QUESTIONS, Score, Words, display_label,
                                   profile_language, stand_of, strip_ask_prefix)
from app.platform import events, parts
from app.platform.store import store

LAURA = AgentCard(person_id="Lc0ffee01", summary="Physics graduate, three years in hospital operations consulting",
                  wants=["an AI product manager role in Madrid"], offers=["operations and product experience"])
PROSPER = AgentCard(person_id="Lc0ffee02", summary="We are Prosper AI's hiring team",
                    wants=["AI product managers with a technical degree"], offers=["AI PM roles in Madrid and Barcelona"])
MARCO = AgentCard(person_id="Lc0ffee03", summary="AI engineer at a startup", wants=["a product partner"],
                  offers=["LLM engineering"])
IDS = (LAURA.person_id, PROSPER.person_id, MARCO.person_id)
# The agent opened with "Hola." and the stand kept talking Spanish: the transcript reads Spanish.
HOLA = Conversation(id="c", a_id=PROSPER.person_id, b_id=LAURA.person_id, turns=[
    Turn(speaker=PROSPER.person_id, text="Hola."),
    Turn(speaker=LAURA.person_id, text="Hi, I am looking for an AI PM role."),
    Turn(speaker=PROSPER.person_id, text="Buscamos AI product managers en Madrid y en Barcelona, con título técnico."),
    Turn(speaker=PROSPER.person_id, text="Para nosotros es muy importante que ya tengas experiencia de producto."),
])
ES = Conversation(id="c", a_id=LAURA.person_id, b_id=MARCO.person_id, turns=[
    Turn(speaker=LAURA.person_id, text="Busco un cofundador técnico para mi proyecto de salud."),
    Turn(speaker=MARCO.person_id, text="Yo soy ingeniero de IA y me interesa mucho la salud."),
])


@pytest.fixture
def people(real_parts):
    store.people[LAURA.person_id] = Person(id=LAURA.person_id, source="live", display_name="Laura Gil",
                                           cv_text="I studied physics and I have worked for three years in operations.")
    store.people[PROSPER.person_id] = Person(id=PROSPER.person_id, source="live", display_name="Prosper AI · Hiring")
    store.people[MARCO.person_id] = Person(id=MARCO.person_id, source="live", display_name="Marco Ruiz")
    yield parts.real("judge", "judge")
    for pid in IDS:
        store.people.pop(pid, None)
    routes._reset()


def fake(monkeypatch, wd=None, outcome="yes", public=True, fail_writer=False):
    calls = []

    def ask(model, system, user, schema, max_tokens=8000):
        calls.append((schema, system, user))
        if schema is Score:
            return Score(value_for_a=4, value_for_b=4, dealbreaker_hit=False, outcome=outcome, has_public_topic=public)
        if fail_writer:
            raise LLMError("x")
        return wd

    monkeypatch.setattr(claude_client, "ask", ask)
    return calls


def words(first_question, reasons=("Laura busca un rol de AI PM",)):
    return Words(topic="AI product management", reasons=list(reasons), evidence=[], first_question=first_question)


def writer_call(calls):
    return next((c[1], c[2]) for c in calls if c[0] is Words)


@pytest.mark.parametrize("name, label", [
    ("Prosper AI · Hiring", "Prosper AI · Hiring"),
    ("Claude Community · Madrid", "Claude Community · Madrid"),
    ("  Karumi  ·  Engineering ", "Karumi · Engineering"),
    ("Laura Gil", "Laura"),
])
def test_company_agents_keep_the_whole_name(name, label):
    store.people["Lx1"] = Person(id="Lx1", source="live", display_name=name)
    try:
        assert display_label(AgentCard(person_id="Lx1", summary="", wants=[], offers=[])) == label
    finally:
        store.people.pop("Lx1", None)


def test_stand_is_the_company_agent_on_either_side(people):
    assert stand_of(LAURA, PROSPER) == PROSPER.person_id
    assert stand_of(PROSPER, LAURA) == PROSPER.person_id
    assert stand_of(LAURA, MARCO) is None


def test_stand_listed_by_the_organiser_counts_without_a_company_name(people, monkeypatch):
    rec = events.record(events.DEFAULT_EVENT.id).model_copy(update={"stands": [MARCO.person_id]})
    monkeypatch.setattr(events, "event_of", lambda pid: "fair")
    monkeypatch.setattr(events, "record", lambda slug: rec if slug == "fair" else None)
    assert stand_of(LAURA, MARCO) == MARCO.person_id
    assert stand_of(PROSPER, MARCO) is None  # two stands: no direction


@pytest.mark.parametrize("a, b", [(PROSPER, LAURA), (LAURA, PROSPER)])
def test_candidate_asks_the_stand_and_only_the_question_is_kept(monkeypatch, people, a, b):
    calls = fake(monkeypatch, words("Laura could ask Prosper AI · Hiring: How many office days do you expect in Barcelona?"))
    v = people(HOLA, a, b)
    system, user = writer_call(calls)
    assert "write.v3" in system
    assert "<question_from>Laura</question_from>\n<question_to>Prosper AI · Hiring</question_to>" in user
    assert "name: Prosper AI · Hiring\n" in user
    assert v.first_question == "How many office days do you expect in Barcelona?"


def test_a_spanish_prefix_the_wrong_way_round_is_stripped_too(monkeypatch, people):
    fake(monkeypatch, words("Prosper AI · Hiring podría preguntar a Laura: ¿Cuántos días de oficina esperáis?"))
    assert people(HOLA, PROSPER, LAURA).first_question == "¿Cuántos días de oficina esperáis?"


def test_english_profile_and_hola_give_an_english_brief(monkeypatch, people):
    assert mediator.conversation_language(HOLA) == "es"  # the transcript alone would pick Spanish
    assert profile_language(LAURA) == "en"
    calls = fake(monkeypatch, words(""))
    v = people(HOLA, PROSPER, LAURA)
    assert "<language>English</language>" in writer_call(calls)[1]
    assert v.first_question == STAND_QUESTIONS["en"]  # writer gave none: the English stand question
    fake(monkeypatch, public=False)
    assert people(HOLA, PROSPER, LAURA).first_question == STAND_QUESTIONS["en"]


def test_english_profile_gets_the_english_neutral_no(monkeypatch, people):
    fake(monkeypatch, outcome="no", fail_writer=True)
    assert people(HOLA, PROSPER, LAURA).reasons == [NEUTRAL_NO_REASONS["en"]]
    calls = fake(monkeypatch, Words(topic="", reasons=[], evidence=[], first_question=""), outcome="no")
    assert people(HOLA, PROSPER, LAURA).reasons == [NEUTRAL_NO_REASONS["en"]]
    assert "<language>English</language>" in writer_call(calls)[1]


def test_declared_and_interview_language_come_before_the_cv(people):
    store.people[LAURA.person_id] = store.people[LAURA.person_id].model_copy(update={"extra": {"language": "es-ES"}})
    assert profile_language(LAURA) == "es"
    store.people[LAURA.person_id] = store.people[LAURA.person_id].model_copy(update={"extra": {}})
    routes._ensure()
    routes._interviews["i1"] = Interview(id="i1", person_id=LAURA.person_id, language="es", started_at=1.0)
    assert profile_language(LAURA) == "es"
    routes._interviews["i2"] = Interview(id="i2", person_id=LAURA.person_id, language="en", started_at=2.0)
    assert profile_language(LAURA) == "en"  # the latest interview


def test_profile_with_no_signal_falls_back_to_the_conversation(monkeypatch, people):
    store.people[LAURA.person_id] = Person(id=LAURA.person_id, source="live", display_name="Laura Gil")
    blank = AgentCard(person_id=LAURA.person_id, summary="", wants=[], offers=[])
    assert profile_language(blank) is None
    fake(monkeypatch, public=False)
    assert people(HOLA, PROSPER, blank).first_question == STAND_QUESTIONS["es"]


def test_pair_without_a_stand_is_unchanged_apart_from_the_prefix(monkeypatch, people):
    calls = fake(monkeypatch, words("Laura podría preguntar a Marco: ¿qué te interesa de la salud?"))
    v = people(ES, LAURA, MARCO)
    user = writer_call(calls)[1]
    assert "<question_from>" not in user and "<language>" not in user
    assert v.first_question == "¿qué te interesa de la salud?"
    fake(monkeypatch, public=False)
    assert people(ES, LAURA, MARCO).first_question == DEFAULT_QUESTIONS["es"]


def test_v2_switch_still_works(monkeypatch, people):
    monkeypatch.setenv("PART3_WRITE_PROMPT", "v2")
    calls = fake(monkeypatch, words("Laura could ask Prosper AI · Hiring: How do you interview?"))
    v = people(HOLA, PROSPER, LAURA)
    system, user = writer_call(calls)
    assert "write.v2" in system and "<question_from>" not in user and "<language>" not in user
    assert v.first_question == "How do you interview?"


@pytest.mark.parametrize("text, question", [
    ("Lucía could ask Marco: What are you building?", "What are you building?"),
    ("Lucía podría preguntar a Marco: ¿Qué construyes?", "¿Qué construyes?"),
    ("Ask Claude Community · Madrid: How do I help with meetups?", "How do I help with meetups?"),
    ("Pregúntale a Nova · Talent: ¿Tenéis algo abierto?", "¿Tenéis algo abierto?"),
    ("Pregunta a Marco: ¿qué haces?", "¿qué haces?"),
    ("¿Cómo trabajáis: en remoto o en oficina?", "¿Cómo trabajáis: en remoto o en oficina?"),
    ("What do you ask candidates: a test or a talk?", "What do you ask candidates: a test or a talk?"),
    ("What are you focusing on this quarter?", "What are you focusing on this quarter?"),
])
def test_strip_ask_prefix(text, question):
    assert strip_ask_prefix(text) == question
