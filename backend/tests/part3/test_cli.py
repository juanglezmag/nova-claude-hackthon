from app import agents, people
from app.contracts import AgentCard, Conversation, Person, Turn
from app.matching import claude_client
from app.matching.cli import main
from app.matching.mediator import Score, Words
from app.matching.shortlisting import Pick, Picks


def fake_ask(model, system, user, schema, max_tokens=8000):
    if schema is Picks:
        return Picks(picks=[Pick(person_id="R151", score=0.9, why="fit")])
    if schema is Score:
        return Score(value_for_a=5, value_for_b=5, dealbreaker_hit=False, outcome="yes", has_public_topic=True)
    return Words(topic="Data tools", reasons=["Both build data"], evidence=[], first_question="What do you build?")


def test_judge_and_brief(real_parts, monkeypatch, capsys):
    monkeypatch.setattr(claude_client, "ask", fake_ask)
    monkeypatch.setattr(people, "load_event_attendees", lambda eid: [
        Person(id=i, source="dataset", display_name=i) for i in ("R001", "R002")])
    monkeypatch.setattr(agents, "build_card", lambda p: AgentCard(person_id=p.id, summary=p.id, wants=[], offers=[]))
    monkeypatch.setattr(agents, "converse", lambda a, b, **kw: Conversation(
        id="c", a_id=a.person_id, b_id=b.person_id, turns=[Turn(speaker=a.person_id, text="hello")]))
    assert main(["judge", "R001", "R002"]) == 0
    assert '"a_id": "R001"' in capsys.readouterr().out
    assert main(["brief", "R001"]) == 0
    out = capsys.readouterr().out
    assert "What do you build?" in out
