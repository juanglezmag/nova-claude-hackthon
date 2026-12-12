"""Ask #88 from Part 2: card cache follows Part 1's card builder; /conversations never serves the debrief."""
from fastapi.testclient import TestClient

from app.contracts import Conversation, Person
from app.main import app
from app.platform import cache
from app.platform.store import store

client = TestClient(app)


def test_card_cache_key_follows_part1_card_builder_and_prompts(tmp_path, monkeypatch):
    (tmp_path / "agents").mkdir()
    (tmp_path / "agents" / "card.py").write_text("x")
    (tmp_path / "people" / "prompts").mkdir(parents=True)
    builder = tmp_path / "people" / "agent_card.py"
    prompt = tmp_path / "people" / "prompts" / "agent_card.md"
    builder.write_text("v1")
    prompt.write_text("p1")
    monkeypatch.setattr(cache, "APP_DIR", tmp_path)
    monkeypatch.setattr(cache, "_own_fingerprint", lambda: "own")
    p = Person(id="x", source="dataset", display_name="X")

    def key():
        cache.code_fingerprint.cache_clear()
        return cache.person_hash(p)

    k0 = key()
    builder.write_text("v2")
    k1 = key()
    prompt.write_text("p2")
    k2 = key()
    (tmp_path / "people" / "seed.py").write_text("unrelated")
    assert len({k0, k1, k2}) == 3 and key() == k2           # the seed is not card code
    cache.code_fingerprint.cache_clear()


def test_missing_paths_add_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(cache, "APP_DIR", tmp_path)
    cache.code_fingerprint.cache_clear()
    assert cache.code_fingerprint("people/agent_card.py") == cache.code_fingerprint()
    cache.code_fingerprint.cache_clear()


def test_conversation_endpoint_never_serves_debrief(monkeypatch):
    conv = Conversation(id="c-88", a_id="a", b_id="b", turns=[])
    store.conversations["c-88"] = conv
    try:
        body = client.get("/conversations/c-88").json()
        assert body["id"] == "c-88" and "debrief" not in body
        if "debrief" in Conversation.model_fields:                 # once #78 lands
            store.conversations["c-88"] = conv.model_copy(update={"debrief": {"a": "SECRET-CONCERN"}})
            assert "SECRET-CONCERN" not in client.get("/conversations/c-88").text
    finally:
        store.conversations.pop("c-88", None)
