"""Four-method eval on eval/pairs.json.

    PYTHONPATH=backend python eval/run_eval.py --methods all

Methods: attribute (no LLM), mediator_no_vault, mediator_vault (scorer on an empty conversation), full (Part 2
conversation, then the same scorer judge uses, then decide). Thresholds are the constants in app.matching, frozen before
scoring. Verdicts are cached under eval/results/cache (gitignored, `--cache` to move it); the only committed output is
<out>/<date>.md, aggregates only.
Importing this module needs no key; running the LLM methods does (ANTHROPIC_API_KEY).
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app import agents, matching  # noqa: E402
from app.contracts import AgentCard, Conversation, Person  # noqa: E402
from app.matching import MATCH_THRESHOLD, MIN_SIDE_VALUE, build_verdict, mediator, score_fields  # noqa: E402
from eval_metrics import score  # noqa: E402
from eval_rules import attribute_match  # noqa: E402
from make_pairs import load_profiles  # noqa: E402

log = logging.getLogger("eval")
HERE = Path(__file__).resolve().parent
METHODS = ("attribute", "mediator_no_vault", "mediator_vault", "full")
CACHE_SCHEMA = 2  # 2: dropped the pre-#48 has_outcome field


def person(row: dict) -> Person:
    """A Person from a kit row: public-facing fields only."""
    offers = [x for x in (row.get("p22_puede_ayudar", ""), row.get("p22_tema_mentoria", "")) if x]
    return Person(id=row["id"], source="dataset", display_name=row.get("nombre_ficticio", row["id"]), headline=row.get("rol_actual", ""),
                  city=row.get("ciudad", ""), cv_text=row.get("trayectoria", ""), interests=[row.get("p11_conexiones_que_buscas", "")],
                  offers=offers)


def _cache_path(cache: Path, method: str, a: str, b: str) -> Path:
    model = (os.environ.get("PART3_MODEL") or "default").replace("/", "_")
    prompt = mediator.score_prompt_version()  # v2 keeps the old names, so existing caches still replay
    suffix = "" if prompt == "v2" else f"__score{prompt}"  # pinned to v2, not to the default, which can change
    return cache / f"{method}__{a}__{b}__{model}{suffix}.json"


def _read_cache(path: Path) -> dict | None:
    """The cached scorer entry, or None if missing or written under another schema."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if data.get("schema") != CACHE_SCHEMA or "fields" not in data:
        return None
    return data


def predict(method: str, a: AgentCard, b: AgentCard, profiles: tuple[dict, dict], cache: Path) -> bool:
    """One yes/no. Any exception from the model calls propagates (the caller counts it as an error and caches nothing).

    The three LLM methods all score with `mediator.score_pair`, the scorer `judge` uses, and then go through `decide`:
    `full` scores the Part 2 conversation, the mediator methods an empty one. The writer call is skipped (it never
    changes the decision).
    """
    if method == "attribute":
        return attribute_match(*profiles)
    path = _cache_path(cache, method, a.person_id, b.person_id)
    entry = _read_cache(path)
    if entry is None:
        if method == "full":
            conv = agents.converse(a, b)
        else:
            conv = Conversation(id="eval", a_id=a.person_id, b_id=b.person_id, turns=[])
        sc = mediator.score_pair(conv, a, b, use_vault=method != "mediator_no_vault")
        entry = {"schema": CACHE_SCHEMA, "fields": score_fields(sc), "rejected": sc.outcome == "no"}
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(entry), encoding="utf-8")
    v = build_verdict(a.person_id, b.person_id, entry["fields"], rejected=entry["rejected"])
    return matching.decide(v, conversation_id="eval").is_match


def run(pairs: list[dict], methods: list[str], cache: Path) -> dict[str, dict]:
    ids = sorted({p[k] for p in pairs for k in ("a", "b")})
    profiles = load_profiles(ids)  # also seeds the vault from the kit for every person in the pairs
    cards: dict[str, AgentCard] = {}

    def card(pid: str) -> AgentCard:
        if pid not in cards:
            cards[pid] = agents.build_card(person(profiles[pid]["row"]))
        return cards[pid]

    out = {}
    for m in methods:
        predicted, errors = {}, 0
        for p in pairs:
            try:
                predicted[(p["a"], p["b"])] = predict(m, card(p["a"]), card(p["b"]), (profiles[p["a"]], profiles[p["b"]]), cache)
            except Exception as exc:  # one bad pair must not abort the run; it counts as "no" and as an error
                log.warning("%s %s x %s failed: %s", m, p["a"], p["b"], type(exc).__name__)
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
             f"Thresholds: MATCH_THRESHOLD = {MATCH_THRESHOLD}, MIN_SIDE_VALUE = {MIN_SIDE_VALUE} "
             "(changed from 65 / 3 after measuring, #154).",
             f"Model override: {os.environ.get('PART3_MODEL') or 'none (Sonnet 5.5 scorer and writer)'}. "
             f"Scorer prompt: score.{mediator.score_prompt_version()}. n = {n}.", "",
             "| method | accuracy | precision | recall | TP | FP | FN | TN | errors | FP same_area | FP random |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for m, r in results.items():
        fp = r["false_positives_by_kind"]
        lines.append(f"| {m} | {r['accuracy']:.2f} | {r['precision']:.2f} | {r['recall']:.2f} | {r['tp']} | {r['fp']} | {r['fn']} | {r['tn']} "
                     f"| {r['errors']} | {fp.get('same_area', 0)} | {fp.get('random', 0)} |")
    base = next(iter(results.values()))["always_no_accuracy"] if results else 0.0
    lines += ["", f"Always-no baseline accuracy: {base:.2f}.", "", f"Positives were chosen by us from the dataset; n = {n}.",
              "A second teammate's blind labels (`label_blind`) are pending; disagreements will be reported, not resolved.", ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--methods", default="all", help=f"all or a comma list of {', '.join(METHODS)}")
    ap.add_argument("--pairs", type=Path, default=HERE / "pairs.json")
    ap.add_argument("--out", type=Path, default=HERE / "results")
    ap.add_argument("--cache", type=Path, default=HERE / "results" / "cache", help="verdict cache (gitignored by default)")
    ap.add_argument("--date", default=date.today().isoformat())
    args = ap.parse_args(argv)
    methods = list(METHODS) if args.methods == "all" else [m.strip() for m in args.methods.split(",")]
    unknown = [m for m in methods if m not in METHODS]
    if unknown:
        ap.error(f"unknown method(s): {', '.join(unknown)}")
    pairs = json.loads(args.pairs.read_text(encoding="utf-8"))
    results = run(pairs, methods, args.cache)
    args.out.mkdir(parents=True, exist_ok=True)
    text = report(results, len(pairs), args.date)
    (args.out / f"{args.date}.md").write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
