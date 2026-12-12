"""Part 4. D10 + C10: the match email starts from intros._notify_match, called when a meeting becomes confirmed."""
from app import people
from app.platform import intros
from app.platform.models import Intro, Meeting
from app.contracts import now


def _intro(iid="i-mail", *, confirmed=False):
    meeting = Meeting(at=now(), place="Café", proposed_by="a", status="confirmed", agreed=True, updated_at=now())
    return Intro(id=iid, match_id="c", a_id="a", b_id="b", score=80, first_question="q", from_id="a", to_id="b",
                 status="accepted", created_at=now(), decided_at=now(), meeting=meeting if confirmed else None)


def test_double_yes_alone_sends_no_email(monkeypatch):
    """C10 (#297): the match email goes out when the meeting is confirmed, not when the intro is accepted."""
    sent = []
    monkeypatch.setattr(people, "notify_match", lambda intro: sent.append(intro.id), raising=False)
    monkeypatch.setitem(intros.store.intros, "i-mail", _intro())
    monkeypatch.setattr(intros.karumi, "prepare_soon", lambda iid: None)
    intros._double_yes("a", "i-mail")
    assert sent == []
    intros._notify_match("i-mail")
    assert sent == []
    confirmed = _intro(confirmed=True)
    legacy = confirmed.meeting.model_copy(update={"by_agents": True, "agreed": False})
    intros.store.intros["i-mail"] = confirmed.model_copy(update={"meeting": legacy})
    intros._notify_match("i-mail")
    assert sent == []
    intros.store.intros["i-mail"] = confirmed
    intros._notify_match("i-mail")
    intros._notify_match("i-mail")
    assert sent == ["i-mail"]


def test_missing_or_failing_notify_never_breaks_the_yes(monkeypatch):
    monkeypatch.setitem(intros.store.intros, "i-mail", _intro(confirmed=True))
    monkeypatch.setattr(intros.karumi, "prepare_soon", lambda iid: None)
    monkeypatch.delattr(people, "notify_match", raising=False)
    intros._notify_match("i-mail")                                     # Part 1's function not there yet: no-op
    monkeypatch.setattr(people, "notify_match", lambda intro: (_ for _ in ()).throw(RuntimeError("smtp")), raising=False)
    intros._notify_match("i-mail")                                     # a failure is logged, not raised


def test_no_intro_id_no_email(monkeypatch):
    sent = []
    monkeypatch.setattr(people, "notify_match", lambda intro: sent.append(intro), raising=False)
    intros._double_yes("a")
    assert sent == []
