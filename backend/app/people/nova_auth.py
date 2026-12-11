"""OAuth token store for the Nova Recruiter MCP (authorization code + PKCE, refresh token).

The token file is written once by `python -m app.people.nova_login` (a person logs in with the staging
Recruiter account in the browser) and refreshed here when it is about to expire. Never log its
contents.

File: NOVA_TOKEN_FILE, default ~/.config/nova-hackathon/token.json (outside the repo, mode 0600).
"""
from __future__ import annotations

import json
import os
import threading
import time
from pathlib import Path

import httpx

CONFIG_DIR = Path.home() / ".config" / "nova-hackathon"  # outside the repo: nothing to gitignore
DEFAULT_TOKEN_FILE = CONFIG_DIR / "token.json"
REFRESH_MARGIN_S = 120
_lock = threading.Lock()


def token_file() -> Path:
    return Path(os.getenv("NOVA_TOKEN_FILE") or DEFAULT_TOKEN_FILE)


def save(data: dict, path: Path | None = None) -> None:
    path = path or token_file()
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(data, f)
    os.replace(tmp, path)


def with_expiry(token_response: dict, now: float | None = None) -> dict:
    now = time.time() if now is None else now
    out = dict(token_response)
    if "expires_in" in out:
        out["expires_at"] = now + float(out["expires_in"])
    return out


def refresh(data: dict, client: httpx.Client | None = None) -> dict:
    form = {"grant_type": "refresh_token", "refresh_token": data["refresh_token"], "client_id": data["client_id"]}
    if data.get("client_secret"):
        form["client_secret"] = data["client_secret"]
    if data.get("resource"):
        form["resource"] = data["resource"]
    c = client or httpx.Client(timeout=15)
    try:
        r = c.post(data["token_endpoint"], data=form)
    finally:
        if client is None:
            c.close()
    if r.status_code != 200:
        raise RuntimeError(f"Nova token refresh failed with HTTP {r.status_code}")
    fresh = with_expiry(r.json())
    merged = {**data, **fresh}
    merged.setdefault("refresh_token", data["refresh_token"])  # keep it if not rotated
    return merged


def access_token(client: httpx.Client | None = None) -> str | None:
    """Valid access token from the token file (refreshing it if needed), or None if no file."""
    path = token_file()
    if not path.exists():
        return None
    with _lock:
        data = json.loads(path.read_text())
        expires_at = float(data.get("expires_at") or 0)
        if data.get("refresh_token") and expires_at and expires_at - time.time() < REFRESH_MARGIN_S:
            data = refresh(data, client)
            save(data, path)
        return data.get("access_token")
