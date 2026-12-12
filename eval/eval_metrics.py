"""Pure scoring for the eval. No imports from the app, no I/O."""
from __future__ import annotations


def score(pairs: list[dict], predicted: dict[tuple[str, str], bool]) -> dict:
    """Accuracy, precision, recall and the always-no baseline.

    `pairs` rows carry "a", "b" and a boolean "label"; `predicted` maps (a, b) to the method's yes/no.
    A pair with no prediction counts as "no". Precision is 0.0 when nothing was predicted yes.
    """
    tp = fp = fn = tn = 0
    for p in pairs:
        yes = bool(predicted.get((p["a"], p["b"]), False))
        if p["label"]:
            tp, fn = tp + yes, fn + (not yes)
        else:
            fp, tn = fp + yes, tn + (not yes)
    n = len(pairs)
    return {
        "n": n, "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "accuracy": (tp + tn) / n if n else 0.0,
        "precision": tp / (tp + fp) if tp + fp else 0.0,
        "recall": tp / (tp + fn) if tp + fn else 0.0,
        "always_no_accuracy": sum(1 for p in pairs if not p["label"]) / n if n else 0.0,
    }
