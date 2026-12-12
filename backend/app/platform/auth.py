"""Part 4. Who may act for a profile: whoever holds its edit token (given once, by POST /profiles).
Only a sha256 of the token is stored. Other parts reuse require_owner for their own endpoints (interview, reveal)."""
from __future__ import annotations

import hashlib
import secrets

from fastapi import HTTPException

from app.platform.store import store


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def new_token(pid: str) -> str:
    """Create, store (hashed) and return the edit token of a new live profile."""
    token = secrets.token_urlsafe(16)
    store.edit_tokens[pid] = token_hash(token)
    return token


def has_owner(pid: str) -> bool:
    """True for live profiles (someone holds their token). Seeded and simulated attendees have none."""
    return pid in store.edit_tokens


def is_owner(pid: str, token: str | None) -> bool:
    saved = store.edit_tokens.get(pid)
    return bool(saved and token and secrets.compare_digest(saved, token_hash(token)))


def require_owner(pid: str, token: str | None) -> None:
    """403 unless `token` (the X-Edit-Token header) is the edit token of `pid`."""
    if not is_owner(pid, token):              # same answer whether or not pid exists
        raise HTTPException(403, detail={"code": "not_owner", "message": "Edit token missing or wrong."})
