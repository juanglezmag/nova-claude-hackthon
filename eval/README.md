# Eval: does the mediator beat a simple rule?

Positives were chosen by us from the dataset; n = 30.

30 pairs in `pairs.json` (ids only, no kit text): 9 positives (`kind: research`), 10 hard negatives (`same_area`: same `area`, no private fit) and 11 random negatives (`random`, seed 11). `make_pairs.py` rebuilds the file deterministically from the kit (`PYTHONPATH=backend python eval/make_pairs.py`). `label_blind` is null: a second teammate still has to label all 30 blind. Disagreements will be reported, not resolved.

## Methods

| method | what it does |
|---|---|
| `attribute` | no LLM: yes if same `area`, or one side's `p11` shares a normalized word with the other's `p22` (`pair_rules.py`) |
| `mediator_no_vault` | scorer (`score_pair(..., use_vault=False)`) on an empty conversation: public cards only |
| `mediator_vault` | same, with `use_vault=True`: private notes, secrets and `ask` items |
| `full` | Part 2 `converse`, then `judge`, then `decide` |

`MATCH_THRESHOLD = 65` and `MIN_SIDE_VALUE = 3` (in `app.matching`) are frozen before scoring; every method goes through `decide`, except `attribute`.

## Run

Needs `ANTHROPIC_API_KEY`. From the repo root:

```
PYTHONPATH=backend python eval/run_eval.py --methods all        # or a comma list
PART3_MODEL=claude-haiku-5-5 PYTHONPATH=backend python eval/run_eval.py --methods mediator_vault   # cheap smoke test only
```

Options: `--pairs`, `--out` (default `eval/results`), `--date`. Verdicts are cached in `eval/results/cache/` (gitignored; the file name includes `PART3_MODEL`), so a rerun costs nothing; delete the cache after a prompt change. A failed model call counts as "no" and is reported in the `errors` column. Report numbers from a Sonnet 5.5 run only.

## What is committed

`pairs.json`, the scripts, and `eval/results/<date>.md`: one aggregate table (accuracy, precision, recall, confusion counts, false positives by kind, always-no baseline). No verdict text, no kit text. The cache is never committed.

`score(pairs, predicted)` lives in `metrics.py` (pure). Tests import it from `backend/tests/part3/test_decide.py` by putting `eval/` on `sys.path`; `eval/` is not a package.

Status: not run yet (no key). First table goes in `eval/results/` and `docs/part3/README.md`.
