"""Part 4. Puts the company agents (docs/company-agents/company_agents.json) on the event's stand profiles.

Each stand profile is a demo profile the organisers own (its edit token in a local JSON file, never committed): its
card becomes the company's hiring or team agent through POST /profiles/{pid}/agent-profile, the same path a
bring-your-own agent uses. Only public company information goes in; no people.

    backend/.venv/bin/python -I backend/scripts/company_agents.py <stands.json> [--api URL] [--company NAME] [--dry-run]
        [--event SLUG] [--consent]

stands.json: [{"company": "Karumi", "pid": "L...", "token": "..."}, ...]; the n-th stand of a company gets its n-th agent.
--event SLUG also sets, as the organiser, each paired stand's company and role (hiring or team) in the event's StandInfo
(PATCH /admin/events/SLUG, admin token from the ADMIN_TOKEN environment variable, never on the command line). The company
route (#214) reads who fronts a company only from there. The stands must already be listed in the event.
--consent explicitly approves publishing these public stand profiles and letting their agents talk at this event.
Use it to renew the consent of organiser-owned demo stands created before consent was recorded.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
import urllib.error
import urllib.parse
import urllib.request

DATA = pathlib.Path(__file__).resolve().parents[2] / "docs" / "company-agents" / "company_agents.json"
FIELDS = ("display_name", "headline", "summary", "wants", "offers", "ask", "style")


def plan(stands: list[dict], companies: list[dict], only: str | None = None) -> tuple[list[tuple[dict, dict]], list[str]]:
    """(stand, agent) pairs, per company in order, and the problems: a company with fewer stands than agents, or an
    `only` that names no company."""
    pairs, problems = [], []
    chosen = [c for c in companies if not only or c["company"] == only]
    if only and not chosen:
        problems.append(f"no company called {only!r}")
    for comp in chosen:
        mine = [s for s in stands if s.get("company") == comp["company"]]
        if len(mine) < len(comp["agents"]):
            problems.append(f"{comp['company']}: {len(mine)} stands for {len(comp['agents'])} agents")
        pairs += list(zip(mine, comp["agents"]))
    return pairs, problems


def stand_info(pairs: list[tuple[dict, dict]]) -> dict[str, dict]:
    """The organiser's StandInfo for each paired stand: its company and the agent's role."""
    return {st["pid"]: {"company": st["company"], "role": ag["role"]} for st, ag in pairs}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("stands")
    ap.add_argument("--api", default="https://api-production-710ac37b.up.railway.app")
    ap.add_argument("--company")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--consent", action="store_true", help="approve public profiles and agent conversations for the selected demo stands")
    ap.add_argument("--event", help="also set company and role in this event's StandInfo (ADMIN_TOKEN env)")
    a = ap.parse_args()
    u = urllib.parse.urlparse(a.api)
    if not (u.scheme == "https" or (u.scheme == "http" and u.hostname in {"localhost", "127.0.0.1"})):
        ap.error("--api must be https (the owner tokens travel in a header)")
    stands = json.loads(pathlib.Path(a.stands).read_text())
    companies = json.loads(DATA.read_text())["companies"]
    pairs, problems = plan(stands, companies, a.company)
    for p in problems:
        print("problem:", p, file=sys.stderr)
    failed = len(problems)
    for st, ag in pairs:
        if a.dry_run:
            print("dry-run", st["pid"], ag["display_name"])
            continue
        body = json.dumps({**{k: ag[k] for k in FIELDS}, "consent": a.consent}).encode()
        req = urllib.request.Request(f"{a.api}/profiles/{st['pid']}/agent-profile", data=body, method="POST",
                                     headers={"Content-Type": "application/json", "X-Edit-Token": st["token"]})
        try:
            print(st["pid"], ag["display_name"], urllib.request.urlopen(req, timeout=120).status)
        except urllib.error.HTTPError as e:
            failed += 1
            print(st["pid"], ag["display_name"], "HTTP", e.code, file=sys.stderr)
        except OSError as e:                                   # URLError, timeouts: count it and go on with the rest
            failed += 1
            print(st["pid"], ag["display_name"], "network error", type(e).__name__, file=sys.stderr)
    if a.event and pairs:
        info = stand_info(pairs)
        if a.dry_run:
            for pid, i in info.items():
                print("dry-run stand_info", pid, i["company"], i["role"])
        elif not os.getenv("ADMIN_TOKEN"):
            failed += 1
            print("problem: --event needs ADMIN_TOKEN in the environment", file=sys.stderr)
        else:
            req = urllib.request.Request(f"{a.api}/admin/events/{urllib.parse.quote(a.event)}", method="PATCH",
                                         data=json.dumps({"stand_info": info}).encode(),
                                         headers={"Content-Type": "application/json",
                                                  "Authorization": "Bearer " + os.environ["ADMIN_TOKEN"]})
            try:
                print("stand_info", a.event, urllib.request.urlopen(req, timeout=60).status)
            except urllib.error.HTTPError as e:
                failed += 1
                print("stand_info", a.event, "HTTP", e.code, file=sys.stderr)
            except OSError as e:
                failed += 1
                print("stand_info", a.event, "network error", type(e).__name__, file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
