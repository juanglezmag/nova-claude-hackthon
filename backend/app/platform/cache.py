"""Part 4. Card cache that survives restarts: one agent card per distinct Person content."""
from __future__ import annotations

import hashlib
import json
import os
from functools import lru_cache
from pathlib import Path

from app.contracts import AgentCard, Person, now
from app.platform import settings
from app.platform.store import store

APP_DIR = Path(__file__).resolve().parent.parent


def _sha(*chunks: str) -> str:
    h = hashlib.sha256()
    for c in chunks:
        h.update(c.encode())
        h.update(b" ")
    return h.hexdigest()[:32]


@lru_cache(maxsize=None)
def code_fingerprint(*paths: str) -> str:
    """Hash of the code and prompt files under the given folders or files (relative to app/): a change there
    invalidates the cache. A path that does not exist yet adds nothing, so it can be listed before it lands."""
    h = hashlib.sha256()
    for rel in paths:
        root = APP_DIR / rel
        files = [root] if root.is_file() else sorted(root.rglob("*")) if root.is_dir() else []
        for f in files:
            if f.is_file() and f.suffix in (".py", ".md", ".txt", ".json") and "__pycache__" not in f.parts:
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


def person_hash(p: Person) -> str:
    """Hash of the Person without its id, plus the agents code and whether cards are mocked."""
    canon = json.dumps(p.model_dump(mode="json", exclude={"id"}), sort_keys=True, ensure_ascii=False)
    mode = "mock" if "cards" in settings.mock_parts() else "real"
    models = ",".join(f"{k}={v}" for k, v in sorted(os.environ.items()) if k.startswith(("ANTHROPIC_MODEL", "MODEL_")))
    return _sha(canon, code_fingerprint(*CARD_CODE), _own_fingerprint(), models, mode)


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
