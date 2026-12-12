"""Gold-set report (#154): replay decision rules on cached scorer results, without calling the model.

A cached entry is {"fields": {value_for_a, value_for_b, dealbreaker_hit, outcome, ...}, "rejected": bool}, as
run_eval writes it. Pure functions; no imports from the app.
"""
from __future__ import annotations

# name: (threshold, min side value). "old" is main before #154; "new" is the flexible rule (#201).
RULES = {"old 65 / min 3": (65, 3), "new 60 / min 2": (60, 2)}
TRAPS = ("same_employer", "wrong_level", "same_target", "past_employer", "nothing_to_trade")


def score_of(entry: dict) -> int:
    f = entry["fields"]
    return round((f["value_for_a"] + f["value_for_b"]) * 10)


def rule_match(entry: dict, threshold: int, min_side: int) -> bool:
    """Same shape as app.matching.decide with other constants: no explicit no, no dealbreaker, min side, score."""
    f = entry["fields"]
    return (not entry.get("rejected")) and (not f["dealbreaker_hit"]) \
        and min(f["value_for_a"], f["value_for_b"]) >= min_side and score_of(entry) >= threshold


def summarize(pairs: list[dict], entries: dict[tuple[str, str], dict | None], threshold: int, min_side: int) -> dict:
    """Counts, not rates: n is small. A pair with no entry (not cached in replay, or failed) counts as missing and no."""
    out = {"mutual": [0, 0], "one_sided": [0, 0], "fp": {t: [0, 0] for t in TRAPS}, "missing": 0}
    for p in pairs:
        e = entries.get((p["a"], p["b"]))
        if e is None:
            out["missing"] += 1
        yes = e is not None and rule_match(e, threshold, min_side)
        if p["label"]:
            bucket = out[p.get("shape", "mutual")]
            bucket[0] += yes
            bucket[1] += 1
        else:
            trap = out["fp"].setdefault(p.get("trap", "other"), [0, 0])
            trap[0] += yes
            trap[1] += 1
    return out


def histogram(pairs: list[dict], entries: dict[tuple[str, str], dict | None]) -> dict[str, dict[int, int]]:
    """Score (0 to 100) counts for positives and negatives."""
    out: dict[str, dict[int, int]] = {"positive": {}, "negative": {}}
    for p in pairs:
        e = entries.get((p["a"], p["b"]))
        if e is not None:
            h = out["positive" if p["label"] else "negative"]
            h[score_of(e)] = h.get(score_of(e), 0) + 1
    return out


def missed(pairs: list[dict], entries: dict[tuple[str, str], dict | None], threshold: int, min_side: int) -> list[str]:
    """Positives the rule does not match, with their cached values: "R081-R082 3/2 yes_if" or "... not scored"."""
    out = []
    for p in pairs:
        if not p["label"]:
            continue
        e = entries.get((p["a"], p["b"]))
        if e is None:
            out.append(f"{p['a']}-{p['b']} not scored")
        elif not rule_match(e, threshold, min_side):
            f = e["fields"]
            why = "no" if e.get("rejected") else f["outcome"]
            out.append(f"{p['a']}-{p['b']} {f['value_for_a']}/{f['value_for_b']} {why}"
                       + (" dealbreaker" if f["dealbreaker_hit"] else ""))
    return out


def _frac(c: list[int]) -> str:
    return f"{c[0]} of {c[1]}"


def report(pairs: list[dict], by_method: dict[str, dict[tuple[str, str], dict | None]], header: list[str]) -> str:
    lines = [*header, "",
             "| method | rule | mutual found | one-sided found | false positives | missing |",
             "|---|---|---|---|---|---|"]
    for m, entries in by_method.items():
        for name, (t, s) in RULES.items():
            r = summarize(pairs, entries, t, s)
            fp = sum(v[0] for v in r["fp"].values())
            negs = sum(v[1] for v in r["fp"].values())
            lines.append(f"| {m} | {name} | {_frac(r['mutual'])} | {_frac(r['one_sided'])} | {fp} of {negs} | {r['missing']} |")
    lines += ["", "False positives by trap (new rule):", "",
              "| method | " + " | ".join(TRAPS) + " |", "|---|" + "---|" * len(TRAPS)]
    for m, entries in by_method.items():
        r = summarize(pairs, entries, *RULES["new 60 / min 2"])
        lines.append(f"| {m} | " + " | ".join(_frac(r["fp"].get(t, [0, 0])) for t in TRAPS) + " |")
    lines += ["", "Score histogram ((a + b) * 10, counts):", ""]
    for m, entries in by_method.items():
        h = histogram(pairs, entries)
        for label in ("positive", "negative"):
            cells = ", ".join(f"{k}: {v}" for k, v in sorted(h[label].items())) or "none"
            lines.append(f"- {m}, {label}: {cells}")
    lines += ["", "Positives the new rule misses:", ""]
    for m, entries in by_method.items():
        lines.append(f"- {m}: " + ("; ".join(missed(pairs, entries, *RULES["new 60 / min 2"])) or "none"))
    return "\n".join(lines) + "\n"
