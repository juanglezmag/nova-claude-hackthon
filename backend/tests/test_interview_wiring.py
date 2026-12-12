"""Ask #102: the interview router is mounted, and confirming the card writes public items into the Person, ask items
into extra["ask"], rebuilds the agent card and never stores secrets or the transcript in the Person."""
import threading

import pytest
from fastapi.testclient import TestClient

from app import agents
from app.interview import routes as router_mod
from app.interview.card import CardItem, Evidence, InterviewCard
from app.main import app
from app.matching import vault
from app.platform.store import store

client = TestClient(app)
SECRET = "Looks for a new job at Acme"


def item(id, tier, cat, text, quote, markers=()):
    return CardItem(id=id, tier=tier, category=cat, text=text, markers=list(markers), evidence=[Evidence(quote=quote)])


@pytest.fixture
def owner(monkeypatch):
    def _ask(model, system, user, schema, max_tokens=8000):
        return schema(question="And what else?")
    monkeypatch.setattr(router_mod, "ask", _ask)
    r = client.post("/profiles", data={"consent": True, "name": "Ana", "interests": "design", "offers": "figma", "cv_text": "Designer"})
    pid, token = r.json()["profile_id"], r.json()["edit_token"]
    yield pid, {"X-Edit-Token": token}
    vault._reset()
    router_mod._reset()


def _interview(pid, h, text):
    iid = client.post("/interviews", json={"person_id": pid, "language": "en"}, headers=h).json()["interview_id"]
    client.post(f"/interviews/{iid}/turns", json={"text": text}, headers=h)
    return iid


def test_router_is_mounted_and_owner_only(owner):
    pid, h = owner
    assert client.post("/interviews", json={"person_id": pid, "language": "en"}).status_code == 403
    assert client.post("/interviews", json={"person_id": pid, "language": "en"}, headers=h).status_code == 200


def test_confirm_writes_public_and_ask_and_rebuilds_the_card(owner, monkeypatch):
    pid, h = owner
    built = []
    real = agents.build_card
    monkeypatch.setattr(agents, "build_card", lambda p: built.append(p) or real(p))
    iid = _interview(pid, h, "I am looking for a new job at Acme, tell nobody. I mentor designers and want to meet founders")
    card = InterviewCard(person_id=pid, language="en", headline="Ana", items=[
        item("s", "secret", "goal", SECRET, "looking for a new job", ["acme"]),
        item("g", "public", "goal", "Meet founders", "want to meet founders"),
        item("o", "public", "offer", "Mentoring designers", "I mentor designers"),
        item("k", "ask", "offer", "Intro to a hiring founder", "want to meet founders"),
    ])
    r = client.post(f"/interviews/{iid}/confirm", json=card.model_dump(), headers=h)
    assert r.status_code == 200, r.text
    p = store.people[pid]
    assert p.interests == ["Meet founders"] and p.offers == ["Mentoring designers"]
    assert "Designer" not in p.cv_text and "design" not in p.interests and "figma" not in p.offers
    assert p.extra["ask"] == ["Intro to a hiring founder"]
    assert SECRET not in p.model_dump_json() and "tell nobody" not in p.model_dump_json()
    assert not getattr(p, "intro_transcript", "")
    assert built and built[-1].extra["ask"] == ["Intro to a hiring founder"]
    assert store.cards[pid] is not None
    assert [i.id for i in vault.get(pid).secrets] == ["s"]


def test_confirm_needs_the_owner(owner):
    pid, h = owner
    iid = _interview(pid, h, "hello")
    card = InterviewCard(person_id=pid, items=[])
    assert client.post(f"/interviews/{iid}/confirm", json=card.model_dump()).status_code == 403
    assert client.post(f"/interviews/{iid}/confirm", json=card.model_dump(), headers={"X-Edit-Token": "nope"}).status_code == 403


@pytest.mark.parametrize("tier,keep", [("ask", True), ("secret", True), ("removed", False), ("public", True)])
def test_review_controls_whether_the_previous_cv_can_supply_public_facts(owner, tier, keep):
    pid, h = owner
    date = "I can start in February 2027"
    store.people[pid] = store.people[pid].model_copy(update={
        "headline": date, "cv_text": date, "interests": [date], "offers": [date], "intro_transcript": date,
    })
    iid = _interview(pid, h, date + ". I mentor designers.")
    items = [item("o", "public", "offer", "Mentoring designers", "I mentor designers")]
    if tier != "removed":
        items.append(item("a", tier, "other", date, date))
    card = InterviewCard(person_id=pid, items=items, headline=date)
    r = client.post(f"/interviews/{iid}/confirm", params={"keep_profile": keep}, json=card.model_dump(), headers=h)
    assert r.status_code == 200, r.text
    p = store.people[pid]
    assert "Mentoring designers" in p.offers
    if tier == "public":
        assert p.cv_text == date
    else:
        assert "2027" not in p.model_dump_json(exclude={"extra"})
        assert "2027" not in client.get(f"/profiles/{pid}/card").text


def test_a_failed_card_rebuild_is_a_clean_502(owner, monkeypatch):
    pid, h = owner
    iid = _interview(pid, h, "I mentor designers")
    before = store.people[pid]

    def boom(p):
        raise RuntimeError("model down")
    monkeypatch.setattr(agents, "build_card", boom)
    card = InterviewCard(person_id=pid, items=[item("o", "public", "offer", "Mentoring designers", "I mentor designers")])
    r = client.post(f"/interviews/{iid}/confirm", json=card.model_dump(), headers=h)
    assert r.status_code == 502 and r.json()["detail"]["code"] == "card_failed"
    assert store.people[pid] == before


def test_a_failed_rebuild_keeps_the_interview_for_a_retry(owner, monkeypatch):
    pid, h = owner
    iid = _interview(pid, h, "I mentor designers")
    card = InterviewCard(person_id=pid, items=[item("o", "public", "offer", "Mentoring designers", "I mentor designers")])
    real = agents.build_card

    def boom(p):
        raise RuntimeError("model down")
    monkeypatch.setattr(agents, "build_card", boom)
    assert client.post(f"/interviews/{iid}/confirm", json=card.model_dump(), headers=h).status_code == 502
    assert vault.get(pid) is None                                  # Part 3's confirm did not run
    monkeypatch.setattr(agents, "build_card", real)
    r = client.post(f"/interviews/{iid}/confirm", json=card.model_dump(), headers=h)
    assert r.status_code == 200, r.text
    assert "Mentoring designers" in store.people[pid].offers


def test_a_malformed_card_is_422(owner):
    pid, h = owner
    iid = _interview(pid, h, "hello")
    assert client.post(f"/interviews/{iid}/confirm", json={"items": "bad"}, headers=h).status_code == 422


def test_a_delete_during_the_confirm_leaves_nothing_behind(owner, monkeypatch):
    pid, h = owner
    iid = _interview(pid, h, "I mentor designers")
    card = InterviewCard(person_id=pid, items=[item("o", "public", "offer", "Mentoring designers", "I mentor designers")])
    inside, release = threading.Event(), threading.Event()
    real = agents.build_card

    def slow(p):
        inside.set()
        assert release.wait(5)
        return real(p)
    monkeypatch.setattr(agents, "build_card", slow)
    out = {}
    t = threading.Thread(target=lambda: out.update(r=client.post(f"/interviews/{iid}/confirm", json=card.model_dump(), headers=h)))
    t.start()
    assert inside.wait(5)
    assert client.delete(f"/profiles/{pid}", headers=h).status_code == 204
    release.set()
    t.join(10)
    assert pid not in store.people and pid not in store.cards


def test_a_delete_after_the_card_is_built_is_not_undone(owner, monkeypatch):
    pid, h = owner
    iid = _interview(pid, h, "I mentor designers")
    card = InterviewCard(person_id=pid, items=[item("o", "public", "offer", "Mentoring designers", "I mentor designers")])
    inside, release = threading.Event(), threading.Event()
    real = router_mod.confirm

    def held(*a, **k):                      # Part 3's confirm done, our write not yet: the window of the race
        r = real(*a, **k)
        inside.set()
        assert release.wait(5)
        return r
    monkeypatch.setattr(router_mod, "confirm", held)
    out = {}
    t = threading.Thread(target=lambda: out.update(r=client.post(f"/interviews/{iid}/confirm", json=card.model_dump(), headers=h)))
    t.start()
    assert inside.wait(5)
    assert client.delete(f"/profiles/{pid}", headers=h).status_code == 204
    release.set()
    t.join(10)
    assert pid not in store.people and pid not in store.cards
