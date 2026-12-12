"""QA #267 F4: the writer keeps the real names, never shows raw ids, opens in the conversation's language, and the leak
filter does not drop a reason for a word the person made public themselves. No model calls."""
import pytest

from app.contracts import AgentCard, Conversation, Person, Turn
from app.interview.card import CardItem, Evidence, InterviewCard
from app.matching import claude_client, vault
from app.matching.leak import find_leaks
from app.matching.mediator import DEFAULT_QUESTIONS, Score, Words, name_ids
from app.platform import parts
from app.platform.store import store

QA = AgentCard(person_id="Ld5c2191a", summary="Headhunter tech en Madrid, busco perfiles de IA",
               wants=["ingenieros de IA"], offers=["contactos con empresas SaaS"])
AL = AgentCard(person_id="Lb0d3e192", summary="Ingeniero de IA", wants=["cambiar a una empresa SaaS"], offers=["LLMs"])
ES = Conversation(id="c", a_id=QA.person_id, b_id=AL.person_id, turns=[
    Turn(speaker=QA.person_id, text="Soy headhunter y busco perfiles de IA para empresas SaaS."),
    Turn(speaker=AL.person_id, text="Yo quiero cambiar a una empresa SaaS, me interesa mucho."),
])
EN = Conversation(id="c", a_id=QA.person_id, b_id=AL.person_id, turns=[
    Turn(speaker=QA.person_id, text="I am a headhunter and I am looking for AI people."),
    Turn(speaker=AL.person_id, text="I am an AI engineer and I want to move to a SaaS company."),
])


@pytest.fixture
def judge(real_parts):
    store.people[QA.person_id] = Person(id=QA.person_id, source="live", display_name="QA Test 1")
    store.people[AL.person_id] = Person(id=AL.person_id, source="live", display_name="Álvaro Torró")
    yield parts.real("judge", "judge")
    for pid in (QA.person_id, AL.person_id):
        store.people.pop(pid, None)


def fake(monkeypatch, wd, public=True):
    calls = []

    def ask(model, system, user, schema, max_tokens=8000):
        calls.append((schema, system, user))
        if schema is Score:
            return Score(value_for_a=4, value_for_b=5, dealbreaker_hit=False, outcome="yes", has_public_topic=public)
        return wd

    monkeypatch.setattr(claude_client, "ask", ask)
    return calls


def words(reasons, topic="Talento de IA", first_question=""):
    return Words(topic=topic, reasons=reasons, evidence=[], first_question=first_question)


def secret_for(pid, marker):
    vault.put_card(InterviewCard(person_id=pid, items=[CardItem(
        id="s1", tier="secret", category="goal", text=f"secret about {marker}", markers=[marker],
        evidence=[Evidence(quote=f"secret about {marker}")])]), public_text="pub")


def test_unusual_name_is_given_as_is_and_the_prompt_has_no_example_names(monkeypatch, judge):
    calls = fake(monkeypatch, words(["QA busca perfiles de IA"]))
    judge(ES, QA, AL)
    system, user = next((c[1], c[2]) for c in calls if c[0] is Words)
    assert "name: QA\n" in user and "name: Álvaro\n" in user
    assert "Lucía" not in system and "Marco" not in system
    assert "Use exactly the name given in `name:`" in system and "Never mix languages in one field" in system


def test_raw_ids_in_the_writer_text_become_names(monkeypatch, judge):
    fake(monkeypatch, words(["Ld5c2191a solo contrata perfiles de IA", "Lb0d3e192 busca cambiar a una empresa SaaS"],
                            topic="Lb0d3e192 y Ld5c2191a: IA", first_question="Lb0d3e192 podría preguntar a Ld5c2191a: ¿qué buscas?"))
    v = judge(ES, QA, AL)
    assert v.reasons == ["Álvaro y QA: IA", "QA solo contrata perfiles de IA", "Álvaro busca cambiar a una empresa SaaS"]
    assert v.first_question == "¿qué buscas?"  # #287: the "X podría preguntar a Y:" prefix is stripped


def test_name_ids_only_touches_known_ids():
    store.people["R151"] = Person(id="R151", source="dataset", display_name="Elena Sanz")
    try:
        assert name_ids("R151 y Lb0d3e192", {"Lb0d3e192": "Álvaro"}) == "Elena y Álvaro"
        assert name_ids("Un S999 no conocido, R2D2 y Lacabada", {}) == "Un S999 no conocido, R2D2 y Lacabada"
    finally:
        store.people.pop("R151", None)


@pytest.mark.parametrize("conv, lang", [(ES, "es"), (EN, "en")])
def test_default_question_follows_the_conversation_language(monkeypatch, judge, conv, lang):
    fake(monkeypatch, words([]), public=False)  # no public topic: the judge uses the default question
    assert judge(conv, QA, AL).first_question == DEFAULT_QUESTIONS[lang]
    fake(monkeypatch, words(["QA busca perfiles de IA"], first_question=""))  # writer gave none
    assert judge(conv, QA, AL).first_question == DEFAULT_QUESTIONS[lang]


def test_marker_that_is_in_the_owners_public_card_keeps_the_reason(monkeypatch, judge):
    """The score-90 pair kept one reason: "headhunter" was a secret marker and also in the person's own public summary."""
    secret_for(QA.person_id, "headhunter")
    fake(monkeypatch, words(["QA es headhunter tech y busca perfiles de IA", "Álvaro quiere cambiar a una empresa SaaS"]))
    v = judge(ES, QA, AL)
    assert v.reasons == ["Talento de IA", "QA es headhunter tech y busca perfiles de IA",
                         "Álvaro quiere cambiar a una empresa SaaS"]


def test_a_real_secret_is_still_scrubbed(monkeypatch, judge):
    secret_for(AL.person_id, "zorblax")
    fake(monkeypatch, words(["Álvaro se va a zorblax", "QA busca perfiles de IA"]))
    assert judge(ES, QA, AL).reasons == ["Talento de IA", "QA busca perfiles de IA"]


def test_own_public_text_only_covers_its_owner():
    e = vault.VaultEntry(person_id="X1", secrets=[CardItem(id="s1", tier="secret", category="goal", text="t",
                                                            markers=["zorblax"])])
    assert find_leaks("se va a zorblax", [e], {"X1": "trabaja en zorblax"}) == []
    assert find_leaks("se va a zorblax", [e], {"X2": "trabaja en zorblax"}) == ["X1:s1"]
