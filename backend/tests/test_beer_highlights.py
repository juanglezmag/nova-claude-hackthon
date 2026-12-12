"""BEER1 (#337): highlights of a person-to-person conversation. Stubs only: no Claude call."""
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from app.contracts import AgentCard, Conversation, Person, Turn
from app.people import highlights as hl
from app.platform.intros import BAR
from app.platform.models import Highlight, Intro, Meeting
from app.platform.store import Store, store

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
    assert [h.kind for h in out] == ["common", "curious"]   # BEER5: fun facts from the public hobbies, no filler
    assert "jazz" in out[0].text.casefold() and hl.is_fun(out)
    assert leaks(out) == [] and all(len(h.text) <= 120 for h in out)


def test_a_failed_call_is_not_cached():
    stub = Stub([("funny", "x")], stop="max_tokens")
    a, b = cards()
    out = hl.highlights(conv("c3"), a, b, client=stub)
    assert out and "c3" not in store.highlights


# ---- BEER4: English ------------------------------------------------------------------------------------------------

OLD_ROW = [Highlight(kind="funny", text="Los dos agentes se cayeron bien."), Highlight(kind="common", text="Os gusta el jazz."),
           Highlight(kind="curious", text="Nadie lo esperaba.")]                    # saved before BEER4: no `lang`


def test_fixed_lines_and_prompt_are_in_english(monkeypatch):
    monkeypatch.setenv("MOCK_LLM", "1")
    a, b = cards()
    out = [h.text for h in hl.highlights(conv(), a, b)]
    assert out[0] == "Common ground: jazz."
    text = " ".join(h.text for h in hl.FIXED) + hl.PROMPT_PATH.read_text(encoding="utf-8")
    assert text.isascii() and "Write in English" in text and "Spanish" not in text
    assert BAR == "Bar after the event"


def test_spanish_rows_are_made_again_once_in_english():
    store.highlights["c1"] = list(OLD_ROW)
    stub = Stub([("funny", "One"), ("common", "Two"), ("curious", "Three")])
    a, b = cards()
    out = hl.highlights(conv(), a, b, client=stub)
    assert [h.text for h in out] == ["One", "Two", "Three"] and store.highlights["c1"] == out
    hl.highlights(conv(), a, b, client=stub)
    assert stub.calls == 1


def test_a_spanish_row_stays_when_the_model_fails():
    store.highlights["c1"] = list(OLD_ROW)
    a, b = cards()
    hl.highlights(conv(), a, b, client=Stub([("funny", "x")], stop="max_tokens"))
    assert store.highlights["c1"] == OLD_ROW


def test_rows_saved_in_spanish_load_from_disk(tmp_path):
    """Production keeps its database: the old bar name reads in English and the old highlights are still there."""
    path = str(tmp_path / "s.sqlite")
    now = datetime(2026, 12, 13, 19, tzinfo=timezone.utc)
    first = Store(path)
    first.highlights["c1"] = OLD_ROW
    for iid, place in (("i1", "Bar after the event"), ("i2", "Stand 2")):
        first.intros[iid] = Intro(id=iid, kind="beer", match_id="c1", a_id="a", b_id="b", score=0, first_question="",
                                  from_id="a", to_id="b", status="accepted", created_at=now,
                                  meeting=Meeting(at=now, place=place, proposed_by="a", status="confirmed", updated_at=now))
    first.db.x("UPDATE intros SET json = replace(json, 'Bar after the event', 'Bar tras el evento')")
    first.db.x("UPDATE highlights SET json = replace(json, ',\"lang\":\"\"', '')")
    assert "lang" not in first.db.q("SELECT json FROM highlights")[0]["json"]
    again = Store(path)
    assert {i.id: i.meeting.place for i in again.intros.values()} == {"i1": BAR, "i2": "Stand 2"}
    assert again.highlights["c1"] == OLD_ROW

class CutOff:
    """A client whose reply is cut off mid-JSON: messages.parse raises pydantic's ValidationError (seen in production)."""

    def __init__(self):
        self.messages = self

    def parse(self, **kw):
        hl._Draft.model_validate_json('{"highlights":[{"kind":"funny","text":"Los dos')


def test_a_reply_cut_off_mid_json_gives_fixed_highlights_not_an_error():
    a, b = cards()
    out = hl.highlights(conv("c4"), a, b, client=CutOff())
    assert out and "c4" not in store.highlights   # the fixed lines, not cached: the next open tries again


def test_no_fun_no_filler(monkeypatch):
    """BEER5 (#352): the model may say nothing was fun; that is saved as [] and the tab hides it."""
    stub = Stub([])
    a, b = cards()
    assert hl.highlights(conv("c9"), a, b, client=stub) == [] and store.highlights["c9"] == []
    assert not hl.is_fun([]) and not hl.is_fun(list(hl.FIXED))
    monkeypatch.setenv("MOCK_LLM", "1")
    dull = [c.model_copy(update={"interests": []}) for c in cards()]
    out = hl.highlights(conv("c10"), *dull)
    assert [h.text for h in out] == [h.text for h in hl.FIXED] and not hl.is_fun(out)
