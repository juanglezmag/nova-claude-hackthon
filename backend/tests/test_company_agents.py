"""Part 4. The company agents file and its loader: valid for the agent-profile endpoint, within the caps the server
would clip at, no orders to a model, paired to stands in order, and the script's errors and exit code."""
import importlib.util
import io
import json
import pathlib
import sys
import urllib.error

import pytest

from app.agents.card_guard import instruction_in
from app.main import PasteProfileBody
from app.platform.mcp_server import MAX_ITEMS, MAX_NAME, MAX_SUMMARY, MAX_TEXT

ROOT = pathlib.Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("company_agents", ROOT / "backend" / "scripts" / "company_agents.py")
ca = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ca)
COMPANIES = json.loads(ca.DATA.read_text())["companies"]
AGENTS = [ag for comp in COMPANIES for ag in comp["agents"]]


@pytest.mark.parametrize("ag", AGENTS, ids=[a["display_name"] for a in AGENTS])
def test_each_agent_is_valid_unclipped_and_speaks_for_a_team(ag):
    PasteProfileBody(**{k: ag[k] for k in ca.FIELDS})
    assert len(ag["display_name"]) <= MAX_NAME and " · " in ag["display_name"]       # "<Company> · <Team>", no person
    assert len(ag["headline"]) <= MAX_TEXT and len(ag["style"]) <= MAX_TEXT and len(ag["summary"]) <= MAX_SUMMARY
    for k in ("wants", "offers", "ask"):
        assert len(ag[k]) <= MAX_ITEMS and all(len(x) <= MAX_TEXT for x in ag[k]), k
    assert "never as one person" in ag["style"]
    for text in [ag["summary"], ag["style"], ag["headline"], *ag["wants"], *ag["offers"], *ag["ask"]]:
        assert instruction_in(text) is None, text


def test_every_company_names_its_sources():
    assert all(c["sources"] for c in COMPANIES)


def test_pairing_in_order_and_problems_reported():
    stands = [{"company": "Karumi", "pid": "a"}, {"company": "Karumi", "pid": "c"}, {"company": "Karumi", "pid": "d"},
              {"company": "Nova", "pid": "b"}]
    pairs, problems = ca.plan(stands, COMPANIES, "Karumi")
    assert [(s["pid"], ag["role"]) for s, ag in pairs] == [("a", "hiring"), ("c", "team")] and problems == []
    _, problems = ca.plan(stands, COMPANIES, "Nova")
    assert problems == ["Nova: 1 stands for 2 agents"]
    assert ca.plan(stands, COMPANIES, "Karumy")[1] == ["no company called 'Karumy'"]


def _run(monkeypatch, tmp_path, stands, urlopen, *args):
    f = tmp_path / "stands.json"
    f.write_text(json.dumps(stands))
    monkeypatch.setattr(ca.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(sys, "argv", ["x", str(f), *args])
    out, err = io.StringIO(), io.StringIO()
    monkeypatch.setattr(sys, "stdout", out)
    monkeypatch.setattr(sys, "stderr", err)
    return ca.main(), out.getvalue() + err.getvalue()


def test_main_goes_on_after_a_network_error_and_never_prints_the_token(monkeypatch, tmp_path):
    stands = [{"company": "Karumi", "pid": "a", "token": "SECRET-TOKEN"}, {"company": "Karumi", "pid": "c", "token": "SECRET-TOKEN"}]
    calls = []

    def urlopen(req, timeout=0):
        calls.append(req.full_url)
        assert req.headers["X-edit-token"] == "SECRET-TOKEN"
        if len(calls) == 1:
            raise urllib.error.URLError("down")

        class R:
            status = 200
        return R()

    code, text = _run(monkeypatch, tmp_path, stands, urlopen, "--company", "Karumi")
    assert code == 1 and len(calls) == 2 and "SECRET-TOKEN" not in text


def test_main_refuses_plain_http_and_dry_run_sends_nothing(monkeypatch, tmp_path):
    stands = [{"company": "Karumi", "pid": "a", "token": "t"}, {"company": "Karumi", "pid": "c", "token": "t"}]
    for bad in ("http://example.com", "http://localhost.example.com"):
        with pytest.raises(SystemExit):
            _run(monkeypatch, tmp_path, stands, None, "--api", bad)
    code, text = _run(monkeypatch, tmp_path, stands, lambda *a, **k: pytest.fail("sent"), "--company", "Karumi", "--dry-run")
    assert code == 0 and text.count("dry-run") == 2
