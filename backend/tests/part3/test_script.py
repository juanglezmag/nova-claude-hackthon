import importlib

from app.interview import script
from app.interview.script import TOPICS, can_end


def test_five_topics_in_order():
    assert [t.id for t in TOPICS] == ["goal_now", "timing", "who_must_not_know", "what_you_offer", "how_to_approach"]
    assert all(set(t.question) == {"es", "en"} for t in TOPICS)
    assert script.OPENING["es"] and script.CLOSING["en"]


def test_every_question_stands_alone():
    """#321: a bare "By when?" read as a non sequitur; each question carries its own context."""
    for t in TOPICS:
        for lang in ("es", "en"):
            assert len(t.question[lang].split()) >= 5, (t.id, lang, t.question[lang])


def test_demo_profile_from_env(monkeypatch):
    monkeypatch.setenv("INTERVIEW_TOPICS", "goal_now,who_must_not_know")
    monkeypatch.setenv("INTERVIEW_SECONDS", "75")
    try:
        s = importlib.reload(script)
        assert s.REQUIRED == ["goal_now", "who_must_not_know"]
        assert s.TOTAL_SECONDS == 75 and s.HARD_CAP_SECONDS == 135
        assert s.can_end(0, 10, 2)
    finally:
        monkeypatch.undo()
        importlib.reload(script)


def test_cannot_end_early():
    assert not can_end(0, 60, 1)


def test_can_end_when_all_required_answered():
    assert can_end(0, 10, len(script.REQUIRED))


def test_can_end_at_hard_cap_even_if_silent():
    assert can_end(0, script.HARD_CAP_SECONDS, 0)


def test_script_prompt_mentions_rules():
    assert "end_interview" in script.script_prompt("en", "voice")
    text = script.script_prompt("en")
    assert "end_interview" not in text and "goal_now" in text


def test_bad_env_falls_back(monkeypatch, caplog):
    monkeypatch.setenv("INTERVIEW_SECONDS", "abc")
    monkeypatch.setenv("INTERVIEW_TOPICS", "goal_now,nonsense")
    try:
        s = importlib.reload(script)
        assert s.TOTAL_SECONDS == 360 and s.REQUIRED == ["goal_now"]
    finally:
        monkeypatch.undo()
        importlib.reload(script)
