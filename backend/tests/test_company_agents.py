"""Part 4. The company agents file: valid for the agent-profile endpoint, no people, and paired to stands in order."""
import importlib.util
import json
import pathlib

from app.main import PasteProfileBody
from app.platform.mcp_server import MAX_ITEMS, MAX_SUMMARY, MAX_TEXT

ROOT = pathlib.Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("company_agents", ROOT / "backend" / "scripts" / "company_agents.py")
ca = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ca)
COMPANIES = json.loads(ca.DATA.read_text())["companies"]


def test_every_agent_is_a_valid_profile_within_the_caps():
    for comp in COMPANIES:
        assert comp["sources"], comp["company"]
        for ag in comp["agents"]:
            PasteProfileBody(**{k: ag[k] for k in ca.FIELDS})
            assert len(ag["summary"]) <= MAX_SUMMARY
            for k in ("wants", "offers", "ask"):
                assert len(ag[k]) <= MAX_ITEMS and all(len(x) <= MAX_TEXT for x in ag[k]), (ag["display_name"], k)
            assert ag["display_name"].startswith(comp["company"].split()[0])          # the company, not a person
            assert "never as one person" in ag["style"]


def test_stands_get_agents_in_order_per_company():
    stands = [{"company": "Karumi", "pid": "a"}, {"company": "Nova", "pid": "b"}, {"company": "Karumi", "pid": "c"},
              {"company": "Karumi", "pid": "d"}]
    pairs = ca.plan(stands, COMPANIES)
    karumi = [(s["pid"], ag["role"]) for s, ag in pairs if s["company"] == "Karumi"]
    assert karumi == [("a", "hiring"), ("c", "team")]                                # a third stand gets nothing
    assert [s["pid"] for s, _ in ca.plan(stands, COMPANIES, "Nova")] == ["b"]
