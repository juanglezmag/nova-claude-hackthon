"""Part 4. Card cache that survives restarts: one agent card per distinct Person content."""
from __future__ import annotations

import hashlib
import json
import logging
import os
import uuid
from datetime import timedelta
from functools import lru_cache
from pathlib import Path

from app.contracts import AgentCard, Conversation, Person, Verdict, now
from app.platform import settings
from app.platform.store import store

logger = logging.getLogger(__name__)

APP_DIR = Path(__file__).resolve().parent.parent


def _sha(*chunks: str) -> str:
    h = hashlib.sha256()
    for c in chunks:
        h.update(c.encode())
        h.update(b" ")
    return h.hexdigest()[:32]


@lru_cache(maxsize=None)
def code_fingerprint(*paths: str) -> str:
    """Hash of every file (code, prompts, data; not __pycache__) under the given folders or files (relative to app/):
    a change invalidates the cache. A path that does not exist yet adds nothing, so it can be listed before it lands."""
    h = hashlib.sha256()
    for rel in paths:
        root = APP_DIR / rel
        files = [root] if root.is_file() else sorted(root.rglob("*")) if root.is_dir() else []
        for f in files:
            if f.is_file() and "__pycache__" not in f.parts:
                h.update(str(f.relative_to(APP_DIR)).encode())
                h.update(f.read_bytes())
    return h.hexdigest()[:16]


def _own_fingerprint() -> str:
    """contracts.py and fakes.py: a change in the shape of the data or in the mock cards invalidates saved cards."""
    h = hashlib.sha256()
    for f in (APP_DIR / "contracts.py", APP_DIR / "platform" / "fakes.py"):
        h.update(f.read_bytes())
    return h.hexdigest()[:16]


# Code that writes a card: Part 2's agents/ and, since #74, Part 1's card builder and its prompts (ask #88).
CARD_CODE = ("agents", "people/agent_card.py", "people/prompts")


def _models() -> str:
    return ",".join(f"{k}={v}" for k, v in sorted(os.environ.items()) if "MODEL" in k.upper())


def person_hash(p: Person) -> str:
    """Hash of the Person without its id, plus the agents code and whether cards are mocked."""
    canon = json.dumps(p.model_dump(mode="json", exclude={"id"}), sort_keys=True, ensure_ascii=False)
    mode = "mock" if "cards" in settings.mock_parts() else "real"
    models = _models()
    # Part 1's own test (agent_card.use_mock): a card built offline (no key, or MOCK_LLM=1) is not reused online.
    from app.people.agent_card import use_mock
    keyed = "nokey" if use_mock() else "key"
    return _sha(canon, code_fingerprint(*CARD_CODE), _own_fingerprint(), models, mode, keyed)


def cached_card(p: Person) -> AgentCard | None:
    rows = store.db.q("SELECT json FROM card_cache WHERE person_hash=?", (person_hash(p),))
    if not rows:
        return None
    try:
        return AgentCard.model_validate_json(rows[0]["json"]).model_copy(update={"person_id": p.id})
    except Exception:                                          # unreadable entry counts as a miss
        return None


def save_card(p: Person, card: AgentCard) -> None:
    store.db.x("INSERT OR REPLACE INTO card_cache(person_hash, json, created_at) VALUES(?,?,?)",
               (person_hash(p), card.model_dump_json(), now().isoformat()))


def _canon(model) -> str:
    """Canonical JSON: equal objects hash the same even if a dict inside was built in another key order."""
    return json.dumps(model.model_dump(mode="json"), sort_keys=True, ensure_ascii=False)


def pair_key(a: AgentCard, b: AgentCard, max_turns: int) -> str:
    """Ordered (a speaks first). Changes with either card, the turn limit, the code of Parts 2 and 3, the models
    and whether converse and judge are mocked."""
    mode = ",".join(sorted(g for g in ("converse", "judge") if g in settings.mock_parts())) or "real"
    return _sha(_canon(a), _canon(b), _vault_view(a), _vault_view(b), str(max_turns),
                code_fingerprint("agents", "matching"), _own_fingerprint(), _models(), mode)


def _vault_view(card: AgentCard) -> str:
    """What Parts 2 and 3 read from Part 3's vault for this person, outside the stored card (ask #130): the ask items
    converse adds (card_guard.with_vault_ask) and the vault entry the judge's scorer reads. Either changing must
    invalidate the pair. Unreadable means "unknown": a fresh key, never a stale replay."""
    try:
        from app.agents.card_guard import with_vault_ask
        from app.matching import vault
        ask = with_vault_ask(card).ask if "ask" in type(card).model_fields else []
        entry = vault.get(card.person_id)
        return json.dumps({"ask": ask, "vault": entry.model_dump(mode="json") if entry else None}, sort_keys=True, ensure_ascii=False)
    except Exception:
        logger.exception("vault view for the pair key failed (%s)", card.person_id)
        return "unknown:" + uuid.uuid4().hex


def get_pair(key: str) -> tuple[Conversation, Verdict] | None:
    """The saved conversation and verdict for this key, or None (also when PAIR_CACHE=0 or the entry is unreadable)."""
    if not settings.pair_cache_on():
        return None
    rows = store.db.q("SELECT conversation, verdict FROM pair_cache WHERE key=?", (key,))
    if not rows:
        return None
    try:
        return (Conversation.model_validate_json(rows[0]["conversation"]), Verdict.model_validate_json(rows[0]["verdict"]))
    except Exception:
        return None


def put_pair(key: str, conv: Conversation, verdict: Verdict) -> None:
    if not settings.pair_cache_on():
        return
    store.db.x("INSERT OR REPLACE INTO pair_cache(key, a_id, b_id, conversation, verdict, created_at) VALUES(?,?,?,?,?,?)",
               (key, conv.a_id, conv.b_id, conv.model_dump_json(), verdict.model_dump_json(), now().isoformat()))


def prune_pairs(ttl_hours: float | None = None) -> int:
    """Delete saved pairs older than PAIR_CACHE_TTL_H hours (they hold conversation text). Returns rows deleted."""
    hours = settings.pair_cache_ttl_h() if ttl_hours is None else ttl_hours
    return store.db.x("DELETE FROM pair_cache WHERE created_at < ?", ((now() - timedelta(hours=hours)).isoformat(),))
