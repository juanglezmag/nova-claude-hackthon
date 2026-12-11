"""OAuth token store for the Nova Recruiter MCP (authorization code + PKCE, refresh token).

The token file is written once by `python -m app.people.nova_login` (a person logs in with the staging
Recruiter account in the browser) and refreshed here when it is about to expire. Never log its
contents.

File: NOVA_TOKEN_FILE, default ~/.config/nova-hackathon/token.json (outside the repo, mode 0600).

Deploy (Railway): with no token file, the first use seeds it from NOVA_REFRESH_TOKEN + NOVA_CLIENT_ID
(+ NOVA_CLIENT_SECRET, NOVA_TOKEN_ENDPOINT, NOVA_RESOURCE; the last two are discovered from
NOVA_MCP_URL when absent), refreshes, and saves to NOVA_TOKEN_FILE (a volume path). Once the file
exists it wins over the variables: a rotated refresh token lives only there.
`python -m app.people.nova_auth --export-env` helps copy the values. Never log token contents.
"""
from __future__ import annotations

import json
import logging
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.parse
from pathlib import Path

import httpx

CONFIG_DIR = Path.home() / ".config" / "nova-hackathon"  # outside the repo: nothing to gitignore
DEFAULT_TOKEN_FILE = CONFIG_DIR / "token.json"
REFRESH_MARGIN_S = 120
ENV_VARS = ("NOVA_REFRESH_TOKEN", "NOVA_CLIENT_ID", "NOVA_CLIENT_SECRET", "NOVA_TOKEN_ENDPOINT", "NOVA_RESOURCE")
_lock = threading.Lock()
log = logging.getLogger(__name__)


def token_file() -> Path:
    return Path(os.getenv("NOVA_TOKEN_FILE") or DEFAULT_TOKEN_FILE)


def save(data: dict, path: Path | None = None) -> None:
    path = path or token_file()
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    os.chmod(tmp, 0o600)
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


def _discover_endpoint(client: httpx.Client | None) -> tuple[str, str]:
    """(token_endpoint, resource) from NOVA_MCP_URL's OAuth metadata. Raises on any failure."""
    url = os.getenv("NOVA_MCP_URL", "").strip()
    if not url:
        raise RuntimeError("NOVA_TOKEN_ENDPOINT or NOVA_MCP_URL is needed to seed the Nova token")
    parts = urllib.parse.urlsplit(url)
    origin = f"{parts.scheme}://{parts.netloc}"
    c = client or httpx.Client(timeout=15)
    try:
        prm = c.get(origin + "/.well-known/oauth-protected-resource").json()
        issuer = (prm.get("authorization_servers") or [origin])[0].rstrip("/")
        meta = c.get(issuer + "/.well-known/oauth-authorization-server").json()
    finally:
        if client is None:
            c.close()
    return meta["token_endpoint"], prm.get("resource", url)


def seed_from_env(client: httpx.Client | None = None) -> dict | None:
    """Token record built from the NOVA_* variables, or None if they are not set. Not yet refreshed."""
    refresh_token = os.getenv("NOVA_REFRESH_TOKEN", "").strip()
    client_id = os.getenv("NOVA_CLIENT_ID", "").strip()
    if not (refresh_token and client_id):
        return None
    data = {"refresh_token": refresh_token, "client_id": client_id}
    if os.getenv("NOVA_CLIENT_SECRET", "").strip():
        data["client_secret"] = os.environ["NOVA_CLIENT_SECRET"].strip()
    endpoint = os.getenv("NOVA_TOKEN_ENDPOINT", "").strip()
    resource = os.getenv("NOVA_RESOURCE", "").strip()
    if not endpoint:
        endpoint, found = _discover_endpoint(client)
        resource = resource or found
    data["token_endpoint"] = endpoint
    if resource:
        data["resource"] = resource
    return data


def access_token(client: httpx.Client | None = None) -> str | None:
    """Valid access token (refreshing it if needed), or None if there is none or Nova refuses.

    The token file wins; with no file it is seeded from the environment. Failures log only the
    error class / HTTP code, never token contents.
    """
    path = token_file()
    with _lock:
        try:
            if path.exists():
                data = json.loads(path.read_text())
            else:
                data = seed_from_env(client)
                if data is None:
                    return None
            expires_at = float(data.get("expires_at") or 0)
            stale = not data.get("access_token") or (expires_at and expires_at - time.time() < REFRESH_MARGIN_S)
            if data.get("refresh_token") and stale:
                data = refresh(data, client)
                save(data, path)
            return data.get("access_token")
        except Exception as e:  # noqa: BLE001 - RuntimeError carries only the HTTP code, never a body
            log.warning("nova token unavailable: %s", e if isinstance(e, RuntimeError) else type(e).__name__)
            return None


def export_env(file: Path | None = None) -> int:
    """Print the variable NAMES to set on Railway; copy their values to the clipboard if possible."""
    file = file or token_file()
    print("Set these variables in Railway (names only; values are never printed):")
    for name in ENV_VARS:
        print(f"  {name}")
    print("  NOVA_TOKEN_FILE=/data/nova_token.json   (a path on the Railway volume)")
    if not file.exists():
        print(f"No local token file at {file}: run python -m app.people.nova_login first.")
        return 1
    data = json.loads(file.read_text())
    values = {"NOVA_REFRESH_TOKEN": data.get("refresh_token"), "NOVA_CLIENT_ID": data.get("client_id"),
              "NOVA_CLIENT_SECRET": data.get("client_secret"), "NOVA_TOKEN_ENDPOINT": data.get("token_endpoint"),
              "NOVA_RESOURCE": data.get("resource")}
    text = "".join(f"{k}={v}\n" for k, v in values.items() if v)
    if shutil.which("pbcopy"):
        subprocess.run(["pbcopy"], input=text.encode(), check=True)
        print("Copied NAME=value lines to the clipboard. Paste them into Railway's raw editor, then clear it.")
    else:
        print(f"No pbcopy. Open {file} yourself and copy refresh_token, client_id, client_secret (if present),")
        print("token_endpoint and resource into the variables above. Do not paste them into chat or logs.")
    return 0


if __name__ == "__main__":
    if "--export-env" in sys.argv[1:]:
        raise SystemExit(export_env())
    sys.exit("usage: python -m app.people.nova_auth --export-env")
