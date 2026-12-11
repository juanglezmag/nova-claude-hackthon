"""One-time login to the Nova Recruiter MCP (staging). Writes backend/.nova_token.json.

Run from the repo root:  backend/.venv/bin/python backend/scripts/nova_login.py
A browser opens; log in with the staging Recruiter account and approve. The script registers a
public OAuth client (dynamic registration), runs authorization code + PKCE (S256) with a
localhost callback, and stores access + refresh token (mode 0600, gitignored). Nothing secret is
printed. NOVA_MCP_URL is read from the environment or backend/.env.
"""
from __future__ import annotations

import base64
import hashlib
import http.server
import json
import os
import secrets
import sys
import threading
import time
import urllib.parse
import webbrowser
from pathlib import Path

import httpx

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
from app.people import nova_auth  # noqa: E402

TIMEOUT_S = 300
CALLBACK_PORT = int(os.getenv("NOVA_CALLBACK_PORT", "53682"))
CLIENT_FILE = BACKEND / ".nova_client.json"  # registered OAuth client, reused across runs (gitignored)


def mcp_url() -> str:
    url = os.getenv("NOVA_MCP_URL", "").strip()
    env = BACKEND / ".env"
    if not url and env.exists():
        for line in env.read_text().splitlines():
            if line.startswith("NOVA_MCP_URL="):
                url = line.split("=", 1)[1].strip().strip('"').strip("'")
    if not url:
        sys.exit("NOVA_MCP_URL not set (env or backend/.env)")
    return url


def discover(url: str, c: httpx.Client) -> dict:
    origin = "{0.scheme}://{0.netloc}".format(urllib.parse.urlsplit(url))
    prm = c.get(origin + "/.well-known/oauth-protected-resource").json()
    issuer = (prm.get("authorization_servers") or [origin])[0].rstrip("/")
    meta = c.get(issuer + "/.well-known/oauth-authorization-server").json()
    meta["resource"] = prm.get("resource", url)
    return meta


class _Callback(http.server.BaseHTTPRequestHandler):
    result: dict = {}

    def do_GET(self):  # noqa: N802
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
        if "code" not in q and "error" not in q:
            self.send_response(404)
            self.end_headers()
            return
        _Callback.result = {k: v[0] for k, v in q.items()}
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write("<p>Nova login done. You can close this tab.</p>".encode())

    def log_message(self, *a):  # keep the code out of the terminal
        pass


def _oauth_error(r: httpx.Response) -> str:
    """RFC 6749 error fields only (never echoes the request or any token)."""
    try:
        body = r.json()
    except ValueError:
        return f"(non-JSON body, {len(r.content)} bytes)"
    return f"{body.get('error', '?')}: {body.get('error_description', '')}".strip()


def registered_client(c: httpx.Client, meta: dict, redirect_uri: str) -> dict:
    """Reuse the client registered on a previous run (same issuer and redirect), else register once."""
    if CLIENT_FILE.exists():
        saved = json.loads(CLIENT_FILE.read_text())
        if saved.get("registration_endpoint") == meta["registration_endpoint"] and saved.get("redirect_uri") == redirect_uri:
            print("reusing registered client", flush=True)
            return saved
    for attempt in range(1, 4):
        try:
            reg = c.post(meta["registration_endpoint"], json={
                "client_name": "Nova hackathon backend (read-only search)",
                "redirect_uris": [redirect_uri],
                "grant_types": ["authorization_code", "refresh_token"],
                "response_types": ["code"],
                "token_endpoint_auth_method": "none",
            })
            break
        except httpx.TimeoutException:
            print(f"client registration timed out (attempt {attempt}/3)", flush=True)
            time.sleep(2 * attempt)
    else:
        sys.exit("client registration timed out 3 times; Nova staging may be down, try again later")
    if reg.status_code not in (200, 201):
        sys.exit(f"client registration failed: HTTP {reg.status_code} {_oauth_error(reg)}")
    client = {**reg.json(), "registration_endpoint": meta["registration_endpoint"], "redirect_uri": redirect_uri}
    nova_auth.save(client, CLIENT_FILE)
    return client


def main() -> None:
    url = mcp_url()
    with httpx.Client(timeout=60) as c:
        meta = discover(url, c)
        server = http.server.HTTPServer(("127.0.0.1", CALLBACK_PORT), _Callback)
        redirect_uri = f"http://127.0.0.1:{CALLBACK_PORT}/callback"
        client = registered_client(c, meta, redirect_uri)
        client_id = client["client_id"]
        client_secret = client.get("client_secret")
        print(f"registered client: auth_method={client.get('token_endpoint_auth_method')} "
              f"secret={'yes' if client_secret else 'no'}", flush=True)

        verifier = secrets.token_urlsafe(64)
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
        state = secrets.token_urlsafe(24)
        auth_url = meta["authorization_endpoint"] + "?" + urllib.parse.urlencode({
            "response_type": "code", "client_id": client_id, "redirect_uri": redirect_uri,
            "code_challenge": challenge, "code_challenge_method": "S256", "state": state,
            "resource": meta["resource"],
        })

        threading.Thread(target=server.serve_forever, daemon=True).start()
        print("Opening the browser to log in to Nova staging. If it does not open, visit:\n" + auth_url, flush=True)
        webbrowser.open(auth_url)
        start = time.time()
        while not _Callback.result and time.time() - start < TIMEOUT_S:
            time.sleep(0.3)
        server.shutdown()
        res = _Callback.result
        if not res:
            sys.exit("timed out waiting for the browser login")
        if res.get("error"):
            sys.exit(f"authorization refused: {res.get('error')} {res.get('error_description', '')}")
        if res.get("state") != state:
            sys.exit("state mismatch, aborting")

        form = {"grant_type": "authorization_code", "code": res["code"], "redirect_uri": redirect_uri,
                "client_id": client_id, "code_verifier": verifier, "resource": meta["resource"]}
        if client_secret:
            form["client_secret"] = client_secret
        tok = c.post(meta["token_endpoint"], data=form)
        err = _oauth_error(tok)
        if tok.status_code != 200 and ("invalid_target" in err or "resource" in err.lower()):
            print(f"retrying without resource ({err})", flush=True)
            form.pop("resource")
            tok = c.post(meta["token_endpoint"], data=form)
        if tok.status_code != 200:
            sys.exit(f"token exchange failed: HTTP {tok.status_code} {_oauth_error(tok)}")
        data = nova_auth.with_expiry(tok.json())
        data.update(client_id=client_id, token_endpoint=meta["token_endpoint"],
                    resource=form.get("resource", ""))
        if client_secret:
            data["client_secret"] = client_secret
        path = nova_auth.token_file()
        nova_auth.save(data, path)
        print(f"Saved Nova token to {path} (expires_in={tok.json().get('expires_in')}, "
              f"refresh={'yes' if data.get('refresh_token') else 'no'})")


if __name__ == "__main__":
    main()
