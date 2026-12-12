"""Part 4. Feature flag for the other parts: apply_mocks, MOCK_PARTS / MOCK_LLM, /health, the fake judge
through the real API, the card visibility rules (edit token), intro guards, upload validation and the sync routes.
Tests never call Claude or Nova (conftest sets MOCK_PARTS=all). Every test ends with apply_mocks("all") so the
global state is the one conftest left."""
import inspect
import json

import pytest
from fastapi.testclient import TestClient

from app import agents, matching, people
from app import main as app_main
from app.main import app
from app.platform import fakes, parts, settings

client = TestClient(app)

PUBLIC_CARD_KEYS = {"person_id", "summary", "wants", "offers", "style"}
PRIVATE_CARD_KEYS = {"private_goal", "dealbreakers"}


@pytest.fixture(autouse=True)
def restore_all_mocks():
    yield
    parts.apply_mocks("all")


def parse_sse(text):
    """Returns [(event, data)] from a text/event-stream body. Ping comments are skipped."""
    events = []
    for block in text.split("\n\n"):
        name, data = None, None
        for line in block.splitlines():
            if line.startswith("event: "):
                name = line[len("event: "):]
            elif line.startswith("data: "):
                data = json.loads(line[len("data: "):])
        if name:
            events.append((name, data))
    return events


def create_profile(name="Test Person", interests="Find a cofounder", offers="Mentoring in product"):
    """Returns (profile_id, edit_token). The token is None until POST /profiles hands one out."""
    r = client.post("/profiles", data={"consent": True, "name": name, "interests": interests, "offers": offers})
    assert r.status_code == 200, r.text
    body = r.json()
    return body["profile_id"], body.get("edit_token")


def token_header(token):
    return {"X-Edit-Token": token} if token else {}


def post_intro(pid, token=None):
    return client.post(f"/profiles/{pid}/intro", files={"media": ("intro.webm", b"fake-audio", "audio/webm")},
                       headers=token_header(token))


# --- apply_mocks ------------------------------------------------------------------------------

def test_real_build_card_is_never_called_when_all_mocked(monkeypatch):
    calls = []

    def boom(person):
        calls.append(person.id)
        raise AssertionError("real agents.build_card must not run with MOCK_PARTS=all")

    # The real function is what parts remembers; swap that record for a raiser, then mock again.
    monkeypatch.setitem(parts._real, ("cards", "build_card"), boom)
    parts.apply_mocks("all")
    assert agents.build_card is fakes.build_card

    r = client.post("/profiles", data={"consent": True, "name": "Ada", "interests": "Join an early startup", "offers": "Design"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["profile_id"].startswith("L")
    assert body["card"]["person_id"] == body["profile_id"]
    assert calls == []


def test_apply_mocks_empty_restores_every_real_function():
    parts.apply_mocks("all")
    applied = parts.apply_mocks("")
    assert applied == set()
    for group, (module, names) in parts.GROUPS.items():
        for name in names:
            real = parts._real[(group, name)]
            current = getattr(module, name)
            assert current is real, f"{group}.{name} was not restored"
            assert current is not getattr(fakes, name), f"{group}.{name} still points to the fake"


def test_apply_mocks_judge_and_converse_only_swaps_those_two():
    applied = parts.apply_mocks("judge,converse")
    assert applied == {"judge", "converse"}
    assert matching.judge is fakes.judge
    assert agents.converse is fakes.converse
    for group, (module, names) in parts.GROUPS.items():
        if group in ("judge", "converse"):
            continue
        for name in names:
            assert getattr(module, name) is parts._real[(group, name)], f"{group}.{name} should be real"


def test_real_parts_fixture_restores_the_real_function(real_parts):
    """real_parts (conftest) gives back the real functions while the test runs."""
    assert parts.real("cards", "build_card") is parts._real[("cards", "build_card")]
    assert agents.build_card is parts._real[("cards", "build_card")]
    assert agents.build_card is not fakes.build_card


def test_mock_llm_1_is_the_same_as_all(monkeypatch):
    monkeypatch.delenv("MOCK_PARTS", raising=False)
    monkeypatch.setenv("MOCK_LLM", "1")
    assert settings.mock_parts() == set(settings.PART_GROUPS)
    assert parts.apply_mocks() == set(parts.GROUPS)
    assert agents.build_card is fakes.build_card
    assert matching.judge is fakes.judge
    assert people.search_nova is fakes.search_nova


def test_mock_llm_1_wins_over_a_partial_mock_parts(monkeypatch):
    monkeypatch.setenv("MOCK_PARTS", "judge")
    monkeypatch.setenv("MOCK_LLM", "1")
    assert settings.mock_parts() == set(settings.PART_GROUPS)


def test_odd_mock_parts_values_do_not_break(monkeypatch):
    monkeypatch.delenv("MOCK_LLM", raising=False)
    monkeypatch.setenv("MOCK_PARTS", "nope,,  judge ,ALL")
    assert settings.mock_parts() == {"judge"}
    assert parts.apply_mocks() == {"judge"}
    assert matching.judge is fakes.judge
    assert agents.build_card is parts._real[("cards", "build_card")]

    monkeypatch.setenv("MOCK_PARTS", " all ")
    assert settings.mock_parts() == set(settings.PART_GROUPS)

    monkeypatch.setenv("MOCK_PARTS", "does-not-exist")
    assert parts.apply_mocks() == set()
    assert agents.build_card is parts._real[("cards", "build_card")]


def test_unknown_group_name_passed_directly_is_ignored():
    assert parts.apply_mocks("nope") == set()
    assert parts.apply_mocks("nope,judge") == {"judge"}


# --- /health ----------------------------------------------------------------------------------

def test_health_lists_mock_parts(monkeypatch):
    monkeypatch.delenv("MOCK_LLM", raising=False)
    monkeypatch.setenv("MOCK_PARTS", "all")
    parts.apply_mocks()
    body = client.get("/health").json()
    assert body["ok"] is True
    assert body["mock_parts"] == sorted(settings.PART_GROUPS)

    monkeypatch.setenv("MOCK_PARTS", "judge,nope")
    parts.apply_mocks()
    assert client.get("/health").json()["mock_parts"] == ["judge"]
    assert parts.active() == ["judge"]


# --- fake judge through the real API ------------------------------------------------------------

def test_run_with_fake_judge_yields_a_match_and_done_counts_it():
    pid, _ = create_profile()
    r = client.get(f"/profiles/{pid}/run")
    assert r.status_code == 200
    events = parse_sse(r.text)
    names = [n for n, _ in events]
    assert "shortlist" in names
    results = [d for n, d in events if n == "result"]
    assert results, "expected at least one result event"
    assert any(d["is_match"] is True for d in results)
    done = [d for n, d in events if n == "done"]
    assert len(done) == 1
    assert done[0]["matches"] >= 1
    assert done[0]["errors"] == 0


def test_double_yes_through_the_api_ends_accepted():
    pid, tok = create_profile(name="Double Yes")
    events = parse_sse(client.get(f"/profiles/{pid}/run").text)
    from app.platform import auth
    # The shared test store also holds live profiles made by other tests; only a seeded one answers by itself.
    matches = [d for n, d in events if n == "result" and d["is_match"] and not auth.has_owner(d["b_id"])]
    assert matches, "the fake judge should produce a match with a seeded attendee"
    m = matches[0]
    assert m["b_id"] != pid
    assert m["a_id"] == pid
    mid = m["conversation_id"]

    asked = client.post(f"/matches/{mid}/request", json={"by": pid}, headers=token_header(tok))
    assert asked.status_code == 200, asked.text
    intro = asked.json()
    assert intro["direction"] == "sent"
    assert intro["status"] == "accepted"            # a seeded attendee: their agent answers at once
    assert intro["match_id"] == mid


# --- card visibility ----------------------------------------------------------------------------

def test_seed_card_has_only_public_fields():
    r = client.get("/profiles/R001/card")
    assert r.status_code == 200, r.text
    assert set(r.json()) == PUBLIC_CARD_KEYS


def test_live_card_without_token_has_only_public_fields():
    pid, _ = create_profile(name="No Token")
    r = client.get(f"/profiles/{pid}/card")
    assert r.status_code == 200, r.text
    assert set(r.json()) == PUBLIC_CARD_KEYS


def test_live_card_with_wrong_token_has_only_public_fields():
    pid, _ = create_profile(name="Wrong Token")
    r = client.get(f"/profiles/{pid}/card", headers={"X-Edit-Token": "not-the-token"})
    assert r.status_code == 200, r.text
    assert set(r.json()) == PUBLIC_CARD_KEYS


def test_live_card_with_token_has_private_fields():
    pid, token = create_profile(name="Owner")
    assert token, "POST /profiles should return edit_token"
    r = client.get(f"/profiles/{pid}/card", headers={"X-Edit-Token": token})
    assert r.status_code == 200, r.text
    assert PRIVATE_CARD_KEYS <= set(r.json())


def test_live_profile_card_has_private_fields():
    """Full card (private fields) only with the edit token; without it, public fields even for a live profile."""
    pid, token = create_profile(name="Owner Card")
    assert token, "POST /profiles should return edit_token"
    assert PRIVATE_CARD_KEYS <= set(client.get(f"/profiles/{pid}/card", headers={"X-Edit-Token": token}).json())
    assert set(client.get(f"/profiles/{pid}/card").json()) == PUBLIC_CARD_KEYS


# --- intro guards ---------------------------------------------------------------------------------

def test_intro_on_seed_profile_is_403_like_any_other_non_owner():
    assert post_intro("R001").status_code == post_intro("nobody").status_code == 403


def test_intro_without_token_is_403():
    pid, token = create_profile(name="Intro No Token")
    assert token, "POST /profiles should return edit_token"
    r = post_intro(pid)
    assert r.status_code == 403


def test_intro_with_someone_elses_token_is_403():
    pid, _ = create_profile(name="Owner A")
    _, other_token = create_profile(name="Owner B")
    assert other_token, "POST /profiles should return edit_token"
    r = post_intro(pid, other_token)
    assert r.status_code == 403


def test_intro_with_token_is_200():
    pid, token = create_profile(name="Intro With Token")
    assert token, "POST /profiles should return edit_token"
    r = post_intro(pid, token)
    assert r.status_code == 200, r.text
    assert "card" in r.json()


# --- upload validation -----------------------------------------------------------------------------

def test_empty_name_is_422():
    r = client.post("/profiles", data={"consent": True, "name": "", "interests": "x", "offers": "y"})
    assert r.status_code == 422


def test_name_of_101_characters_is_422():
    r = client.post("/profiles", data={"consent": True, "name": "a" * 101})
    assert r.status_code == 422


def test_name_of_100_characters_is_accepted():
    r = client.post("/profiles", data={"consent": True, "name": "a" * 100})
    assert r.status_code == 200, r.text


def test_parse_cv_that_raises_is_422(monkeypatch):
    def boom(data):
        raise ValueError("broken pdf")

    monkeypatch.setattr(people, "parse_cv", boom)
    r = client.post("/profiles", data={"consent": True, "name": "Parse Fail"}, files={"cv": ("cv.pdf", b"%PDF-1.4", "application/pdf")})
    assert r.status_code == 422


def test_build_card_that_raises_is_502_and_stores_nobody(monkeypatch):
    before = set(app_main.store.people)

    def boom(person):
        raise RuntimeError("card failed")

    monkeypatch.setattr(agents, "build_card", boom)
    r = client.post("/profiles", data={"consent": True, "name": "Card Fail", "interests": "x", "offers": "y"})
    assert r.status_code == 502
    assert set(app_main.store.people) == before


def test_cv_over_10_mb_is_413():
    big = b"%PDF-" + b"0" * (10 * 1024 * 1024 + 1)
    r = client.post("/profiles", data={"consent": True, "name": "Big CV"}, files={"cv": ("cv.pdf", big, "application/pdf")})
    assert r.status_code == 413


def test_unreadable_cv_is_422():
    r = client.post("/profiles", data={"consent": True, "name": "Bad CV"}, files={"cv": ("cv.pdf", b"not a pdf", "application/pdf")})
    assert r.status_code == 422


# --- sync routes ------------------------------------------------------------------------------

def test_create_profile_and_add_intro_are_plain_def():
    assert not inspect.iscoroutinefunction(app_main.create_profile)
    assert not inspect.iscoroutinefunction(app_main.add_intro)


# --- FAKE_TURN_DELAY_MS -----------------------------------------------------------------------

@pytest.mark.parametrize("raw", ["abc", "-5", "nan", "inf", "1e9", ""])
def test_bad_fake_turn_delay_is_zero(monkeypatch, raw):
    monkeypatch.setenv("FAKE_TURN_DELAY_MS", raw)
    assert settings.fake_turn_delay_s() == 0.0


def test_bad_fake_turn_delay_does_not_sleep_in_converse(monkeypatch):
    monkeypatch.setenv("FAKE_TURN_DELAY_MS", "abc")
    slept = []
    monkeypatch.setattr(fakes.time, "sleep", lambda s: slept.append(s))
    a = agents.build_card(people.person_from_upload("X1", "Xavi", "", ["Hire"], ["Ops"]))
    b = agents.build_card(people.person_from_upload("X2", "Xenia", "", ["Learn"], ["Data"]))
    conv = fakes.converse(a, b)
    assert len(conv.turns) == 4
    assert slept == []
