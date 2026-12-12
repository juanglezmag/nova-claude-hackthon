"""Gold-set eval (#154): the committed gold file, rule replay from the cache, the live-vault variant. No model calls."""
import json
import sys
from pathlib import Path

import pytest

from app import agents
from app.contracts import AgentCard, Conversation, Turn, Verdict
from app.matching import claude_client, decide, vault
from app.matching.mediator import Score

EVAL_DIR = Path(__file__).resolve().parents[3] / "eval"
sys.path.insert(0, str(EVAL_DIR))

import gold  # noqa: E402
import run_eval  # noqa: E402

GOLD = json.loads((EVAL_DIR / "gold_pairs.json").read_text(encoding="utf-8"))


def test_gold_file_shape():
    pos = [p for p in GOLD if p["label"]]
    neg = [p for p in GOLD if not p["label"]]
    assert len(pos) == 19 and len(neg) == 16
    assert sum(p["shape"] == "mutual" for p in pos) == 11 and sum(p["shape"] == "one_sided" for p in pos) == 8
    assert {p["trap"] for p in neg} == set(gold.TRAPS)
    assert all(set(p) <= {"a", "b", "label", "kind", "shape", "strength", "trap", "why", "label_blind"} for p in GOLD)
    assert all(p["label_blind"] is None and p["why"] and "\n" not in p["why"] for p in GOLD)
    assert len({frozenset((p["a"], p["b"])) for p in GOLD}) == len(GOLD)
    assert {"a": "R022", "b": "R152"}.items() <= next(p for p in neg if p["trap"] == "same_employer").items()


def _entry(a, b, outcome="yes", dealbreaker=False):
    return {"fields": {"value_for_a": a, "value_for_b": b, "dealbreaker_hit": dealbreaker, "outcome": outcome},
            "rejected": outcome == "no"}


@pytest.mark.parametrize("a, b, outcome, dealbreaker", [
    (4, 4, "yes", False), (3, 4, "yes", False), (3, 3, "yes_if", False), (5, 1, "yes", False), (4, 2, "yes", False),
    (5, 5, "no", False), (5, 5, "yes", True), (2, 2, "yes", False)])
def test_rule_replay_matches_decide_with_the_current_constants(a, b, outcome, dealbreaker):
    from app.matching import MATCH_THRESHOLD, MIN_SIDE_VALUE

    v = Verdict(a_id="a", b_id="b", value_for_a=a, value_for_b=b, dealbreaker_hit=dealbreaker, outcome=outcome,
                evidence=[], first_question="q", reasons=[])
    assert gold.rule_match(_entry(a, b, outcome, dealbreaker), MATCH_THRESHOLD, MIN_SIDE_VALUE) == decide(v, "c").is_match


def test_summary_splits_mutual_one_sided_and_traps():
    pairs = [{"a": "A", "b": "B", "label": True, "shape": "mutual"},
             {"a": "C", "b": "D", "label": True, "shape": "one_sided"},
             {"a": "E", "b": "F", "label": False, "trap": "wrong_level"},
             {"a": "G", "b": "H", "label": True, "shape": "one_sided"}]
    entries = {("A", "B"): _entry(3, 3), ("C", "D"): _entry(4, 2), ("E", "F"): _entry(4, 3), ("G", "H"): None}
    old, new = (gold.summarize(pairs, entries, *gold.RULES[k]) for k in ("old 65 / min 3", "new 60 / min 2"))
    assert old["mutual"] == [0, 1] and old["one_sided"] == [0, 2] and old["fp"]["wrong_level"] == [1, 1]
    assert new["mutual"] == [1, 1] and new["one_sided"] == [1, 2] and new["missing"] == 1
    assert gold.histogram(pairs, entries) == {"positive": {60: 2}, "negative": {70: 1}}
    assert gold.missed(pairs, entries, 60, 2) == ["G-H not scored"]


# ---- runner with fakes ----

SCORES = {("R151", "R153"): (4, 4), ("R036", "R038"): (1, 4), ("R022", "R152"): (3, 3)}


@pytest.fixture
def stubbed(real_parts, monkeypatch):
    calls = []

    def ask(model, system, user, schema, max_tokens=8000):
        assert schema is Score
        calls.append(user)
        pair = next((k for k in SCORES if f"person: {k[0]}" in user and f"person: {k[1]}" in user), None)
        a, b = SCORES.get(pair, (1, 1))
        return Score(value_for_a=a, value_for_b=b, dealbreaker_hit=False, outcome="yes", has_public_topic=True)

    monkeypatch.setattr(claude_client, "ask", ask)
    monkeypatch.setattr(agents, "build_card", lambda p: AgentCard(person_id=p.id, summary=p.display_name, wants=p.interests, offers=p.offers))
    monkeypatch.setattr(agents, "converse", lambda a, b, **kw: Conversation(
        id="c", a_id=a.person_id, b_id=b.person_id, turns=[Turn(speaker=a.person_id, text="hello")]))
    return calls


def _args(tmp_path, *extra, pairs=None):
    path = tmp_path / "gold_pairs.json"
    path.write_text(json.dumps(pairs if pairs is not None else GOLD[:3] + GOLD[19:20]), encoding="utf-8")
    return ["--methods", "mediator_vault", "--pairs", str(path), "--out", str(tmp_path / "out"),
            "--cache", str(tmp_path / "cache"), "--date", "2026-12-12", *extra]


def test_gold_report_then_replay_without_model_calls(stubbed, tmp_path):
    assert run_eval.main(_args(tmp_path)) == 0
    first = len(stubbed)
    assert first > 0
    report = (tmp_path / "out" / "2026-12-12-gold_pairs.md").read_text(encoding="utf-8")
    assert "## Gold set (eval vault)" in report and "Labels by one person" in report and "changed after measuring" in report
    assert "| mediator_vault | old 65 / min 3 |" in report and "| mediator_vault | new 60 / min 2 |" in report
    assert "Score histogram" in report and "Positives the new rule misses" in report
    assert run_eval.main(_args(tmp_path, "--replay")) == 0
    assert len(stubbed) == first  # replay never called the model
    assert "replayed from cache" in (tmp_path / "out" / "2026-12-12-gold_pairs.md").read_text(encoding="utf-8")


def test_replay_of_an_empty_cache_counts_missing_and_calls_nothing(stubbed, tmp_path):
    assert run_eval.main(_args(tmp_path, "--replay")) == 0
    assert stubbed == []
    report = (tmp_path / "out" / "2026-12-12-gold_pairs.md").read_text(encoding="utf-8")
    assert "| 4 |" in report  # every pair missing


def test_live_vault_variant_has_its_own_cache_and_seed(stubbed, tmp_path, monkeypatch):
    # R001 is in the kit but is neither an event attendee nor in DEMO_IDS: only the eval variant seeds it.
    pairs = [{"a": "R001", "b": "R004", "label": True, "kind": "gold", "shape": "one_sided", "why": "x", "label_blind": None}]
    seen = {}
    real = run_eval.scored_entry

    def spy(method, a, b, cache, replay=False, vault_mode="eval"):
        seen[vault_mode] = vault.get("R001") is not None
        return real(method, a, b, cache, replay, vault_mode)

    monkeypatch.setattr(run_eval, "scored_entry", spy)
    assert run_eval.main(_args(tmp_path, pairs=pairs)) == 0
    assert run_eval.main(_args(tmp_path, "--vault", "live", pairs=pairs)) == 0
    assert seen["eval"] is True
    assert seen["live"] is False  # the platform's default seed does not hold R001
    names = sorted(p.name for p in (tmp_path / "cache").iterdir())
    assert len(names) == 2 and sum("__vaultlive" in n for n in names) == 1
    assert (tmp_path / "out" / "2026-12-12-gold_pairs-live.md").exists()
