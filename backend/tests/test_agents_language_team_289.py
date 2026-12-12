"""Part 2, #289. An English run never turns Spanish, and a company agent speaks as its team ("we"), never as one person.
Stub client only: never calls Claude."""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from app import agents
from app.agents import conversation, grounding
from app.agents.conversation import LANGUAGE_NOTE, NEUTRAL_LINES, TurnOut
from app.contracts import AgentCard, Person

ROOT = Path(__file__).resolve().parents[2]
COMPANY_AGENTS = [ag for c in json.loads((ROOT / "docs/company-agents/company_agents.json").read_text())["companies"]
                  for ag in c["agents"]]
OK_EN = "We would like to hear what you have built with the team."
EN = AgentCard(person_id="EN", summary="I am a data engineer with 4 years of experience and I build pipelines.",
               wants=["a product team that ships agents"], offers=["Python and SQL"], style="direct")
ES = AgentCard(person_id="ES", summary="Soy abogada en una consultora de Madrid y busco un cambio de sector.",
               wants=["Encontrar mentor para el cambio"], offers=["Revisión de contratos"], style="Cercana y directa")


def company(i=0, **kw) -> AgentCard:
    ag = COMPANY_AGENTS[i]
    return AgentCard(**{"person_id": "CO", **{k: ag[k] for k in ("summary", "wants", "offers", "ask", "style")}, **kw})


class Stub:
    def __init__(self, *texts):
        self.texts, self.calls, self.messages = list(texts), [], self

    def parse(self, **kw):
        self.calls.append(kw)
        text = self.texts.pop(0) if self.texts else OK_EN
        return SimpleNamespace(parsed_output=TurnOut(text=text, decision="undecided"), stop_reason="end_turn",
                               usage=SimpleNamespace(input_tokens=1, output_tokens=1))


def run(a, b, *texts, max_turns=2):
    stub = Stub(*texts)
    return conversation.converse(a, b, max_turns=max_turns, client=stub), stub


# ---- language ------------------------------------------------------------------------------------------------------

def test_the_opener_is_told_the_language_of_its_card():
    _, stub = run(EN, ES)
    assert LANGUAGE_NOTE["en"] in stub.calls[0]["system"] and LANGUAGE_NOTE["en"] in stub.calls[1]["system"]
    _, stub = run(ES, company(), "Busco un cambio de sector y quiero hablar con el equipo.")
    assert LANGUAGE_NOTE["es"] in stub.calls[0]["system"] and LANGUAGE_NOTE["es"] in stub.calls[1]["system"]


@pytest.mark.parametrize("opener", ["Hola.", "OK.", "Hola, mi humano busca un equipo de producto en Madrid."])
def test_a_spanish_or_unclear_opener_does_not_set_the_language_of_an_english_run(opener):
    _, stub = run(EN, ES, opener, opener, max_turns=3)         # the rewrite fails too
    assert all(LANGUAGE_NOTE["en"] in c["system"] for c in stub.calls)


@pytest.mark.parametrize("bad", ["Hola.", "Hola, my human is looking for a team that builds agents.",
                                 "Soy abogada y busco un cambio de sector.",
                                 "My human is a lawyer and she is looking for a mentor. ¿Qué es lo que busca tu equipo?"])
def test_a_spanish_turn_of_an_english_run_is_written_again_once(bad):
    good = "My human is a lawyer and she is looking for a mentor."
    conv, stub = run(EN, ES, OK_EN, bad, good)
    assert [t.text for t in conv.turns] == [OK_EN, good]
    assert len(stub.calls) == 3 and grounding.is_regen(stub.calls[2]["messages"])


def test_names_do_not_make_english_spanish():
    card = AgentCard(person_id="N", wants=["Backend roles"], offers=["Kubernetes"], style="Direct",
                     summary="María de la Cruz, data engineer, ex Banco de España, Universidad Politécnica de Madrid.")
    assert conversation.card_language(card) != "es"
    assert conversation.language_of("Lead engineer at Banco de España, based in Madrid.") == "en"
    text = "My human worked at Banco de España, Universidad de Zaragoza and El Corte Inglés."
    conv, stub = run(EN, ES, text, text)
    assert len(stub.calls) == 2                                # no rewrite


def test_a_spanish_run_stays_spanish():
    es = "Mi humana busca un cambio de sector y puede revisar contratos."
    conv, stub = run(ES, EN, es, es)
    assert [t.text for t in conv.turns] == [es, es] and len(stub.calls) == 2


def test_no_rewrite_when_the_time_is_short(monkeypatch):
    now = [0.0]
    monkeypatch.setattr(conversation, "_clock", lambda: now[0])

    class Slow(Stub):
        def parse(self, **kw):
            now[0] += 36.0 if not self.calls else 0.0           # 9 s of the deadline left
            return super().parse(**kw)

    stub = Slow("Hola.")
    conv = conversation.converse(EN, ES, max_turns=2, client=stub)
    assert conv.turns[0].text == "Hola." and len(stub.calls) == 2


def test_the_neutral_line_is_in_the_language_of_the_run():
    goal = "conseguir financiación semilla de ángeles fintech ibéricos antes de marzo"
    leak = f"Quiero {goal}."
    conv, _ = run(EN, ES.model_copy(update={"private_goal": goal}), OK_EN, leak, leak)
    assert conv.turns[1].text == conversation.NEUTRAL_LINE


# ---- company agents ------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("i", range(len(COMPANY_AGENTS)), ids=[a["display_name"] for a in COMPANY_AGENTS])
def test_every_company_agent_is_told_it_is_a_team(i):
    _, stub = run(EN, company(i))
    assert conversation.TEAM_NOTE not in stub.calls[0]["system"] and conversation.TEAM_NOTE in stub.calls[1]["system"]
    _, stub = run(company(i), EN)
    assert conversation.TEAM_NOTE in stub.calls[0]["system"] and conversation.TEAM_NOTE not in stub.calls[1]["system"]


@pytest.mark.parametrize("card", [EN, ES, EN.model_copy(update={"style": "Speaks as a team player."}),
                                  EN.model_copy(update={"summary": "I lead a hiring team and I speak for my team at events."})])
def test_a_person_is_never_taken_for_a_team(card):
    assert not conversation.speaks_as_team(card)


@pytest.mark.parametrize("bad", ["I think you fit our role.", "My human is hiring engineers and they are in Madrid.",
                                 "Yes, let's meet: I'd like to see the repo."])
def test_a_company_turn_in_the_first_person_singular_is_written_again(bad):
    conv, stub = run(EN, company(), OK_EN, bad, OK_EN)
    assert conv.turns[1].text == OK_EN and len(stub.calls) == 3


@pytest.mark.parametrize("style", [                             # how Haiku rewrote two of these cards in a real run
    "Direct and short, speaking as the Karumi hiring team rather than as one person.",
    "Precise, ambitious and direct, speaking in the first person plural as the hiring team."])
def test_a_card_rewritten_by_the_model_is_still_a_team(style):
    assert conversation.speaks_as_team(EN.model_copy(update={"style": style}))


def test_a_person_may_say_i():
    conv, stub = run(EN, company(), "I think that my human fits the role.")
    assert len(stub.calls) == 2


def test_team_turns_about_ai_and_io_are_not_rewritten():
    _, stub = run(EN, company(), OK_EN, "We build AI agents and we care about I/O in the browser.")
    assert len(stub.calls) == 2


@pytest.mark.parametrize("goal,leak,lang", [
    ("hire three engineers away from a direct competitor", "We want to hire three engineers away from a direct competitor.", "en"),
    ("contratar tres ingenieros de un competidor directo", "Queremos contratar tres ingenieros de un competidor directo.", "es")])
def test_the_neutral_line_of_a_company_says_we(goal, leak, lang):
    opener = EN if lang == "en" else ES
    conv, _ = run(opener, company(private_goal=goal), OK_EN if lang == "en" else "Mi humana busca un equipo.", leak, leak)
    said = conv.turns[1].text
    assert said in NEUTRAL_LINES and said.startswith("We'd" if lang == "en" else "Preferimos")


def test_build_card_keeps_the_team_voice_when_the_card_builder_drops_it(monkeypatch, real_parts):
    ag = COMPANY_AGENTS[0]
    p = Person(id="S", source="live", display_name=ag["display_name"], headline=ag["headline"], cv_text=ag["summary"],
               interests=ag["wants"], offers=ag["offers"], intro_style=ag["style"])
    rewritten = AgentCard(person_id="S", summary="I hire engineers for Karumi.", wants=ag["wants"], offers=ag["offers"],
                          style="Direct and short.")
    monkeypatch.setattr("app.people.agent_card.build_agent_card", lambda person: rewritten)
    assert conversation.speaks_as_team(agents.build_card(p))
    human = p.model_copy(update={"cv_text": EN.summary, "intro_style": "direct"})
    assert agents.build_card(human).style == "Direct and short."
