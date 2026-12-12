"""BEER1 (#337): highlights of a person-to-person conversation. Stubs only: no Claude call."""
from types import SimpleNamespace

import pytest

from app.contracts import AgentCard, Conversation, Person, Turn
from app.people import highlights as hl
from app.platform.store import store

PRIVATE = {
    "private_goal": "quiero dejar mi empresa en secreto antes de marzo",
    "ask": "busco cofundador tecnico con capital propio",
    "dealbreaker": "nunca trabajaria con consultoras grandes",
}


@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    monkeypatch.setattr(store, "highlights", {})
    monkeypatch.setattr(store, "people", {})
    store.people["a"] = Person(id="a", source="live", display_name="Ana", email="ana@example.com")
    store.people["b"] = Person(id="b", source="live", display_name="Bruno")


def cards():
    a = AgentCard(person_id="a", summary="Ana builds robots.", wants=["hardware people"], offers=["ROS help"],
                  private_goal=PRIVATE["private_goal"], ask=[PRIVATE["ask"]], interests=["escalada", "jazz"])
    b = AgentCard(person_id="b", summary="Bruno makes games.", wants=["artists"], offers=["Unity tips"],
                  dealbreakers=[PRIVATE["dealbreaker"]], interests=["Jazz"])
    return a, b


def conv(cid="c1"):
    return Conversation(id=cid, a_id="a", b_id="b", turns=[Turn(speaker="a", text="Hola, me encanta el jazz."),
                                                           Turn(speaker="b", text="¡A mí también! Toco el bajo.")])


class Stub:
    """An Anthropic client whose messages.parse returns the given items and counts its calls."""

    def __init__(self, items, stop="end_turn"):
        self.calls = 0
        self.seen = []
        self.items, self.stop = items, stop
        self.messages = self

    def parse(self, **kw):
        self.calls += 1
        self.seen.append(kw)
        draft = hl._Draft(highlights=[hl._Item(kind=k, text=t) for k, t in self.items])
        return SimpleNamespace(parsed_output=draft, stop_reason=self.stop,
                               usage=SimpleNamespace(input_tokens=1, output_tokens=1))


def leaks(out):
    text = " ".join(h.text for h in out).casefold()
    return [v for v in [*PRIVATE.values(), "ana@example.com"] if v.casefold() in text]


def test_no_private_field_reaches_the_output():
    stub = Stub([("funny", f"Ana confesó: {PRIVATE['private_goal']}"),
                 ("common", "Los dos adoran el jazz y tocan de oído."),
                 ("curious", f"Bruno dijo que {PRIVATE['dealbreaker']}."),
                 ("curious", f"Escríbele a ana@example.com o a {PRIVATE['ask']}"),
                 ("funny", "Bruno toca el bajo desde los doce años."),
                 ("curious", "Ana tiene un robot que riega sus plantas.")])
    a, b = cards()
    out = hl.highlights(conv(), a, b, client=stub)
    assert leaks(out) == []
    assert 3 <= len(out) <= 5
    assert {h.text for h in out} >= {"Los dos adoran el jazz y tocan de oído.", "Bruno toca el bajo desde los doce años."}


def test_the_model_never_sees_private_fields():
    stub = Stub([("funny", "Uno"), ("common", "Dos"), ("curious", "Tres")])
    a, b = cards()
    hl.highlights(conv(), a, b, client=stub)
    sent = str(stub.seen[0]["messages"])
    for v in [*PRIVATE.values(), "ana@example.com"]:
        assert v not in sent


def test_a_second_call_does_not_hit_the_model():
    stub = Stub([("funny", "Uno muy bueno"), ("common", "Dos en común"), ("curious", "Tres curioso")])
    a, b = cards()
    first = hl.highlights(conv(), a, b, client=stub)
    second = hl.highlights(conv(), a, b, client=stub)
    assert stub.calls == 1 and first == second
    assert store.highlights["c1"] == first


def test_text_is_at_most_120_characters():
    long = "Los dos descubrieron que " + "les encanta el jazz de los años cincuenta y la música de cine " * 5
    stub = Stub([("funny", long), ("common", "x " * 200), ("curious", "Corto.")])
    a, b = cards()
    out = hl.highlights(conv(), a, b, client=stub)
    assert out and all(len(h.text) <= 120 for h in out)


def test_mock_is_fixed_and_clean(monkeypatch):
    monkeypatch.setenv("MOCK_LLM", "1")
    a, b = cards()
    out = hl.highlights(conv("c2"), a, b)
    assert [h.kind for h in out] == ["funny", "common", "curious"]
    assert "jazz" in out[1].text.casefold()            # a public interest both share
    assert leaks(out) == [] and all(len(h.text) <= 120 for h in out)


def test_a_failed_call_is_not_cached():
    stub = Stub([("funny", "x")], stop="max_tokens")
    a, b = cards()
    out = hl.highlights(conv("c3"), a, b, client=stub)
    assert out and "c3" not in store.highlights


class CutOff:
    """A client whose reply is cut off mid-JSON: messages.parse raises pydantic's ValidationError (seen in production)."""

    def __init__(self):
        self.messages = self

    def parse(self, **kw):
        hl._Draft.model_validate_json('{"highlights":[{"kind":"funny","text":"Los dos')


def test_a_reply_cut_off_mid_json_gives_fixed_highlights_not_an_error():
    a, b = cards()
    out = hl.highlights(conv("c4"), a, b, client=CutOff())
    assert len(out) >= 3 and "c4" not in store.highlights   # the fixed lines, not cached: the next open tries again
