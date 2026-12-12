"""BEER4 (#337): seeded attendees carry public hobbies to their card, and a run's end warms the beer highlights."""
from app.contracts import AgentCard, Conversation, Person
from app.people import agent_card, highlights as hl
from app.people.hackathon import load_hackathon_synthetic
from app.people.simulate import load_simulated
from app.platform import intros
from app.platform.store import store


def test_every_seeded_attendee_has_public_hobbies(monkeypatch):
    monkeypatch.setenv("MOCK_LLM", "1")
    people = load_hackathon_synthetic() + load_simulated()
    assert len(people) == 52
    for p in people:
        hobbies = p.extra["hobbies"]
        assert len(hobbies) == 2 and all(len(h) <= 120 for h in hobbies)
        card = agent_card.build_agent_card(p)
        assert card.interests == hobbies
        assert not set(hobbies) & {card.private_goal, *card.ask, *card.dealbreakers}


def test_live_interests_are_kept(monkeypatch):
    monkeypatch.setenv("MOCK_LLM", "1")
    p = Person(id="L1", source="live", display_name="Ana", extra={"hobbies": ["Ajedrez"]})
    card = AgentCard(person_id="L1", summary="", wants=[], offers=[], interests=["Jazz"])
    assert agent_card.with_hobbies(card, p).interests == ["Jazz"]
    assert agent_card.with_hobbies(card.model_copy(update={"interests": []}), p).interests == []


def test_warm_fills_the_cache_once(monkeypatch):
    from app.platform import tombstone
    tombstone._reset()                 # an earlier test may leave "B" erased; highlights skip erased people (#343)
    monkeypatch.setenv("MOCK_LLM", "1")
    monkeypatch.setattr(store, "highlights", {})
    monkeypatch.setattr(store, "conversations", {
        "c1": Conversation(id="c1", a_id="A", b_id="B", turns=[]),
        "c2": Conversation(id="c2", a_id="A", b_id="C", turns=[])})
    monkeypatch.setattr(intros, "beer_results", lambda pid: {"c1": None, "c2": None, "gone": None})
    calls = []
    real = hl.highlights
    monkeypatch.setattr(hl, "highlights", lambda c, a, b, client=None: calls.append(c.id) or real(c, a, b))
    assert hl.warm("A") == 2
    assert set(store.highlights) == {"c1", "c2"} and sorted(calls) == ["c1", "c2"]
    assert hl.warm("A") == 0


def test_warm_never_raises(monkeypatch):
    def boom(pid):
        raise RuntimeError("x")
    monkeypatch.setattr(intros, "beer_results", boom)
    assert hl.warm("A") == 0


# --- #343 review: erase during warm-up, run wiring -------------------------------------------------------------

def test_highlights_are_not_written_when_a_person_is_erased_during_the_model_call(monkeypatch):
    from types import SimpleNamespace

    from app.contracts import AgentCard, Conversation, Turn
    from app.people import highlights as hl
    from app.platform import tombstone
    from app.platform.store import store

    monkeypatch.setattr(store, "highlights", {})
    monkeypatch.setattr(store, "conversations", {})
    conv = Conversation(id="cw", a_id="wa", b_id="wb", turns=[Turn(speaker="wa", text="hola")])
    store.conversations["cw"] = conv

    class EraseMidCall:
        def __init__(self):
            self.messages = self

        def parse(self, **kw):
            tombstone.mark("wb")                       # the erase lands while the model is answering
            store.conversations.pop("cw", None)
            draft = hl._Draft(highlights=[hl._Item(kind="funny", text="x")])
            return SimpleNamespace(parsed_output=draft, stop_reason="end_turn",
                                   usage=SimpleNamespace(input_tokens=1, output_tokens=1))

    try:
        hl.highlights(conv, AgentCard(person_id="wa", wants=[], offers=[], summary="a"), AgentCard(person_id="wb", wants=[], offers=[], summary="b"),
                      client=EraseMidCall())
        assert "cw" not in store.highlights
    finally:
        tombstone._reset()


def test_an_erased_person_never_reaches_the_model(monkeypatch):
    from app.contracts import AgentCard, Conversation, Turn
    from app.people import highlights as hl
    from app.platform import tombstone
    from app.platform.store import store

    monkeypatch.setattr(store, "highlights", {})

    class Boom:
        def __init__(self):
            self.messages = self

        def parse(self, **kw):
            raise AssertionError("the model must not be called")

    tombstone.mark("xb")
    try:
        out = hl.highlights(Conversation(id="cx", a_id="xa", b_id="xb", turns=[Turn(speaker="xa", text="hi")]),
                            AgentCard(person_id="xa", wants=[], offers=[], summary="a"), AgentCard(person_id="xb", wants=[], offers=[], summary="b"),
                            client=Boom())
        assert out and "cx" not in store.highlights
    finally:
        tombstone._reset()


def test_a_warm_up_that_cannot_start_never_marks_the_run_failed(monkeypatch):
    import threading

    from app.platform import runs

    real = threading.Thread

    class NoBeerThread(real):
        def start(self):
            if self.name.endswith("-beer"):
                raise RuntimeError("can't start new thread")
            return super().start()

    monkeypatch.setattr(runs.threading, "Thread", NoBeerThread)
    monkeypatch.setattr("app.platform.pipeline.run", lambda *a, **k: None)
    state = runs.RunState("r-beer", "p-beer")
    runs.RunManager()._work(state, k=5, with_nova=False)
    assert state.status == "done"
