"""Builds eval/pairs.json. Deterministic: same kit in, same file out.

    PYTHONPATH=backend python eval/make_pairs.py

Positives are the 9 pairs we picked by hand from the dataset. Hard negatives ("same_area") share an `area`
but have no private fit (see pair_rules.private_fit). Random negatives ("random") are a seeded sample of the rest.
The file holds ids only, no kit text.
"""
from __future__ import annotations

import itertools
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.platform.paths import JSON_DIR  # noqa: E402
from pair_rules import private_fit  # noqa: E402

SEED = 11
POSITIVES = [("R170", "R171"), ("R171", "R172"), ("R172", "R198"), ("R151", "R153"), ("R151", "R152"),
             ("R095", "R097"), ("R020", "R023"), ("R023", "R053"), ("R004", "R022")]
N_HARD, N_RANDOM = 10, 11
OUT = Path(__file__).resolve().parent / "pairs.json"


def load_kit() -> dict[str, dict]:
    rows = json.loads((JSON_DIR / "respuestas.json").read_text(encoding="utf-8"))
    return {r["id"]: r for r in rows}


def build_pairs() -> list[dict]:
    kit = load_kit()
    ids = sorted(kit)
    taken = {frozenset(p) for p in POSITIVES}
    hard_pool = [(a, b) for a, b in itertools.combinations(ids, 2)
                 if frozenset((a, b)) not in taken and kit[a]["area"] == kit[b]["area"] and not private_fit(kit[a], kit[b])]
    hard = random.Random(SEED).sample(hard_pool, N_HARD)
    taken |= {frozenset(p) for p in hard}
    rand_pool = [(a, b) for a, b in itertools.combinations(ids, 2) if frozenset((a, b)) not in taken]
    rand = random.Random(SEED).sample(rand_pool, N_RANDOM)
    row = lambda p, label, kind: {"a": p[0], "b": p[1], "label": label, "kind": kind, "label_blind": None}  # noqa: E731
    return ([row(p, True, "research") for p in POSITIVES] + [row(p, False, "same_area") for p in hard]
            + [row(p, False, "random") for p in rand])


if __name__ == "__main__":
    OUT.write_text(json.dumps(build_pairs(), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {OUT}")
