from app.matching import claude_client
from app.matching.cli import main
from app.matching.mediator import Score, Words


def fake_ask(model, system, user, schema, max_tokens=8000):
    if schema is Score:
        return Score(value_for_a=5, value_for_b=5, dealbreaker_hit=False, outcome="yes", has_public_topic=True)
    return Words(topic="Data tools", reasons=["Both build data"], evidence=[], first_question="What do you build?")


def test_judge_and_brief(real_parts, monkeypatch, capsys):
    monkeypatch.setattr(claude_client, "ask", fake_ask)
    assert main(["judge", "R001", "R002"]) == 0
    assert '"a_id": "R001"' in capsys.readouterr().out
    assert main(["brief", "R001"]) == 0
    out = capsys.readouterr().out
    assert "What do you build?" in out
