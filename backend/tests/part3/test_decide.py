"""Task 8: the decide rule, the eval metrics and the eval runner (all with fakes, no key, nothing written into the repo).

`eval/` lives at the repo root and is not a package, so the tests put it on sys.path and import its modules by name.
"""
import json
import sys
from pathlib import Path

import pytest

from app import agents
from app.contracts import AgentCard, Conversation, Turn, Verdict
from app.interview.card import CardItem
from app.matching import MATCH_THRESHOLD, MIN_SIDE_VALUE, build_verdict, claude_client, decide
from app.matching.vault import VaultEntry
from app.matching.mediator import Score, Words

EVAL_DIR = Path(__file__).resolve().parents[3] / "eval"
sys.path.insert(0, str(EVAL_DIR))

import eval_metrics as metrics  # noqa: E402
import eval_rules as rules  # noqa: E402
import make_pairs  # noqa: E402
import run_eval  # noqa: E402

BASE = dict(a_id="a", b_id="b", evidence=[], first_question="q", reasons=[])


def test_constants():
    """Changed from 65 / 3 after measuring (#154); state that whenever an eval table is shown."""
    assert MATCH_THRESHOLD == 60 and MIN_SIDE_VALUE == 2


def test_outcome_no_is_not_match():
    v = Verdict(value_for_a=5, value_for_b=5, dealbreaker_hit=False, outcome="no", **BASE)
    assert not decide(v, "c").is_match
    for ok in ("yes", "yes_if"):
        assert decide(Verdict(value_for_a=5, value_for_b=5, dealbreaker_hit=False, outcome=ok, **BASE), "c").is_match


def test_omitted_outcome_is_no_opinion_but_explicit_no_rejects():
    implicit = Verdict(value_for_a=4, value_for_b=4, dealbreaker_hit=False, **BASE)
    assert implicit.outcome == "no" and decide(implicit, "c").is_match  # default "no" is not the scorer's opinion
    explicit = Verdict(value_for_a=4, value_for_b=4, dealbreaker_hit=False, outcome="no", **BASE)
    assert not decide(explicit, "c").is_match
    reloaded = Verdict.model_validate(explicit.model_dump())
    assert not decide(reloaded, "c").is_match  # a round trip keeps the outcome explicit


def test_contract_rule_unchanged():
    assert decide(Verdict(value_for_a=4, value_for_b=4, dealbreaker_hit=False, **BASE), "c").is_match
    assert not decide(Verdict(value_for_a=5, value_for_b=1, dealbreaker_hit=False, **BASE), "c").is_match
    assert not decide(Verdict(value_for_a=5, value_for_b=5, dealbreaker_hit=True, **BASE), "c").is_match


def _match(a, b, **kw):
    return decide(Verdict(value_for_a=a, value_for_b=b, dealbreaker_hit=False, **{**BASE, **kw}), "c")


def test_threshold_and_min_side_boundaries():
    assert _match(3, 4).score == 70 and _match(3, 4).is_match
    assert _match(3, 3).score == 60 and _match(3, 3).is_match  # a 3/3 pair worth meeting now matches
    assert _match(4, 2).is_match and _match(2, 4).is_match  # one-sided: the giver explicitly offers the help
    assert not _match(5, 1).is_match  # min side 2
    assert not _match(2, 3).is_match  # 50 < 60
    assert not _match(2, 2).is_match


def test_yes_if_counts_like_yes_and_explicit_no_still_rejects():
    assert _match(3, 3, outcome="yes_if").is_match
    assert not _match(5, 4, outcome="no").is_match


def _result(a, b, pid):
    return decide(Verdict(a_id="me", b_id=pid, value_for_a=a, value_for_b=b, dealbreaker_hit=False,
                          evidence=[], first_question="q", reasons=[]), "c")


def test_top_matches_orders_by_score_then_max_side_and_caps():
    from app.matching import MAX_MATCHES_PER_RUN, top_matches

    rs = [_result(3, 3, "p33"), _result(4, 3, "p43"), _result(5, 2, "p52"), _result(5, 5, "p55"), _result(5, 1, "p51"),
          _result(2, 4, "p24")]
    assert MAX_MATCHES_PER_RUN == 3
    assert [r.b_id for r in top_matches(rs)] == ["p55", "p52", "p43"]  # 70 ties: the 5/2 side beats 4/3
    assert [r.b_id for r in top_matches(rs, k=10)] == ["p55", "p52", "p43", "p24", "p33"]  # 5/1 is not a match
    assert top_matches([_result(5, 1, "x")]) == [] and top_matches(rs, k=0) == []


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
    prof = make_pairs.load_profiles()
    for r in rows:
        if r["kind"] == "same_area":
            a, b = prof[r["a"]], prof[r["b"]]
            assert a["row"]["area"] == b["row"]["area"] and not rules.private_fit(a, b)


def test_known_private_fit_pairs_are_not_hard_negatives():
    """Independent of private_fit: pairs a human judged to fit must not be in the committed file as hard negatives."""
    rows = json.loads((EVAL_DIR / "pairs.json").read_text(encoding="utf-8"))
    hard = {frozenset((r["a"], r["b"])) for r in rows if r["kind"] == "same_area"}
    assert frozenset(("R136", "R148")) not in hard  # one wants a mentor, the other offers mentoring in the same field
    assert frozenset(("R003", "R143")) not in hard  # job change facing a hiring side, same area


def _entry(pid, *items):
    secrets = [CardItem(id=i, tier="secret", category="goal", text=t) for i, t in items if i != "target_companies"]
    ask = [CardItem(id=i, tier="ask", category="goal", text=t) for i, t in items if i == "target_companies"]
    return VaultEntry(person_id=pid, secrets=secrets, ask=ask, public_text="")


def _p(pid, entry=None, employers=(), **row):
    return {"row": {"id": pid, "area": "X", **row}, "entry": entry or _entry(pid), "employers": list(employers)}


def test_private_fit_signals():
    assert rules.private_fit(_p("a", _entry("a", ("job_change", "x"))), _p("b", _entry("b", ("hiring", "y"))))
    assert rules.private_fit(_p("b", _entry("b", ("hiring", "y"))), _p("a", _entry("a", ("job_change", "x"))))
    assert not rules.private_fit(_p("a", _entry("a", ("hiring", "x"))), _p("b", _entry("b", ("hiring", "y"))))  # both hiring
    target = _entry("a", ("target_companies", "would like contacts at: Acme Corp, Globex"))
    assert rules.private_fit(_p("a", target), _p("b", employers=["ACME corp"]))
    assert not rules.private_fit(_p("a", target), _p("b", employers=["Initech"]))
    assert rules.private_fit(_p("a", p11_conexiones_que_buscas="una mentora"), _p("b", p22_puede_ayudar="Mentoría en mi campo"))


def test_attribute_baseline_ignores_vault_signals_and_stems():
    a = _p("a", _entry("a", ("job_change", "x")), area="X", p11_conexiones_que_buscas="una mentora de producto")
    b = _p("b", _entry("b", ("hiring", "y")), area="Y", p22_puede_ayudar="Mentoría en mi campo")
    assert rules.private_fit(a, b)  # stem overlap and job change vs hiring
    assert not rules.attribute_match(a, b)  # different area, no shared whole word
    c = _p("c", _entry("c", ("hiring", "y")), area="Y", p22_puede_ayudar="cocina")
    assert rules.private_fit(a, c) and not rules.attribute_match(a, c)  # vault-only signal


def test_make_pairs_is_deterministic_and_matches_the_committed_file():
    committed = json.loads((EVAL_DIR / "pairs.json").read_text(encoding="utf-8"))
    assert make_pairs.build_pairs() == committed == make_pairs.build_pairs()


def test_attribute_rule():
    a = _p("a", area="X", p11_conexiones_que_buscas="mentores de producto")
    b = _p("b", area="Y", p22_tema_mentoria="Mentoría de producto B2B")
    assert rules.attribute_match(a, b)  # shared word "producto" across p11 and p22
    assert not rules.attribute_match(a, _p("b", area="Y", p22_tema_mentoria="cocina"))
    assert rules.attribute_match(_p("a", area="Y"), _p("b", area="Y", p22_tema_mentoria="cocina"))  # same area


def test_build_verdict_always_sets_outcome_explicitly():
    fields = dict(value_for_a=5, value_for_b=5, dealbreaker_hit=False, outcome="yes", evidence=[], first_question="", reasons=[])
    v = build_verdict("a", "b", fields, rejected=True)
    assert v.outcome == "no" and "outcome" in v.model_fields_set and not decide(v, "c").is_match
    assert (v.value_for_a, v.value_for_b) == (5, 5)  # no cap: the outcome field carries the rejection
    ok = build_verdict("a", "b", fields)
    assert "outcome" in ok.model_fields_set and decide(ok, "c").is_match
    bare = build_verdict("a", "b", {k: x for k, x in fields.items() if k != "outcome"})
    assert "outcome" in bare.model_fields_set and not decide(bare, "c").is_match  # missing means conservative "no"


def test_conservative_and_judge_paths_set_outcome(real_parts, monkeypatch):
    from app.matching.mediator import conservative
    from app.platform import parts
    v = build_verdict("a", "b", conservative())
    assert "outcome" in v.model_fields_set and v.outcome == "no"

    def boom(*a, **k):
        raise claude_client.LLMError("x")
    monkeypatch.setattr(claude_client, "ask", boom)
    conv = Conversation(id="c", a_id="A", b_id="B", turns=[])
    j = parts.real("judge", "judge")(conv, AgentCard(person_id="A", summary="s", wants=[], offers=[]),
                                     AgentCard(person_id="B", summary="s", wants=[], offers=[]))
    assert "outcome" in j.model_fields_set and j.outcome == "no"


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


PAIRS3 = [{"a": "R151", "b": "R153", "label": True, "kind": "research", "label_blind": None},
          {"a": "R001", "b": "R002", "label": False, "kind": "random", "label_blind": None},
          {"a": "R003", "b": "R004", "label": False, "kind": "same_area", "label_blind": None}]


def _args(tmp_path, methods, pairs=PAIRS3):
    pairs_path = tmp_path / "pairs.json"
    pairs_path.write_text(json.dumps(pairs), encoding="utf-8")
    return ["--methods", methods, "--pairs", str(pairs_path), "--out", str(tmp_path / "results"),
            "--cache", str(tmp_path / "cache"), "--date", "2026-12-12"]


def _files(root):
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() and "__pycache__" not in p.parts)


def test_run_eval_end_to_end_on_three_pairs(stubbed, tmp_path):
    before = _files(EVAL_DIR)
    assert run_eval.main(_args(tmp_path, "all")) == 0
    report = (tmp_path / "results" / "2026-12-12.md").read_text(encoding="utf-8")
    for name in ("attribute", "mediator_no_vault", "mediator_vault", "full"):
        assert name in report
    assert "Positives were chosen by us from the dataset; n = 3." in report
    assert len(stubbed) == 3
    assert list((tmp_path / "cache").glob("*.json"))
    # a second run reads the cache: no new conversation
    assert run_eval.main(_args(tmp_path, "full")) == 0
    assert len(stubbed) == 3
    assert _files(EVAL_DIR) == before  # nothing written into the repo


def test_report_line_for_30_pairs_is_exact():
    assert "Positives were chosen by us from the dataset; n = 30." in run_eval.report({}, 30, "d")


def test_cache_entry_from_another_schema_is_ignored(stubbed, tmp_path):
    assert run_eval.main(_args(tmp_path, "full")) == 0
    for f in (tmp_path / "cache").glob("*.json"):
        data = json.loads(f.read_text(encoding="utf-8"))
        data["schema"] = 0
        f.write_text(json.dumps(data), encoding="utf-8")
    assert run_eval.main(_args(tmp_path, "full")) == 0
    assert len(stubbed) == 6  # conversations ran again


@pytest.mark.parametrize("method", ["mediator_vault", "full"])
def test_failed_call_is_an_error_and_is_not_cached(stubbed, monkeypatch, tmp_path, method):
    def boom(*a, **k):
        raise claude_client.LLMError("down")

    monkeypatch.setattr(claude_client, "ask", boom)
    assert run_eval.main(_args(tmp_path, method, PAIRS3[:1])) == 0
    report = (tmp_path / "results" / "2026-12-12.md").read_text(encoding="utf-8")
    assert f"| {method} | 0.00 | 0.00 | 0.00 | 0 | 0 | 1 | 0 | 1 |" in report
    assert not list((tmp_path / "cache").glob("*.json"))


def test_one_bad_pair_does_not_abort_the_run(stubbed, monkeypatch, tmp_path):
    def converse(a, b, **kw):
        if a.person_id == "R151":
            raise RuntimeError("boom")
        return Conversation(id="c", a_id=a.person_id, b_id=b.person_id, turns=[])

    monkeypatch.setattr(agents, "converse", converse)
    assert run_eval.main(_args(tmp_path, "full")) == 0
    assert "| full |" in (tmp_path / "results" / "2026-12-12.md").read_text(encoding="utf-8")


def test_cache_names_keep_v2_and_separate_v3(monkeypatch, tmp_path):
    """v2 keeps the old cache names (existing caches replay); v3 never replays a v2 verdict."""
    monkeypatch.delenv("PART3_MODEL", raising=False)
    monkeypatch.setenv("PART3_SCORE_PROMPT", "v2")
    v2 = run_eval._cache_path(tmp_path, "full", "A", "B")
    assert v2.name == "full__A__B__default.json"  # pinned to v2, not to the default
    monkeypatch.delenv("PART3_SCORE_PROMPT", raising=False)  # default is now v3
    v3 = run_eval._cache_path(tmp_path, "full", "A", "B")
    assert v3 != v2 and "scorev3" in v3.name
    assert "Scorer prompt: score.v3." in run_eval.report({}, 30, "d")
