"""Task 8: the decide rule, the eval metrics and the eval runner (all with fakes, no key, nothing written into the repo).

`eval/` lives at the repo root and is not a package, so the tests put it on sys.path and import its modules by name.
"""
import json
import sys
from pathlib import Path

import pytest

from app import agents
from app.contracts import AgentCard, Conversation, Turn, Verdict
from app.matching import MATCH_THRESHOLD, MIN_SIDE_VALUE, claude_client, decide
from app.matching.mediator import Score, Words

EVAL_DIR = Path(__file__).resolve().parents[3] / "eval"
sys.path.insert(0, str(EVAL_DIR))

import make_pairs  # noqa: E402
import metrics  # noqa: E402
import pair_rules  # noqa: E402
import run_eval  # noqa: E402

BASE = dict(a_id="a", b_id="b", evidence=[], first_question="q", reasons=[])


class WithOutcome(Verdict):
    """Stand-in for Verdict once #48 adds the field."""
    outcome: str = "yes"


def test_constants_are_frozen():
    assert MATCH_THRESHOLD == 65 and MIN_SIDE_VALUE == 3


def test_outcome_no_is_not_match():
    v = WithOutcome(value_for_a=5, value_for_b=5, dealbreaker_hit=False, outcome="no", **BASE)
    assert not decide(v, "c").is_match
    for ok in ("yes", "yes_if"):
        assert decide(WithOutcome(value_for_a=5, value_for_b=5, dealbreaker_hit=False, outcome=ok, **BASE), "c").is_match


def test_contract_rule_unchanged():
    assert decide(Verdict(value_for_a=4, value_for_b=4, dealbreaker_hit=False, **BASE), "c").is_match
    assert not decide(Verdict(value_for_a=5, value_for_b=1, dealbreaker_hit=False, **BASE), "c").is_match
    assert not decide(Verdict(value_for_a=5, value_for_b=5, dealbreaker_hit=True, **BASE), "c").is_match


def test_threshold_and_min_side_boundaries():
    assert decide(Verdict(value_for_a=3, value_for_b=4, dealbreaker_hit=False, **BASE), "c").score == 70
    assert decide(Verdict(value_for_a=3, value_for_b=4, dealbreaker_hit=False, **BASE), "c").is_match
    assert not decide(Verdict(value_for_a=3, value_for_b=3, dealbreaker_hit=False, **BASE), "c").is_match  # 60 < 65
    assert not decide(Verdict(value_for_a=2, value_for_b=5, dealbreaker_hit=False, **BASE), "c").is_match  # min side 2


def test_score_reports_always_no_baseline():
    pairs = [{"a": "1", "b": "2", "label": True}, {"a": "1", "b": "3", "label": False},
             {"a": "2", "b": "3", "label": False}, {"a": "3", "b": "4", "label": False}]
    predicted = {("1", "2"): True, ("1", "3"): True, ("2", "3"): False, ("3", "4"): False}
    s = metrics.score(pairs, predicted)
    assert s["n"] == 4 and s["tp"] == 1 and s["fp"] == 1 and s["fn"] == 0 and s["tn"] == 2
    assert s["accuracy"] == 0.75 and s["precision"] == 0.5 and s["recall"] == 1.0
    assert s["always_no_accuracy"] == 0.75


def test_score_missing_prediction_counts_as_no_and_empty_precision_is_zero():
    s = metrics.score([{"a": "1", "b": "2", "label": True}], {})
    assert s["fn"] == 1 and s["precision"] == 0.0 and s["recall"] == 0.0 and s["accuracy"] == 0.0


def test_pairs_file_shape():
    rows = json.loads((EVAL_DIR / "pairs.json").read_text(encoding="utf-8"))
    assert len(rows) == 30
    kinds = [r["kind"] for r in rows]
    assert kinds.count("research") == 9 and kinds.count("same_area") == 10 and kinds.count("random") == 11
    assert all(set(r) == {"a", "b", "label", "kind", "label_blind"} and r["label_blind"] is None for r in rows)
    assert all(r["label"] is (r["kind"] == "research") for r in rows)
    assert len({frozenset((r["a"], r["b"])) for r in rows}) == 30


def test_hard_negatives_have_no_private_fit():
    rows = json.loads((EVAL_DIR / "pairs.json").read_text(encoding="utf-8"))
    kit = make_pairs.load_kit()
    for r in rows:
        if r["kind"] == "same_area":
            a, b = kit[r["a"]], kit[r["b"]]
            assert a["area"] == b["area"] and not pair_rules.private_fit(a, b)


def test_make_pairs_is_deterministic_and_matches_the_committed_file():
    committed = json.loads((EVAL_DIR / "pairs.json").read_text(encoding="utf-8"))
    assert make_pairs.build_pairs() == committed == make_pairs.build_pairs()


def test_attribute_rule():
    a = {"area": "X", "p11_conexiones_que_buscas": "mentores de producto", "p22_puede_ayudar": "", "p22_tema_mentoria": ""}
    b = {"area": "Y", "p11_conexiones_que_buscas": "", "p22_puede_ayudar": "", "p22_tema_mentoria": "Mentoría de producto B2B"}
    assert pair_rules.attribute_match(a, b)  # shared word "producto" across p11 and p22
    assert not pair_rules.attribute_match(a, {**b, "p22_tema_mentoria": "cocina"})
    assert pair_rules.attribute_match({**a, "area": "Y"}, {**b, "p22_tema_mentoria": "cocina"})  # same area


# ---- runner, end to end with fakes ----

def fake_ask(model, system, user, schema, max_tokens=8000):
    if schema is Score:
        return Score(value_for_a=5, value_for_b=5, dealbreaker_hit=False, outcome="yes", has_public_topic=True)
    if schema is Words:
        return Words(topic="Sales", reasons=["Both sell"], evidence=[], first_question="What do you sell?")
    raise AssertionError(schema)


@pytest.fixture
def stubbed(real_parts, monkeypatch):
    calls = []

    def converse(a, b, **kw):
        calls.append((a.person_id, b.person_id))
        return Conversation(id="c", a_id=a.person_id, b_id=b.person_id, turns=[Turn(speaker=a.person_id, text="hello")])

    monkeypatch.setattr(claude_client, "ask", fake_ask)
    monkeypatch.setattr(agents, "build_card", lambda p: AgentCard(person_id=p.id, summary=p.display_name, wants=p.interests, offers=p.offers))
    monkeypatch.setattr(agents, "converse", converse)
    return calls


def test_run_eval_end_to_end_on_three_pairs(stubbed, tmp_path):
    pairs = [{"a": "R151", "b": "R153", "label": True, "kind": "research", "label_blind": None},
             {"a": "R001", "b": "R002", "label": False, "kind": "random", "label_blind": None},
             {"a": "R003", "b": "R004", "label": False, "kind": "same_area", "label_blind": None}]
    pairs_path = tmp_path / "pairs.json"
    pairs_path.write_text(json.dumps(pairs), encoding="utf-8")
    out = tmp_path / "results"
    assert run_eval.main(["--methods", "all", "--pairs", str(pairs_path), "--out", str(out), "--date", "2026-12-12"]) == 0
    report = (out / "2026-12-12.md").read_text(encoding="utf-8")
    for name in ("attribute", "mediator_no_vault", "mediator_vault", "full"):
        assert name in report
    assert "Positives were chosen by us from the dataset; n = 30." in report
    assert "n = 3." in report
    assert len(stubbed) == 3
    cache = list((out / "cache").glob("*.json"))
    assert cache
    # a second run reads the cache: no new conversation
    assert run_eval.main(["--methods", "full", "--pairs", str(pairs_path), "--out", str(out), "--date", "2026-12-12"]) == 0
    assert len(stubbed) == 3
    assert not list(EVAL_DIR.glob("results"))  # nothing written into the repo


def test_run_eval_scorer_failure_counts_as_no(stubbed, monkeypatch, tmp_path):
    def boom(*a, **k):
        raise claude_client.LLMError("down")

    monkeypatch.setattr(claude_client, "ask", boom)
    pairs_path = tmp_path / "pairs.json"
    pairs_path.write_text(json.dumps([{"a": "R151", "b": "R153", "label": True, "kind": "research", "label_blind": None}]), encoding="utf-8")
    assert run_eval.main(["--methods", "mediator_vault", "--pairs", str(pairs_path), "--out", str(tmp_path / "r"), "--date", "d"]) == 0
    assert "errors" in (tmp_path / "r" / "d.md").read_text(encoding="utf-8")
