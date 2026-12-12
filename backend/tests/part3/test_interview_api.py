import logging

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.contracts import Person
from app.interview.card import CardItem, Evidence, InterviewCard
from app.interview import routes as router_mod
from app.matching import vault
from app.matching.leak import find_leaks
from app.matching.claude_client import LLMError
from app.platform.auth import token_hash
from app.platform.store import store

OWNER = {"X-Edit-Token": "tok"}


@pytest.fixture
def client(monkeypatch):
    store.people["P1"] = Person(id="P1", source="live", display_name="Ana")
    store.edit_tokens["P1"] = token_hash("tok")
    app = FastAPI()
    app.include_router(router_mod.router)
    yield TestClient(app)
    store.people.pop("P1", None)
    store.edit_tokens.pop("P1", None)
    store.people.pop("S1", None)
    store.edit_tokens.pop("S1", None)


calls: list = []  # (schema, timeout) of every fake ask


def fake_ask(monkeypatch, card_items=None, fail=False):
    calls.clear()
    def _ask(model, system, user, schema, max_tokens=8000, timeout=None):
        calls.append((schema, timeout))
        if fail:
            raise LLMError("x")
        if schema is InterviewCard:
            return InterviewCard(person_id="P1", language="en", headline="Ana, designer", items=card_items or [])
        return schema(question="Thanks, noted.")

    monkeypatch.setattr(router_mod, "ask", _ask)
    from app.interview import writer
    monkeypatch.setattr(writer, "ask", _ask)


def item(id, tier, cat, text, quote, markers=()):
    return CardItem(id=id, tier=tier, category=cat, text=text, markers=list(markers), evidence=[Evidence(quote=quote)])


def start(client):
    r = client.post("/interviews", json={"person_id": "P1", "language": "en"}, headers=OWNER)
    assert r.status_code == 200, r.text
    return r.json()["interview_id"], r.json()["question"]


def test_full_text_interview_flow(client, monkeypatch):
    items = [item("a", "public", "goal", "Wants to meet sales leaders", "meet sales leaders")]
    fake_ask(monkeypatch, items)
    iid, q = start(client)
    assert "before anything is saved" in q.lower() or "review" in q.lower()
    r = client.post(f"/interviews/{iid}/turns", json={"text": "I want to meet sales leaders"}, headers=OWNER)
    assert r.status_code == 200 and r.json()["question"] == f"Thanks, noted. {router_mod.script.TOPICS[1].question['en']}"
    assert r.json()["can_end"] is False and r.json()["ended"] is False
    r = client.post(f"/interviews/{iid}/finish", headers=OWNER)
    assert r.status_code == 200
    card = r.json()
    assert card["items"][0]["evidence"][0]["quote"] == "meet sales leaders"


def test_turns_fall_back_to_script_on_llm_error(client, monkeypatch):
    fake_ask(monkeypatch, fail=True)
    iid, _ = start(client)
    r = client.post(f"/interviews/{iid}/turns", json={"text": "hi"}, headers=OWNER)
    assert r.json()["question"] == router_mod.script.TOPICS[1].question["en"]
    for _ in range(10):
        r = client.post(f"/interviews/{iid}/turns", json={"text": "ok"}, headers=OWNER)
    assert r.json()["question"] == router_mod.script.CLOSING["en"]
    assert r.json()["can_end"] is True


def test_confirm_stores_secrets_and_returns_none(client, monkeypatch):
    fake_ask(monkeypatch)
    iid, _ = start(client)
    client.post(f"/interviews/{iid}/turns", json={"text": "I am looking for a new job at Acme, tell nobody"}, headers=OWNER)
    card = InterviewCard(person_id="P1", language="en", headline="Ana", items=[
        item("s", "secret", "goal", "Looks for a new job", "looking for a new job", ["acme"]),
        item("p", "public", "goal", "Meet people", "tell nobody"),
        item("k", "ask", "offer", "Offers help", "I am looking"),
    ])
    r = client.post(f"/interviews/{iid}/confirm", json=card.model_dump(), headers=OWNER)
    assert r.status_code == 200
    body = r.json()
    assert [i["id"] for i in body["public"]] == ["p"]
    assert [i["id"] for i in body["ask"]] == ["k"]
    assert [i.id for i in vault.get("P1").secrets] == ["s"]


def test_confirm_revalidates_tiers(client, monkeypatch):
    fake_ask(monkeypatch)
    iid, _ = start(client)
    client.post(f"/interviews/{iid}/turns", json={"text": "I want to change jobs: new job please"}, headers=OWNER)
    card = InterviewCard(person_id="P1", items=[item("s", "public", "goal", "Wants a new job", "new job please")])
    r = client.post(f"/interviews/{iid}/confirm", json=card.model_dump(), headers=OWNER)
    assert r.json() == {"public": [], "ask": []}
    assert [i.id for i in vault.get("P1").secrets] == ["s"]


def test_confirm_rejects_other_person_card(client, monkeypatch):
    fake_ask(monkeypatch)
    iid, _ = start(client)
    r = client.post(f"/interviews/{iid}/confirm", json=InterviewCard(person_id="X").model_dump(), headers=OWNER)
    assert r.status_code == 422


def test_finish_with_no_answers(client, monkeypatch):
    fake_ask(monkeypatch, [item("a", "public", "goal", "x", "never said")])
    iid, _ = start(client)
    r = client.post(f"/interviews/{iid}/finish", headers=OWNER)
    assert r.status_code == 200 and r.json()["items"] == []


def test_finish_on_llm_error_is_503(client, monkeypatch):
    fake_ask(monkeypatch, fail=True)
    iid, _ = start(client)
    client.post(f"/interviews/{iid}/turns", json={"text": "hello"}, headers=OWNER)
    assert client.post(f"/interviews/{iid}/finish", headers=OWNER).status_code == 503


def test_transcript_requires_worker_token(client, monkeypatch):
    fake_ask(monkeypatch)
    iid, _ = start(client)
    url = f"/interviews/{iid}/transcript"
    body = {"role": "user", "text": "hi"}
    monkeypatch.delenv("WORKER_TOKEN", raising=False)
    assert client.post(url, json=body).status_code == 401
    assert client.post(url, json=body, headers={"X-Worker-Token": "w"}).status_code == 401  # unset env
    monkeypatch.setenv("WORKER_TOKEN", "w")
    assert client.post(url, json=body).status_code == 401
    assert client.post(url, json=body, headers={"X-Worker-Token": "bad"}).status_code == 401
    assert client.post(url, json=body, headers={"X-Worker-Token": "w"}).status_code == 204
    assert router_mod._interviews[iid].turns[-1] == ("user", "hi")


def test_interview_requires_owner_token(client, monkeypatch):
    fake_ask(monkeypatch)
    assert client.post("/interviews", json={"person_id": "P1", "language": "es"}).status_code == 403
    assert client.post("/interviews", json={"person_id": "P1", "language": "es"}, headers={"X-Edit-Token": "no"}).status_code == 403
    iid, _ = start(client)
    for path, body in (("turns", {"text": "x"}), ("finish", None), ("confirm", InterviewCard(person_id="P1").model_dump())):
        assert client.post(f"/interviews/{iid}/{path}", json=body).status_code == 403
        assert client.post(f"/interviews/{iid}/{path}", json=body, headers={"X-Edit-Token": "no"}).status_code == 403


def test_refuses_simulated_and_nova(client):
    for src in ("nova", "simulated"):
        store.people["S1"] = Person.model_construct(id="S1", source=src, display_name="S")
        store.edit_tokens["S1"] = token_hash("tok")
        r = client.post("/interviews", json={"person_id": "S1", "language": "es"}, headers=OWNER)
        assert r.status_code == 422


def test_unknown_interview_is_404(client):
    assert client.post("/interviews/nope/finish", headers=OWNER).status_code == 404


def test_text_too_long_is_422(client, monkeypatch):
    fake_ask(monkeypatch)
    iid, _ = start(client)
    r = client.post(f"/interviews/{iid}/turns", json={"text": "x" * 4001}, headers=OWNER)
    assert r.status_code == 422


def test_interviews_survive_restart(client, monkeypatch, tmp_path):
    monkeypatch.setenv("PART3_STATE", str(tmp_path / "s.json"))
    fake_ask(monkeypatch)
    iid, _ = start(client)
    client.post(f"/interviews/{iid}/turns", json={"text": "hello"}, headers=OWNER)
    router_mod._reset()
    r = client.post(f"/interviews/{iid}/finish", headers=OWNER)
    assert r.status_code == 200
    assert len(router_mod._interviews[iid].turns) == 3


def test_failed_snapshot_write_does_not_fail_request(client, monkeypatch, caplog):
    fake_ask(monkeypatch)

    def boom(name, data):
        raise OSError("/secret/path/disk full")

    monkeypatch.setattr(router_mod.vault, "save_section", boom)
    with caplog.at_level(logging.WARNING):
        iid, _ = start(client)
        r = client.post(f"/interviews/{iid}/turns", json={"text": "hello"}, headers=OWNER)
    assert r.status_code == 200
    assert "OSError" in caplog.text and "/secret/path" not in caplog.text


def secret_card(headline="Ana", marker="acme"):
    return InterviewCard(person_id="P1", language="en", headline=headline, items=[
        item("s", "secret", "goal", "Looks for a new job", "looking for a new job", [marker]),
        item("p", "public", "goal", "Meet people", "tell nobody"),
    ])


def talk(client, iid):
    client.post(f"/interviews/{iid}/turns", json={"text": "I am looking for a new job at Acme, tell nobody"}, headers=OWNER)


def test_headline_never_becomes_public_text(client, monkeypatch):
    fake_ask(monkeypatch)
    iid, _ = start(client)
    talk(client, iid)
    r = client.post(f"/interviews/{iid}/confirm", json=secret_card("Works at Acme").model_dump(), headers=OWNER)
    assert r.status_code == 200
    entry = vault.get("P1")
    assert "acme" not in entry.public_text.lower()
    assert find_leaks("She works at Acme", [entry]) == ["P1:s"]


def test_markers_survive_confirm(client, monkeypatch):
    fake_ask(monkeypatch)
    iid, _ = start(client)
    talk(client, iid)
    client.post(f"/interviews/{iid}/confirm", json=secret_card().model_dump(), headers=OWNER)
    assert "acme" in vault.get("P1").secrets[0].markers  # forced secrets may also carry the matched sensitive pattern


def test_confirm_returns_only_brief_items(client, monkeypatch):
    fake_ask(monkeypatch)
    iid, _ = start(client)
    talk(client, iid)
    body = client.post(f"/interviews/{iid}/confirm", json=secret_card().model_dump(), headers=OWNER).json()
    assert set(body["public"][0]) == {"id", "category", "text"}


def test_empty_card_keeps_existing_vault_entry(client, monkeypatch):
    fake_ask(monkeypatch)
    store.people["R153"] = Person(id="R153", source="dataset", display_name="R")
    store.edit_tokens["R153"] = token_hash("tok")
    try:
        before = vault.get("R153")
        assert before is not None and before.secrets
        r = client.post("/interviews", json={"person_id": "R153", "language": "es"}, headers=OWNER)
        iid = r.json()["interview_id"]
        r = client.post(f"/interviews/{iid}/confirm", json=InterviewCard(person_id="R153").model_dump(), headers=OWNER)
        assert r.status_code == 200 and r.json() == {"public": [], "ask": []}
        assert vault.get("R153") == before
    finally:
        store.people.pop("R153", None)
        store.edit_tokens.pop("R153", None)


def test_confirm_purges_interview(client, monkeypatch):
    fake_ask(monkeypatch)
    iid, _ = start(client)
    talk(client, iid)
    client.post(f"/interviews/{iid}/confirm", json=secret_card().model_dump(), headers=OWNER)
    assert iid not in router_mod._interviews
    assert client.post(f"/interviews/{iid}/finish", headers=OWNER).status_code == 404


def test_turn_cap_closes_without_calling_model(client, monkeypatch):
    fake_ask(monkeypatch)
    iid, _ = start(client)
    for _ in range(router_mod.MAX_USER_TURNS):
        client.post(f"/interviews/{iid}/turns", json={"text": "ok"}, headers=OWNER)

    def boom(*a, **k):
        raise AssertionError("model called past the cap")

    monkeypatch.setattr(router_mod, "ask", boom)
    r = client.post(f"/interviews/{iid}/turns", json={"text": "more"}, headers=OWNER)
    assert r.status_code == 200
    assert r.json() == {"question": router_mod.script.CLOSING["en"], "can_end": True, "ended": True}


def test_turn_after_closing_does_not_repeat_it(client, monkeypatch):
    """#321: once the closing line is sent the interview is over for turns; another answer stores nothing, calls no
    model and does not append the closing line again."""
    fake_ask(monkeypatch)
    iid, _ = start(client)
    for _ in router_mod.script.REQUIRED:
        r = client.post(f"/interviews/{iid}/turns", json={"text": "ok"}, headers=OWNER)
    closing = router_mod.script.CLOSING["en"]
    assert r.json() == {"question": closing, "can_end": True, "ended": True}
    before = list(router_mod._interviews[iid].turns)

    def boom(*a, **k):
        raise AssertionError("model called after the closing line")

    monkeypatch.setattr(router_mod, "ask", boom)
    for _ in range(2):
        r = client.post(f"/interviews/{iid}/turns", json={"text": "one more thing"}, headers=OWNER)
        assert r.status_code == 200 and r.json() == {"question": closing, "can_end": True, "ended": True}
    after = router_mod._interviews[iid].turns
    assert after == before
    assert sum(1 for role, text in after if role == "agent" and text == closing) == 1


def test_new_interview_replaces_old_one(client, monkeypatch):
    fake_ask(monkeypatch)
    first, _ = start(client)
    second, _ = start(client)
    assert first not in router_mod._interviews and second in router_mod._interviews


def test_confirm_body_bounds(client, monkeypatch):
    fake_ask(monkeypatch)
    iid, _ = start(client)
    talk(client, iid)
    many = InterviewCard(person_id="P1", items=[item(f"i{n}", "public", "goal", "x", "tell nobody") for n in range(41)])
    long_text = InterviewCard(person_id="P1", items=[item("a", "public", "goal", "x" * 501, "tell nobody")])
    many_markers = InterviewCard(person_id="P1", items=[item("a", "secret", "goal", "x", "tell nobody", ["m"] * 11)])
    long_marker = InterviewCard(person_id="P1", items=[item("a", "secret", "goal", "x", "tell nobody", ["m" * 81])])
    for c in (many, long_text, many_markers, long_marker):
        assert client.post(f"/interviews/{iid}/confirm", json=c.model_dump(), headers=OWNER).status_code == 422


def test_transcript_unknown_interview_404(client, monkeypatch):
    monkeypatch.setenv("WORKER_TOKEN", "w")
    r = client.post("/interviews/nope/transcript", json={"role": "user", "text": "x"}, headers={"X-Worker-Token": "w"})
    assert r.status_code == 404


def test_oversized_transcript_422(client, monkeypatch):
    fake_ask(monkeypatch)
    iid, _ = start(client)
    monkeypatch.setenv("WORKER_TOKEN", "w")
    r = client.post(f"/interviews/{iid}/transcript", json={"role": "user", "text": "x" * 4001}, headers={"X-Worker-Token": "w"})
    assert r.status_code == 422


def test_blank_turn_is_422_and_changes_nothing(client, monkeypatch):
    fake_ask(monkeypatch)
    iid, _ = start(client)
    for text in ("", "   ", "\n\t "):
        r = client.post(f"/interviews/{iid}/turns", json={"text": text}, headers=OWNER)
        assert r.status_code == 422
    assert calls == []  # the model was never called
    iv = router_mod._interviews[iid]
    assert [role for role, _ in iv.turns] == ["agent"]  # nothing appended


def test_finish_passes_the_writer_timeout(client, monkeypatch):
    fake_ask(monkeypatch)
    iid, _ = start(client)
    assert client.post(f"/interviews/{iid}/finish", headers=OWNER).status_code == 200
    from app.interview import writer
    assert (InterviewCard, writer.WRITER_TIMEOUT) in calls and writer.WRITER_TIMEOUT == 60


def test_replaced_interview_is_gone_everywhere(client, monkeypatch):
    fake_ask(monkeypatch)
    monkeypatch.setenv("WORKER_TOKEN", "w")
    old, _ = start(client)
    router_mod._voice_started.add(old)
    new, _ = start(client)
    assert new != old and old not in router_mod._voice_started
    r = client.post(f"/interviews/{old}/turns", json={"text": "hi"}, headers=OWNER)
    assert r.status_code == 404
    r = client.post(f"/interviews/{old}/transcript", json={"role": "user", "text": "hi"}, headers={"X-Worker-Token": "w"})
    assert r.status_code == 404
    assert client.post(f"/interviews/{old}/voice", headers=OWNER).status_code == 404


def test_importing_card_does_not_load_the_router():
    import subprocess
    import sys
    code = "import sys, app.interview.card; sys.exit(1 if 'app.interview.routes' in sys.modules else 0)"
    from pathlib import Path
    backend = Path(__file__).resolve().parents[2]
    assert subprocess.run([sys.executable, "-c", code], cwd=backend).returncode == 0


def test_real_edit_token_from_post_profiles(monkeypatch):
    """End to end with Part 4's real token: POST /profiles hands out the token and stores only its sha256."""
    from app.main import app as main_app

    created = TestClient(main_app).post("/profiles", data={"consent": True, "name": "Eva", "cv_text": "designer"})
    assert created.status_code == 200, created.text
    pid, token = created.json()["profile_id"], created.json()["edit_token"]
    assert store.edit_tokens[pid] != token  # stored hashed

    def _ask(model, system, user, schema, max_tokens=8000, timeout=None):
        if schema is InterviewCard:
            return InterviewCard(person_id=pid, language="en", headline="Eva", items=[
                item("p", "public", "goal", "Meet product people", "meet product people")])
        return schema(question="And what else?")

    monkeypatch.setattr(router_mod, "ask", _ask)
    from app.interview import writer
    monkeypatch.setattr(writer, "ask", _ask)
    app = FastAPI()
    app.include_router(router_mod.router)
    c = TestClient(app)
    good, wrong = {"X-Edit-Token": token}, {"X-Edit-Token": "not-the-token"}
    try:
        for headers in ({}, wrong):
            assert c.post("/interviews", json={"person_id": pid, "language": "en"}, headers=headers).status_code == 403
        r = c.post("/interviews", json={"person_id": pid, "language": "en"}, headers=good)
        assert r.status_code == 200, r.text
        iid = r.json()["interview_id"]
        assert c.post(f"/interviews/{iid}/turns", json={"text": "I want to meet product people"}, headers=good).status_code == 200
        for headers in ({}, wrong):
            assert c.post(f"/interviews/{iid}/finish", headers=headers).status_code == 403
        card = c.post(f"/interviews/{iid}/finish", headers=good)
        assert card.status_code == 200, card.text
        for headers in ({}, wrong):
            assert c.post(f"/interviews/{iid}/confirm", json=card.json(), headers=headers).status_code == 403
        assert c.post(f"/interviews/{iid}/confirm", json=card.json(), headers=good).status_code == 200
    finally:
        store.people.pop(pid, None)
        store.cards.pop(pid, None)
        store.edit_tokens.pop(pid, None)
        vault.delete(pid)


def test_forget_drops_interviews_from_memory_and_snapshot(client, monkeypatch, tmp_path):
    monkeypatch.setenv("PART3_STATE", str(tmp_path / "s.json"))
    monkeypatch.setenv("WORKER_TOKEN", "w")
    fake_ask(monkeypatch)
    iid, _ = start(client)
    client.post(f"/interviews/{iid}/turns", json={"text": "I am privately looking for a job"}, headers=OWNER)
    router_mod._voice_started.add(iid)
    store.people["S1"] = Person(id="S1", source="live", display_name="Sam")  # another person's interview stays
    store.edit_tokens["S1"] = token_hash("tok")
    other = client.post("/interviews", json={"person_id": "S1", "language": "en"}, headers=OWNER).json()["interview_id"]

    router_mod.forget("P1")

    assert iid not in router_mod._interviews and iid not in router_mod._voice_started
    assert iid not in vault.load_section("interviews") and other in vault.load_section("interviews")
    router_mod._reset()  # a restart reloads the snapshot: the deleted interview must not come back
    assert client.post(f"/interviews/{iid}/finish", headers=OWNER).status_code == 404
    r = client.post(f"/interviews/{iid}/transcript", json={"role": "user", "text": "still talking"},
                    headers={"X-Worker-Token": "w"})
    assert r.status_code == 404  # the worker treats 404 as fatal and leaves the room
    assert other in router_mod._interviews


def test_forget_before_first_load_still_clears_snapshot(client, monkeypatch, tmp_path):
    monkeypatch.setenv("PART3_STATE", str(tmp_path / "s.json"))
    fake_ask(monkeypatch)
    iid, _ = start(client)
    router_mod._reset()  # fresh process: nothing loaded yet
    router_mod.forget("P1")
    router_mod._reset()
    assert client.post(f"/interviews/{iid}/finish", headers=OWNER).status_code == 404


def test_forget_unknown_person_is_a_no_op(client):
    router_mod.forget("nobody")
