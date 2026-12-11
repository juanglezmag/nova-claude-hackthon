"""Four-method eval on eval/pairs.json.

    PYTHONPATH=backend python eval/run_eval.py --methods all

Methods: attribute (no LLM), mediator_no_vault, mediator_vault (scorer on an empty conversation), full (Part 2
conversation, then judge and decide). Thresholds are the constants in app.matching, frozen before scoring.
Verdicts are cached under <out>/cache (gitignored); the only committed output is <out>/<date>.md, aggregates only.
Importing this module needs no key; running the LLM methods does (ANTHROPIC_API_KEY).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app import agents, matching  # noqa: E402
from app.contracts import AgentCard, Conversation, Person, Verdict  # noqa: E402
from app.matching import MATCH_THRESHOLD, MIN_SIDE_VALUE, mediator, vault  # noqa: E402
from app.matching.claude_client import LLMError  # noqa: E402
from make_pairs import load_kit  # noqa: E402
from metrics import score  # noqa: E402
from pair_rules import attribute_match  # noqa: E402

HERE = Path(__file__).resolve().parent
METHODS = ("attribute", "mediator_no_vault", "mediator_vault", "full")
LINE = "Positives were chosen by us from the dataset; n = 30."


def person(row: dict) -> Person:
    """A Person from a kit row: public-facing fields only."""
    offers = [x for x in (row.get("p22_puede_ayudar", ""), row.get("p22_tema_mentoria", "")) if x]
    return Person(id=row["id"], source="dataset", display_name=row.get("nombre_ficticio", row["id"]), headline=row.get("rol_actual", ""),
                  city=row.get("ciudad", ""), cv_text=row.get("trayectoria", ""), interests=[row.get("p11_conexiones_que_buscas", "")],
                  offers=offers)


def _cache_path(cache: Path, method: str, a: str, b: str) -> Path:
    model = (os.environ.get("PART3_MODEL") or "default").replace("/", "_")
    return cache / f"{method}__{a}__{b}__{model}.json"


def _from_score(a: str, b: str, sc: mediator.Score) -> Verdict:
    fields = dict(value_for_a=sc.value_for_a, value_for_b=sc.value_for_b, dealbreaker_hit=sc.dealbreaker_hit, outcome=sc.outcome,
                  evidence=[], first_question="", reasons=[])
    return matching._verdict(dict(a_id=a, b_id=b), fields, rejected=sc.outcome == "no")


def _decide(v: Verdict) -> bool:
    return matching.decide(v, conversation_id="eval").is_match


def predict(method: str, a: AgentCard, b: AgentCard, rows: tuple[dict, dict], cache: Path) -> bool:
    """One yes/no. Raises LLMError when the model call fails (the caller counts it as "no")."""
    if method == "attribute":
        return attribute_match(*rows)
    path = _cache_path(cache, method, a.person_id, b.person_id)
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
        v = matching._verdict(dict(a_id=a.person_id, b_id=b.person_id), data["fields"], rejected=data["rejected"])
        return _decide(v)
    if method == "full":
        conv = agents.converse(a, b)
        v = matching.judge(conv, a, b)
        data = {"fields": {k: v2 for k, v2 in v.model_dump().items() if k not in ("a_id", "b_id")}, "rejected": False}
    else:
        conv = Conversation(id="eval", a_id=a.person_id, b_id=b.person_id, turns=[])
        sc = mediator.score_pair(conv, a, b, use_vault=method == "mediator_vault")
        fields = dict(value_for_a=sc.value_for_a, value_for_b=sc.value_for_b, dealbreaker_hit=sc.dealbreaker_hit, outcome=sc.outcome,
                      evidence=[], first_question="", reasons=[])
        v = _from_score(a.person_id, b.person_id, sc)
        data = {"fields": fields, "rejected": sc.outcome == "no"}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")
    return _decide(v)


def run(pairs: list[dict], methods: list[str], cache: Path) -> dict[str, dict]:
    kit = load_kit()
    vault.get("")  # load or seed the vault, then seed every person in the pairs
    vault.seed_from_kit(sorted({p[k] for p in pairs for k in ("a", "b")}))
    cards: dict[str, AgentCard] = {}

    def card(pid: str) -> AgentCard:
        if pid not in cards:
            cards[pid] = agents.build_card(person(kit[pid]))
        return cards[pid]

    out = {}
    for m in methods:
        predicted, errors = {}, 0
        for p in pairs:
            try:
                predicted[(p["a"], p["b"])] = predict(m, card(p["a"]), card(p["b"]), (kit[p["a"]], kit[p["b"]]), cache)
            except LLMError:
                predicted[(p["a"], p["b"])] = False
                errors += 1
        res = score(pairs, predicted)
        res["errors"] = errors
        res["false_positives_by_kind"] = {k: sum(1 for p in pairs if p["kind"] == k and predicted[(p["a"], p["b"])] and not p["label"])
                                          for k in sorted({p["kind"] for p in pairs if not p["label"]})}
        out[m] = res
    return out


def report(results: dict[str, dict], n: int, day: str) -> str:
    lines = [f"# Eval {day}", "",
             f"Thresholds (frozen before scoring): MATCH_THRESHOLD = {MATCH_THRESHOLD}, MIN_SIDE_VALUE = {MIN_SIDE_VALUE}.",
             f"Model override: {os.environ.get('PART3_MODEL') or 'none (Sonnet 5.5 scorer and writer)'}. n = {n}.", "",
             "| method | accuracy | precision | recall | TP | FP | FN | TN | errors | FP same_area | FP random |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for m, r in results.items():
        fp = r["false_positives_by_kind"]
        lines.append(f"| {m} | {r['accuracy']:.2f} | {r['precision']:.2f} | {r['recall']:.2f} | {r['tp']} | {r['fp']} | {r['fn']} | {r['tn']} "
                     f"| {r['errors']} | {fp.get('same_area', 0)} | {fp.get('random', 0)} |")
    base = next(iter(results.values()))["always_no_accuracy"] if results else 0.0
    lines += ["", f"Always-no baseline accuracy: {base:.2f}.", "", LINE,
              "A second teammate's blind labels (`label_blind`) are pending; disagreements will be reported, not resolved.", ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--methods", default="all", help=f"all or a comma list of {', '.join(METHODS)}")
    ap.add_argument("--pairs", type=Path, default=HERE / "pairs.json")
    ap.add_argument("--out", type=Path, default=HERE / "results")
    ap.add_argument("--date", default=date.today().isoformat())
    args = ap.parse_args(argv)
    methods = list(METHODS) if args.methods == "all" else [m.strip() for m in args.methods.split(",")]
    unknown = [m for m in methods if m not in METHODS]
    if unknown:
        ap.error(f"unknown method(s): {', '.join(unknown)}")
    pairs = json.loads(args.pairs.read_text(encoding="utf-8"))
    results = run(pairs, methods, args.out / "cache")
    args.out.mkdir(parents=True, exist_ok=True)
    text = report(results, len(pairs), args.date)
    (args.out / f"{args.date}.md").write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
