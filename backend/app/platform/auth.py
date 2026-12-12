"""Part 4. Who may act for a profile: whoever holds its edit token (given once, by POST /profiles).
Only a sha256 of the token is stored. The connector token (bring-your-own-agent MCP URL) is a separate secret with a
narrower scope: it opens the MCP tools only, never the edit endpoints, and it is erased with the profile. Other parts reuse require_owner for their own endpoints (interview, reveal)."""
from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timezone

from fastapi import HTTPException

from app.platform import tombstone
from app.platform.store import store


CONSENT_VERSION = "2026-12-12.1"  # the notice that was displayed at sign-up
pending_signups = {r["id"]: r["created_at"] for r in store.db.q("SELECT id, created_at FROM agent_signups")}


def register_signup(pid: str, *, consent: bool) -> None:
    """Keep only the consent receipt, never personal fields, on a pending agent profile."""
    born = datetime.now(timezone.utc).timestamp()
    store.db.x("INSERT INTO agent_signups(id, created_at, consent_version) VALUES(?,?,?)",
               (pid, born, CONSENT_VERSION if consent else None))
    pending_signups[pid] = born


def signup_consent(pid: str) -> datetime | None:
    """Only explicit consent to this version counts. A missing shell, e.g. after a failed write, is not a yes."""
    p = store.people.get(pid)
    if p is not None:
        return p.consent_at if p.extra.get("consent_version") == CONSENT_VERSION else None
    rows = store.db.q("SELECT created_at FROM agent_signups WHERE id=? AND consent_version=?", (pid, CONSENT_VERSION))
    return datetime.fromtimestamp(rows[0]["created_at"], timezone.utc) if rows else None


def forget_signup(pid: str) -> None:
    """Clear the shell on expiry, deletion or success. Its consent now lives on the completed Person, if any."""
    from app.people import agent_page
    store.db.x("DELETE FROM agent_signups WHERE id=?", (pid,))
    pending_signups.pop(pid, None)
    agent_page.forget_signup(pid)
    agent_page.consent_given(pid)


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


def new_connector_token(pid: str) -> str:
    """Create, store (hashed, keyed by the hash) and return a connector token for `pid`. Not the edit token."""
    token = secrets.token_urlsafe(24)
    store.connector_tokens[token_hash(token)] = pid
    return token


def pid_for_connector(token: str | None) -> str | None:
    """The live profile this connector token belongs to, or None for an unknown token or an erased profile."""
    if not token:
        return None
    pid = store.connector_tokens.get(token_hash(token))
    return None if pid is None or tombstone.is_erased(pid) else pid


def drop_connector_tokens(pid: str) -> int:
    """Remove every connector token of `pid` (profile erase)."""
    gone = [h for h, p in store.connector_tokens.items() if p == pid]
    for h in gone:
        store.connector_tokens.pop(h, None)
    return len(gone)


def rotate_connector_token(pid: str) -> str | None:
    """Drop every connector token of `pid` and issue a new one, atomically with respect to erase: at most one is live.
    None when the profile was erased."""
    out: list[str] = []

    def write() -> None:
        drop_connector_tokens(pid)
        out.append(new_connector_token(pid))

    return out[0] if tombstone.write_unless_erased([pid], write) else None
