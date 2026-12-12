"""Part 4. Puts the company agents (docs/company-agents/company_agents.json) on the event's stand profiles.

Each stand profile is a demo profile the organisers own (its edit token in a local JSON file, never committed): its
card becomes the company's hiring or team agent through POST /profiles/{pid}/agent-profile, the same path a
bring-your-own agent uses. Only public company information goes in; no people.

    python3 -I backend/scripts/company_agents.py <stands.json> [--api URL] [--company NAME] [--dry-run]

stands.json: [{"company": "Karumi", "pid": "L...", "token": "..."}, ...]; the n-th stand of a company gets its n-th agent.
"""
import argparse
import json
import pathlib
import sys
import urllib.error
import urllib.request

DATA = pathlib.Path(__file__).resolve().parents[2] / "docs" / "company-agents" / "company_agents.json"
FIELDS = ("display_name", "headline", "summary", "wants", "offers", "ask", "style")


def plan(stands: list[dict], companies: list[dict], only: str | None = None) -> list[tuple[dict, dict]]:
    """(stand, agent) pairs: per company, stands and agents in order; extra stands or agents are left out."""
    pairs = []
    for comp in companies:
        if only and comp["company"] != only:
            continue
        mine = [s for s in stands if s.get("company") == comp["company"]]
        pairs += list(zip(mine, comp["agents"]))
    return pairs


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("stands")
    ap.add_argument("--api", default="https://api-production-710ac37b.up.railway.app")
    ap.add_argument("--company")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    stands = json.loads(pathlib.Path(a.stands).read_text())
    companies = json.loads(DATA.read_text())["companies"]
    failed = 0
    for st, ag in plan(stands, companies, a.company):
        if a.dry_run:
            print("dry-run", st["pid"], ag["display_name"])
            continue
        body = json.dumps({k: ag[k] for k in FIELDS}).encode()
        req = urllib.request.Request(f"{a.api}/profiles/{st['pid']}/agent-profile", data=body, method="POST",
                                     headers={"Content-Type": "application/json", "X-Edit-Token": st["token"]})
        try:
            print(st["pid"], ag["display_name"], urllib.request.urlopen(req, timeout=120).status)
        except urllib.error.HTTPError as e:
            failed += 1
            print(st["pid"], ag["display_name"], "HTTP", e.code, file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
