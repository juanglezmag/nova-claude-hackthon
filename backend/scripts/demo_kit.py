"""Part 4, F2 (#284). Before the demo: check production, list what the room shows, remove test sign-ups, and a load
test with N people joining and running at once (like phones after the QR).

    backend/.venv/bin/python -I backend/scripts/demo_kit.py check            # health, ready, stands, live sign-ups
    backend/.venv/bin/python -I backend/scripts/demo_kit.py remove ID [ID…]  # admin erase of live test profiles
    backend/.venv/bin/python -I backend/scripts/demo_kit.py load 5           # 5 joins + runs in parallel, then deleted

remove needs ADMIN_TOKEN in the environment (never printed). load spends real model calls (one run each).
Warm the pair cache with backend/scripts/warm.sh after the load test, not during the demo.
"""
from __future__ import annotations

import concurrent.futures as cf
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API = os.getenv("DEMO_API", "https://api-production-710ac37b.up.railway.app").rstrip("/")
WEB = os.getenv("DEMO_WEB", "https://getbeforehand.vercel.app").rstrip("/")
EVENT = os.getenv("DEMO_EVENT", "nova-claude-hackathon")

CVS = [  # synthetic candidates, no real people
    ("Load Test A", "Physics degree, 3 years in operations consulting for hospitals, 1 year product owner at a health-tech startup.",
     "An AI product manager role in Madrid", "Product discovery, SQL, stakeholder work"),
    ("Load Test B", "Full-stack engineer, 4 years TypeScript and Python, built browser automation tools.",
     "A product engineer role at an AI startup", "Shipping fast, browser automation"),
    ("Load Test C", "Data engineer, 3 years of pipelines in Python at a fintech.", "An AI engineer role in Barcelona or Madrid",
     "Data pipelines, evaluation"),
    ("Load Test D", "Primary school teacher, organises school events.", "A community or events role", "Organising events"),
    ("Load Test E", "Backend engineer, distributed systems in Go and Python, 5 years.", "Voice AI or real-time systems",
     "Distributed systems, reliability"),
]


def call(method: str, path: str, data: bytes | None = None, headers: dict | None = None, timeout: float = 30):
    req = urllib.request.Request(API + path, data=data, method=method, headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        body = r.read()
        return r.status, (json.loads(body) if body and r.headers.get_content_type() == "application/json" else body)


def check() -> int:
    bad = 0
    for path in ("/health", "/ready"):
        status, body = call("GET", path)
        print(path, status, json.dumps(body)[:120])
    _, rows = call("GET", "/event/attendees")
    stands = [r for r in rows if r.get("is_stand")]
    print(f"{len(rows)} attendees, {len(stands)} stands")
    for s in stands:
        ok = " · " in s["name"] and bool(s.get("looks_for", True))
        bad += not ok
        print(("  ok  " if ok else "  !!  ") + f"{s['name']} ({s.get('company', '?')})")
    live = [r for r in rows if r.get("source") == "live" and not r.get("is_stand")]
    print(f"{len(live)} live sign-ups (remove test ones with: remove ID):")
    for r in live:
        print(f"  {r['id']}  {r['name'][:40]}  | {r['headline'][:50]}")
    print("QR link:", f"{WEB}/join?event={EVENT}")
    return 1 if bad else 0


def remove(ids: list[str]) -> int:
    token = os.getenv("ADMIN_TOKEN", "")
    if not token:
        print("set ADMIN_TOKEN", file=sys.stderr)
        return 2
    failed = 0
    for pid in ids:
        try:
            status, _ = call("DELETE", f"/admin/profiles/{urllib.parse.quote(pid)}", headers={"Authorization": f"Bearer {token}"})
            print(pid, status)
        except urllib.error.HTTPError as e:
            failed += 1
            print(pid, "HTTP", e.code, file=sys.stderr)
    return 1 if failed else 0


def _one(i: int) -> dict:
    name, cv, want, offer = CVS[i % len(CVS)]
    form = urllib.parse.urlencode({"name": f"{name} {i}", "cv_text": cv, "interests": want, "offers": offer}).encode()
    t0 = time.time()
    status, made = call("POST", f"/events/{EVENT}/profiles", form, {"Content-Type": "application/x-www-form-urlencoded"}, 120)
    pid, tok = made["profile_id"], made["edit_token"]
    out = {"pid": pid, "joined_s": round(time.time() - t0, 1)}
    try:
        t1 = time.time()
        for tries in range(20):                     # busy (429): wait and try again, as the web page does
            try:
                _, body = call("GET", f"/profiles/{pid}/run", headers={"X-Edit-Token": tok}, timeout=240)  # SSE to done
                break
            except urllib.error.HTTPError as e:
                if e.code != 429 or tries == 19:
                    raise
                out["busy_retries"] = tries + 1
                time.sleep(6)
        text = body.decode() if isinstance(body, bytes) else str(body)
        done = [json.loads(line[5:]) for line in text.splitlines() if line.startswith("data:") and '"matches"' in line]
        out.update(run_s=round(time.time() - t1, 1), done=done[-1] if done else None)
    except Exception as e:
        out["error"] = f"{type(e).__name__} {getattr(e, 'code', '')}".strip()
    finally:
        try:
            call("DELETE", f"/profiles/{pid}", headers={"X-Edit-Token": tok})
            out["deleted"] = True
        except Exception:
            out["deleted"] = False
    return out


def load(n: int) -> int:
    with cf.ThreadPoolExecutor(max_workers=n) as ex:
        results = list(ex.map(_one, range(n)))
    for r in results:
        print(json.dumps(r))
    bad = [r for r in results if r.get("error") or not r.get("done") or r["done"].get("errors") or not r.get("deleted")]
    slow = max((r.get("run_s", 999) for r in results), default=0)
    print(f"{n - len(bad)}/{n} ok, slowest run {slow} s")
    return 1 if bad or slow > 90 else 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "check":
        sys.exit(check())
    if cmd == "remove":
        sys.exit(remove(sys.argv[2:]))
    if cmd == "load":
        sys.exit(load(int(sys.argv[2]) if len(sys.argv) > 2 else 5))
    print(__doc__)
    sys.exit(2)
