"""Part 2, A2. Grounding check: claims, unsupported, and the converse modes, with a fake client. Never calls Claude."""
from __future__ import annotations

import json
import logging
import threading
from types import SimpleNamespace

import pytest

from app.agents import calibrate, conversation, grounding
from app.agents.conversation import NEUTRAL_LINE, TurnOut
from app.agents.grounding import claims, unsupported
from app.contracts import AgentCard

GOAL = "Raise a seed round from Iberian fintech angels before March with Sequoia"


def card(**kw) -> AgentCard:
    base = dict(person_id="A1", summary="Ana, product manager in fintech at BBVA, 8 years.",
                wants=["a technical cofounder"], offers=["product mentoring for 3 startups"], style="direct",
                private_goal=GOAL, dealbreakers=["no crypto projects with Binance"], ask=["only free on Saturday"])
    return AgentCard(**{**base, **kw})


def card_b(**kw) -> AgentCard:
    base = dict(person_id="B1", summary="Luis, backend engineer, Python and data.", wants=["an early startup"],
                offers=["technical due diligence"], style="calm", private_goal="Quietly leave my employer for Oxford")
    return AgentCard(**{**base, **kw})


# ---- claims --------------------------------------------------------------------------------------

def test_claims_numbers_spanish():
    text = "Llevo 8 años en producto, he levantado 500k€ para 3 startups con un 20% de margen."
    assert claims(text) == ["8 años", "500k€", "3 startups", "20%"]


def test_claims_numbers_english():
    text = "I have 10 years in fintech, raised $2M and €1.5M, grew revenue 30 percent and hired 12 engineers."
    assert claims(text) == ["10 years", "$2M", "€1.5M", "30 percent", "12 engineers"]


def test_claims_amounts_written_out():
    assert claims("Facturamos 2.000 euros al mes y 3 millones de usuarios.") == ["2.000 euros", "3 millones"]


def test_claims_ignore_bare_numbers_times_and_scheduling():
    assert claims("Nos vemos a las 10:30 durante 20 minutos, o a las 5 pm.") == []
    assert claims("Let's do 15 min on Saturday at 11.") == ["Saturday"]


def test_claims_names_not_at_sentence_start():
    text = "Hola Luis, soy Ana. Trabajé en BBVA y en Banco de España. Google me interesa."
    assert claims(text) == ["Luis", "Ana", "BBVA", "Banco de España"]


def test_claims_multiword_names_and_questions():
    assert claims("I spent time at Google Cloud. ¿Trabajas con Python y SQL?") == ["Google Cloud", "Python", "SQL"]


def test_claims_skip_common_words_pronouns_and_acronyms():
    assert claims("Sí, I'm the CTO, OK? And I'd say the MVP is ready, Hola.") == []


def test_claims_plain_turns_have_none():
    for text in ("Fine, tell me more.", NEUTRAL_LINE, "No, because we need different things.", ""):
        assert claims(text) == []


def test_claims_deduplicate():
    assert claims("I know Acme. You know Acme too, and acme's team.") == ["Acme"]


# ---- unsupported ---------------------------------------------------------------------------------

def test_card_backed_claims_are_supported_with_accents_and_case():
    c = card(summary="Ana, product manager en BBVA y Banco de España, 8 años.")
    assert unsupported("Llevo 8 años en BBVA y antes en Banco de Espana, con bbva.", c) == []


def test_numbers_match_across_languages_and_formats():
    c = card(summary="Ana, 8 years in fintech, raised 500.000 euros.", offers=["mentoring for three startups"])
    assert unsupported("Tengo 8 años y levanté 500k€ para 3 startups.", c) == []
    assert unsupported("Tengo 9 años y levanté 2M€.", c) == ["9 años", "2M€"]


def test_invented_claims_are_flagged_es_and_en():
    c = card()
    assert unsupported("I worked 12 years at Google and raised $5M.", c) == ["12 years", "$5M", "Google"]
    assert unsupported("Llevo 8 años en BBVA, antes en Telefónica.", c) == ["Telefónica"]


def test_repeating_the_other_side_is_fine():
    c = card()
    other = ["Soy Luis, trabajo en Glovo con Python, 4 años, y busco 200k€."]
    mine = "Vale Luis, en Glovo con Python y 4 años: buscas 200k€."
    assert unsupported(mine, c, other) == []
    assert unsupported(mine, c) == ["4 años", "200k€", "Luis", "Glovo", "Python"]


def test_event_name_and_city_are_supported():
    assert unsupported("Great to meet at the Claude Community hackathon here in Madrid with Nova.", card()) == []


def test_private_goal_and_dealbreaker_only_facts_are_flagged():
    c = card()
    assert unsupported("We are talking to Sequoia before March.", c) == ["Sequoia", "March"]
    assert unsupported("We never work with Binance.", c) == ["Binance"]


def test_ask_tier_backs_claims():
    assert unsupported("I am only free on Saturday.", card()) == []
    assert unsupported("I am only free on Saturday.", card(ask=[])) == ["Saturday"]


def test_instruction_never_carries_private_text():
    c = card()
    bad = unsupported("We are talking to Sequoia before March, and Google too.", c)
    line = grounding.instruction(bad, c)
    assert "Google" in line and "Sequoia" not in line and "March" not in line
    only_private = grounding.instruction(["Sequoia"], c)
    assert "Sequoia" not in only_private and grounding.INSTRUCTION in only_private


def test_store_is_bounded_and_locked(monkeypatch):
    monkeypatch.setattr(grounding, "MAX_STORE", 5)
    monkeypatch.setattr(grounding, "_flags", grounding.OrderedDict())
    threads = [threading.Thread(target=grounding.record, args=(f"c{i}", i)) for i in range(20)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(grounding._flags) == 5
    grounding.record("x", 3)
    assert grounding.flags_for("x") == 3 and grounding.flags_for("never") == 0


def test_mode_parsing(monkeypatch):
    monkeypatch.delenv("PART2_GROUNDING", raising=False)
    assert grounding.mode() == "flag"
    for raw, want in (("REGEN", "regen"), ("off", "off"), ("bogus", "flag"), ("", "flag")):
        monkeypatch.setenv("PART2_GROUNDING", raw)
        assert grounding.mode() == want


# ---- converse ------------------------------------------------------------------------------------

INVENTED = "I spent 12 years at Google and raised $5M."
CLEAN = "I do product mentoring; what are you building?"


def reply(text="Fine, tell me more.", decision="undecided", stop="end_turn"):
    return SimpleNamespace(parsed_output=TurnOut(text=text, decision=decision), stop_reason=stop,
                           usage=SimpleNamespace(input_tokens=100, output_tokens=20))


class FakeClient:
    def __init__(self, script=()):
        self.script = list(script)
        self.calls: list[dict] = []
        self.messages = self

    def parse(self, **kwargs):
        self.calls.append(kwargs)
        item = self.script.pop(0) if self.script else reply()
        if callable(item):
            item = item(kwargs)
        return item

    def sent(self, i: int) -> str:
        c = self.calls[i]
        return c["system"] + "\n" + json.dumps(c["messages"], ensure_ascii=False)


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for k in ("PART2_MODEL", "PART2_DEBRIEF", "PART2_CONVERSE_TIMEOUT_S", "PART2_GROUNDING"):
        monkeypatch.delenv(k, raising=False)


def run(script=(), max_turns=2, mode=None, monkeypatch=None, on_turn=None, a=None):
    if mode is not None:
        monkeypatch.setenv("PART2_GROUNDING", mode)
    client = FakeClient(script)
    conv = conversation.converse(a or card(), card_b(), max_turns=max_turns, on_turn=on_turn, client=client)
    return conv, client


def test_flag_mode_counts_and_makes_no_extra_call(monkeypatch, caplog):
    caplog.set_level(logging.INFO, logger="app.agents.conversation")
    seen = []
    conv, client = run([reply(INVENTED), reply()], on_turn=seen.append)
    assert len(client.calls) == 2 and conv.turns[0].text == INVENTED and seen == conv.turns
    assert grounding.flags_for(conv.id) == 3
    line = [r.getMessage() for r in caplog.records if r.getMessage().startswith("converse ")][-1]
    assert "grounding_flags=3" in line and "Google" not in line


def test_regen_makes_one_extra_call_and_keeps_the_second(monkeypatch):
    seen = []
    conv, client = run([reply(INVENTED), reply(CLEAN, "no"), reply()], mode="regen", monkeypatch=monkeypatch,
                       on_turn=seen.append)
    assert len(client.calls) == 3
    assert conv.turns[0].text == CLEAN and seen == conv.turns and len(seen) == 2
    assert grounding.flags_for(conv.id) == 0
    regen = client.calls[1]
    assert regen["system"] == client.calls[0]["system"]
    assert [m["role"] for m in regen["messages"]] == ["user"]
    assert grounding.INSTRUCTION in regen["messages"][-1]["content"] and "Google" in regen["messages"][-1]["content"]
    assert grounding.is_regen(regen["messages"]) and not grounding.is_regen(client.calls[2]["messages"])
    assert INVENTED not in client.sent(2)   # the other side only ever sees the final turn
    assert conv.input_tokens == 300


def test_regen_counts_what_remains_and_runs_the_leak_check(monkeypatch):
    conv, _ = run([reply(INVENTED), reply("Still 12 years at Google."), reply()], mode="regen",
                  monkeypatch=monkeypatch)
    assert conv.turns[0].text == "Still 12 years at Google." and grounding.flags_for(conv.id) == 2
    conv, _ = run([reply(INVENTED), reply(f"Honestly, I want to {GOAL.lower()}."), reply()], mode="regen",
                  monkeypatch=monkeypatch)
    assert conv.turns[0].text == NEUTRAL_LINE and grounding.flags_for(conv.id) == 0


def test_regen_only_for_flagged_turns(monkeypatch):
    _, client = run([reply(CLEAN), reply(INVENTED), reply(CLEAN), reply(), reply()], max_turns=4, mode="regen",
                    monkeypatch=monkeypatch)
    assert len(client.calls) == 5
    assert [grounding.is_regen(c["messages"]) for c in client.calls] == [False, False, True, False, False]


def test_regen_failure_keeps_the_first_version(monkeypatch):
    conv, client = run([reply(INVENTED), reply(stop="refusal"), reply()], mode="regen", monkeypatch=monkeypatch)
    assert len(client.calls) == 3 and conv.turns[0].text == INVENTED and len(conv.turns) == 2
    assert grounding.flags_for(conv.id) == 3


def test_off_skips(monkeypatch):
    conv, client = run([reply(INVENTED), reply()], mode="off", monkeypatch=monkeypatch)
    assert len(client.calls) == 2 and conv.turns[0].text == INVENTED and grounding.flags_for(conv.id) == 0


def test_low_remaining_time_skips_regen(monkeypatch):
    clock = {"t": 0.0}
    monkeypatch.setattr(conversation, "_clock", lambda: clock["t"])
    monkeypatch.setenv("PART2_CONVERSE_TIMEOUT_S", "20")

    def slow(text):
        def item(kwargs):
            clock["t"] += 6
            return reply(text)
        return item

    conv, client = run([slow(CLEAN), slow(INVENTED), slow(CLEAN)], mode="regen", monkeypatch=monkeypatch)
    # turn 2 ends at 12 s of 20: 8 s left < 10, so no regeneration
    assert len(client.calls) == 2 and conv.turns[1].text == INVENTED
    assert grounding.flags_for(conv.id) == 3


def test_private_goal_never_in_the_regen_instruction(monkeypatch):
    leaky = "We are talking to Sequoia before March, and Google."
    conv, client = run([reply(leaky), reply(CLEAN), reply()], mode="regen", monkeypatch=monkeypatch)
    assert len(client.calls) == 3
    sent = client.sent(1)
    for secret in (GOAL, "Sequoia", "March", "Binance", "crypto"):
        assert secret not in sent
    assert "Google" in sent


def test_calibrate_table_has_grounding_column_and_stays_aligned_with_regen(monkeypatch):
    monkeypatch.setenv("PART2_GROUNDING", "regen")
    script = [reply(INVENTED), reply(CLEAN), reply("No, wrong fit.", "no")] + [reply("No, wrong fit.", "no")] * 6
    client = calibrate.RecordingClient(FakeClient(script))
    row = calibrate.run_pair("m", calibrate.PairSpec("A1", "B1"), card(), card_b(), 8, client, False)
    assert len(client.calls) == 4 and client.calls[0] == ("undecided", CLEAN)
    assert row.grounding == 0 and row.turns == 4 and row.end == "decided"
    head = calibrate.table([row]).splitlines()
    assert "grounding" in head[0] and head[2].count("|") == len(calibrate.COLUMNS) + 1
