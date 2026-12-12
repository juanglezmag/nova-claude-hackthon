"""Part 1, C7 (#37): test sign-ups built from the synthetic hackathon profiles, no LLM.

Print the payloads:   python -m app.people.test_users [--n 5]
Sign them up live:    python -m app.people.test_users --api http://localhost:8000 [--n 5]
"""
from __future__ import annotations

import argparse
import json
import urllib.parse
import urllib.request

from app.people.hackathon import SYNTHETIC_FILE

SEGMENT_ORDER = ["Founder", "Engineer", "Product", "Business", "Student", "Independent"]


def _join(items: list[str]) -> str:
    return ", ".join(x for x in items if x)


def test_signups(n: int = 5) -> list[dict]:
    """n sign-ups (name, interests, offers, cv_text), one segment at a time round-robin.

    Names end in "(test)". Fields are the same ones POST /profiles takes.
    """
    rows = json.loads(SYNTHETIC_FILE.read_text(encoding="utf-8"))
    by_segment: dict[str, list[dict]] = {s: [] for s in SEGMENT_ORDER}
    for r in rows:
        by_segment.setdefault(r.get("segment", ""), []).append(r)
    picked: list[dict] = []
    depth = 0
    while len(picked) < n:
        added = False
        for seg in by_segment:
            if depth < len(by_segment[seg]) and len(picked) < n:
                picked.append(by_segment[seg][depth])
                added = True
        if not added:
            break
        depth += 1
    out = []
    for r in picked:
        cv = f"{r['bio']} Busco: {_join(r.get('seeking', []))}. Objetivo: {r.get('event_goal', '')}"
        out.append({
            "name": f"{r['name']} (test)",
            "interests": _join(list(r.get("interests", [])) + [r.get("event_goal", "")]),
            "offers": _join(r.get("offering", [])),
            "cv_text": cv,
            "segment": r.get("segment", ""),
        })
    return out


def _post(api: str, payload: dict) -> dict:
    form = {k: v for k, v in payload.items() if k != "segment"}
    req = urllib.request.Request(api.rstrip("/") + "/profiles", data=urllib.parse.urlencode(form).encode(), method="POST")
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read())


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--api", help="API base URL; without it only the payloads are printed")
    ap.add_argument("--n", type=int, default=5)
    args = ap.parse_args(argv)
    signups = test_signups(args.n)
    if not args.api:
        print(json.dumps(signups, indent=2, ensure_ascii=False))
        return 0
    failed = 0
    for s in signups:
        try:
            res = _post(args.api, s)
            print(f"{s['name']}: {res['profile_id']}  {args.api.rstrip('/')}/profiles/{res['profile_id']}/run")
        except Exception as e:  # keep going, report at the end
            failed += 1
            print(f"{s['name']}: FAILED {e}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
