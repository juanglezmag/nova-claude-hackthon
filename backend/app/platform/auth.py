"""Part 4. Who may act for a profile: whoever holds its edit token (given once, by POST /profiles).
Only a sha256 of the token is stored. Other parts reuse require_owner for their own endpoints (interview, reveal)."""
from __future__ import annotations

import hashlib
import secrets

from fastapi import HTTPException

from app.platform import tombstone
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


def _holds_token(pid: str, token: str | None) -> bool:
    saved = store.edit_tokens.get(pid)
    return bool(saved and token and secrets.compare_digest(saved, token_hash(token)))


def is_owner(pid: str, token: str | None) -> bool:
    """False for a deleted profile, even while its token is still being removed."""
    return not tombstone.is_erased(pid) and _holds_token(pid, token)




def require_owner_to_erase(pid: str, token: str | None) -> None:
    """Like require_owner but ignores the tombstone, so a delete that failed half way can be retried with the same token."""
    if not _holds_token(pid, token):
        raise HTTPException(403, detail={"code": "not_owner", "message": "Edit token missing or wrong."})


def require_owner(pid: str, token: str | None) -> None:
    """403 unless `token` (the X-Edit-Token header) is the edit token of `pid`."""
    if not is_owner(pid, token):              # same answer whether or not pid exists
        raise HTTPException(403, detail={"code": "not_owner", "message": "Edit token missing or wrong."})


def pid_for_token(token: str | None) -> str | None:
    """The live profile whose edit token is `token` (compared by hash), or None for an unknown token or an erased profile."""
    if not token:
        return None
    h = token_hash(token)
    for pid, saved in list(store.edit_tokens.items()):
        if secrets.compare_digest(saved, h):
            return None if tombstone.is_erased(pid) else pid
    return None
