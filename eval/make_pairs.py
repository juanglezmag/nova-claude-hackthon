"""Builds eval/pairs.json. Deterministic: same kit in, same file out.

    PYTHONPATH=backend python eval/make_pairs.py

Positives are the 9 pairs we picked by hand from the dataset. Hard negatives ("same_area") share an `area` but have no
private fit (eval_rules.private_fit: p11/p22 word overlap, job change facing hiring, target company = other's employer).
Random negatives ("random") are a seeded sample of the remaining pairs, NOT filtered for fit: the blind labels
(`label_blind`) are what will catch a real match among them. Each draw uses its own generator derived from the base seed 11
(`Random("11-same_area")`, `Random("11-random")`) so the two samples are not correlated. The file holds ids only, no kit text.
"""
from __future__ import annotations

import itertools
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.matching import vault  # noqa: E402
from app.platform.paths import JSON_DIR  # noqa: E402
from eval_rules import private_fit, seed_vault  # noqa: E402

SEED = 11
POSITIVES = [("R170", "R171"), ("R171", "R172"), ("R172", "R198"), ("R151", "R153"), ("R151", "R152"),
             ("R095", "R097"), ("R020", "R023"), ("R023", "R053"), ("R004", "R022")]
N_HARD, N_RANDOM = 10, 11
OUT = Path(__file__).resolve().parent / "pairs.json"


def load_kit() -> dict[str, dict]:
    rows = json.loads((JSON_DIR / "respuestas.json").read_text(encoding="utf-8"))
    return {r["id"]: r for r in rows}


def load_profiles(ids: list[str] | None = None) -> dict[str, dict]:
    """{id: {"row", "entry", "employers"}} for `ids` (default: everyone). Seeds the vault from the kit."""
    kit = load_kit()
    ids = sorted(kit) if ids is None else sorted(set(ids))
    seed_vault(ids)
    history = json.loads((JSON_DIR / "historial_laboral.json").read_text(encoding="utf-8"))
    employers: dict[str, list[str]] = {}
    for h in history:
        if h.get("actual") == "Sí" and h.get("empresa") != vault.SELF_EMPLOYED:
            employers.setdefault(h["persona_id"], []).append(h["empresa"])
    return {i: {"row": kit[i], "entry": vault.get(i), "employers": employers.get(i, [])} for i in ids}


def build_pairs() -> list[dict]:
    prof = load_profiles()
    ids = sorted(prof)
    taken = {frozenset(p) for p in POSITIVES}
    hard_pool = [(a, b) for a, b in itertools.combinations(ids, 2)
                 if frozenset((a, b)) not in taken and prof[a]["row"]["area"] == prof[b]["row"]["area"]
                 and not private_fit(prof[a], prof[b])]
    hard = random.Random(f"{SEED}-same_area").sample(hard_pool, N_HARD)
    taken |= {frozenset(p) for p in hard}
    rand_pool = [(a, b) for a, b in itertools.combinations(ids, 2) if frozenset((a, b)) not in taken]
    rand = random.Random(f"{SEED}-random").sample(rand_pool, N_RANDOM)

    def row(p: tuple[str, str], label: bool, kind: str) -> dict:
        return {"a": p[0], "b": p[1], "label": label, "kind": kind, "label_blind": None}

    return ([row(p, True, "research") for p in POSITIVES] + [row(p, False, "same_area") for p in hard]
            + [row(p, False, "random") for p in rand])


if __name__ == "__main__":
    OUT.write_text(json.dumps(build_pairs(), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {OUT}")
