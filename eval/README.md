# Eval: does the mediator beat a simple rule?

Positives were chosen by us from the dataset; n = 30.

30 pairs in `pairs.json` (ids only, no kit text): 9 positives (`kind: research`), 10 hard negatives (`same_area`: same `area` and no private fit, see below) and 11 random negatives (`random`, seed 11). Private fit (`eval_rules.private_fit`, read from the kit and the vault): a shared word between one side's `p11` and the other's `p22` (first 6 letters, so "mentora" matches "mentoria"), a quiet job change facing a hiring side, or a target company that is the other's current employer. Both sides hiring is not a fit. `make_pairs.py` rebuilds the file deterministically from the kit (hard and random draws use separate generators derived from base seed 11) (`PYTHONPATH=backend python eval/make_pairs.py`). `label_blind` is null: a second teammate still has to label all 30 blind. Disagreements will be reported, not resolved.

## Methods

| method | what it does |
|---|---|
| `attribute` | no LLM: yes if same `area`, or one side's `p11` shares a normalized word with the other's `p22` (`eval_rules.py`) |
| `mediator_no_vault` | scorer (`score_pair(..., use_vault=False)`) on an empty conversation: public cards only |
| `mediator_vault` | same, with `use_vault=True`: private notes, secrets and `ask` items |
| `full` | Part 2 `converse`, then the same scorer `judge` uses (`score_pair`, the writer call is skipped, it never changes the decision), then `decide` |

Caveats: selection is circular for the hard negatives, `attribute` is wrong on them by construction (same area), so read them as a test of whether the mediator sees what the area label cannot. Random negatives are unfiltered; `label_blind` will catch a real match among them.

Cut line: hard negatives (`same_area`) go first, then `full`; dropping them changes n (the report line uses the real n).

`MATCH_THRESHOLD = 60` and `MIN_SIDE_VALUE = 2` (in `app.matching`); every method goes through `decide`, except `attribute`. They were 65 and 3, and were changed after measuring (#154): a table on the pairs that guided the change overstates the rule.

## Run

Needs `ANTHROPIC_API_KEY`. From the repo root:

```
PYTHONPATH=backend python eval/run_eval.py --methods all        # or a comma list
PART3_MODEL=claude-haiku-5-5 PYTHONPATH=backend python eval/run_eval.py --methods mediator_vault   # cheap smoke test only
```

Options: `--pairs`, `--out` (default `eval/results`), `--cache` (default `eval/results/cache`, gitignored), `--date`. Scorer results are cached (file name includes `PART3_MODEL`; entries carry a schema marker and whether `Verdict` has `outcome`, and a mismatch is ignored), so a rerun costs nothing. Delete the cache when #48 lands or prompts change. A failed call (any exception) counts as "no", shows in the `errors` column and is never cached. Report numbers from a Sonnet 5.5 run only.

Gold set (#154): `--pairs eval/gold_pairs.json` adds a gold report (mutual and one-sided positives found, false positives by trap, score histogram) for both decision rules. `--replay` reads the cache only and never calls a model. `--vault live` scores with the platform's default vault seed, cached separately. See `docs/part3/README.md`, "Gold eval".

## What is committed

`pairs.json`, the scripts, and `eval/results/<date>.md`: one aggregate table (accuracy, precision, recall, confusion counts, false positives by kind, always-no baseline). No verdict text, no kit text. The cache is never committed.

`score(pairs, predicted)` lives in `eval_metrics.py` (pure). Tests import it from `backend/tests/part3/test_decide.py` by putting `eval/` on `sys.path`; `eval/` is not a package.

Status: not run yet (no key). First table goes in `eval/results/` and `docs/part3/README.md`.
