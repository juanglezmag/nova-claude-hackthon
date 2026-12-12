"""Part 4. D10: the match email starts from intros._double_yes, the one place every double yes passes (web and MCP)."""
from app import people
from app.platform import intros
from app.platform.models import Intro
from app.contracts import now


def _intro(iid="i-mail"):
    return Intro(id=iid, match_id="c", a_id="a", b_id="b", score=80, first_question="q", from_id="a", to_id="b",
                 status="accepted", created_at=now(), decided_at=now())


def test_double_yes_calls_notify_match_once(monkeypatch):
    sent = []
    monkeypatch.setattr(people, "notify_match", lambda intro: sent.append(intro.id), raising=False)
    monkeypatch.setitem(intros.store.intros, "i-mail", _intro())
    monkeypatch.setattr(intros.karumi, "prepare_soon", lambda iid: None)
    intros._double_yes("a", "i-mail")
    assert sent == ["i-mail"]


def test_missing_or_failing_notify_never_breaks_the_yes(monkeypatch):
    monkeypatch.setitem(intros.store.intros, "i-mail", _intro())
    monkeypatch.setattr(intros.karumi, "prepare_soon", lambda iid: None)
    monkeypatch.delattr(people, "notify_match", raising=False)
    intros._double_yes("a", "i-mail")                                  # Part 1's function not there yet: no-op
    monkeypatch.setattr(people, "notify_match", lambda intro: (_ for _ in ()).throw(RuntimeError("smtp")), raising=False)
    intros._double_yes("a", "i-mail")                                  # a failure is logged, not raised


def test_no_intro_id_no_email(monkeypatch):
    sent = []
    monkeypatch.setattr(people, "notify_match", lambda intro: sent.append(intro), raising=False)
    intros._double_yes("a")
    assert sent == []
