"""C7: test sign-ups from synthetic profiles. No network."""
import json
import urllib.request

from app.people import test_users as tu
from app.people.hackathon import SYNTHETIC_FILE

LIMITS = {"name": 100, "interests": 1000, "offers": 1000, "cv_text": 20000}


def test_five_valid_payloads():
    s = tu.test_signups()
    assert len(s) == 5 and len({x["name"] for x in s}) == 5
    for x in s:
        assert x["name"].endswith("(test)") and x["interests"] and x["offers"] and x["cv_text"]
        assert all(len(x[k]) <= m for k, m in LIMITS.items())


def test_segment_variety_and_synthetic_only():
    s = tu.test_signups()
    assert {x["segment"] for x in s} == {"Founder", "Engineer", "Product", "Business", "Student"}
    rows = json.loads(SYNTHETIC_FILE.read_text(encoding="utf-8"))
    assert all(r["is_synthetic"] for r in rows)
    names = {r["name"] for r in rows}
    assert all(x["name"].removesuffix(" (test)") in names for x in s)


def test_without_api_makes_no_requests(monkeypatch, capsys):
    def boom(*a, **k):
        raise AssertionError("network used")
    monkeypatch.setattr(urllib.request, "urlopen", boom)
    assert tu.main([]) == 0
    assert len(json.loads(capsys.readouterr().out)) == 5
