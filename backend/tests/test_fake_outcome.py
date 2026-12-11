"""The fake judge says yes (contract outcome, #74): once Part 3's decide reads outcome (#101), mock pairs still match."""
from app import matching
from app.contracts import AgentCard, Conversation
from app.platform import fakes


def test_fake_judge_sets_outcome_yes():
    a, b = AgentCard(person_id="a", summary="a", wants=[], offers=[]), AgentCard(person_id="b", summary="b", wants=[], offers=[])
    v = fakes.judge(Conversation(id="c", a_id="a", b_id="b", turns=[]), a, b)
    assert v.outcome == "yes"


def test_a_fake_verdict_is_a_match_for_decide():
    a, b = AgentCard(person_id="a", summary="a", wants=[], offers=[]), AgentCard(person_id="b", summary="b", wants=[], offers=[])
    v = fakes.judge(Conversation(id="c", a_id="a", b_id="b", turns=[]), a, b)
    assert matching.decide(v, "c").is_match
