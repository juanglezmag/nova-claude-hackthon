"""Part 4. Join with LinkedIn: "Sign In with LinkedIn using OpenID Connect" (the only product a self-serve app gets).

The attendee consents on LinkedIn; we read their own name and photo (scopes openid, profile) and nothing
else, never anyone else's profile. The flow:

  GET /auth/linkedin/start?event=slug  -> LinkedIn's consent page (state kept here, 10 minutes)
  GET /auth/linkedin/callback          -> code exchanged for a token, /v2/userinfo read once, token dropped;
                                          a one-time ticket, then back to the web: /join?event=slug&li=<ticket>
  GET /auth/linkedin/ticket/{ticket}   -> the web prefills the form (name, photo); header X-Li-Secret: the secret
  POST /events/{slug}/profiles li=... li_secret=...  -> the sign-up takes the ticket: the photo goes on the person
The browser keeps a random secret and sends only its sha256 to start (h=); the ticket answers only to that secret.

Off (404) until LINKEDIN_CLIENT_ID and LINKEDIN_CLIENT_SECRET are set. Tickets and states live in memory only.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import re
import secrets
import threading
import time
from urllib.parse import urlencode

import httpx

AUTH_URL = "https://www.linkedin.com/oauth/v2/authorization"
TOKEN_URL = "https://www.linkedin.com/oauth/v2/accessToken"
USERINFO_URL = "https://api.linkedin.com/v2/userinfo"
SCOPES = "openid profile"   # no email: a ticket can be handed over (#261); people type their own
TTL_S = 600
MAX_PENDING = 2000
PHOTO_HOSTS = ("https://media.licdn.com/",)

_lock = threading.Lock()
_states: dict[str, tuple[tuple[str, str, str], float]] = {}   # state -> ((event slug, nonce, secret hash), created)
_tickets_owner: dict[str, str] = {}             # ticket -> sha256 of the browser's secret (sessionStorage), #261
HASH_RE = re.compile(r"^[0-9a-f]{64}$")
COOKIE = "li_nonce"
_tickets: dict[str, tuple[dict, float]] = {}   # ticket -> (name, photo), created


class LinkedInError(Exception):
    """LinkedIn said no, or answered something we can't use."""


def enabled() -> bool:
    return bool(os.getenv("LINKEDIN_CLIENT_ID", "").strip() and os.getenv("LINKEDIN_CLIENT_SECRET", "").strip())


def web_url() -> str:
    """Where the attendee goes back to after LinkedIn: WEB_URL, else the production front."""
    return (os.getenv("WEB_URL", "").strip() or "https://nova-agent-networking.vercel.app").rstrip("/")


def _sweep(table: dict, now: float) -> None:
    for k in [k for k, (_, t) in table.items() if now - t > TTL_S]:
        del table[k]


def secret_hash(secret: str) -> str:
    return hashlib.sha256(secret.encode()).hexdigest()


def _same(a: str, b: str) -> bool:
    try:
        return bool(a) and hmac.compare_digest(a.encode(), b.encode())
    except (AttributeError, UnicodeEncodeError):
        return False


def start_url(slug: str, redirect_uri: str, nonce: str, owner_hash: str) -> str:
    """LinkedIn's consent page for this event; the state ties the callback to it and to the browser's nonce cookie."""
    state = secrets.token_urlsafe(24)
    now = time.time()
    with _lock:
        _sweep(_states, now)
        if len(_states) >= MAX_PENDING:
            raise LinkedInError("too many sign-ins in progress")
        _states[state] = ((slug, nonce, owner_hash), now)
    q = {"response_type": "code", "client_id": os.environ["LINKEDIN_CLIENT_ID"].strip(), "redirect_uri": redirect_uri,
         "state": state, "scope": SCOPES}
    return f"{AUTH_URL}?{urlencode(q)}"


def take_state(state: str, nonce: str) -> tuple[str, str] | None:
    """(event slug, owner hash) of a state we issued to this browser (same nonce cookie), once. A wrong or missing
    cookie does not burn the state."""
    with _lock:
        _sweep(_states, time.time())
        got = _states.get(state)
        if not got or not _same(got[0][1], nonce):
            return None
        del _states[state]
    return got[0][0], got[0][2]


def _clean(info: dict) -> dict:
    name = " ".join(str(info.get("name") or f"{info.get('given_name', '')} {info.get('family_name', '')}").split())[:120]
    photo = str(info.get("picture") or "").strip()
    if not photo.startswith(PHOTO_HOSTS) or len(photo) > 2000:
        photo = ""
    return {"name": name, "photo": photo}


def exchange(code: str, redirect_uri: str, client: httpx.Client | None = None) -> dict:
    """Code -> token -> the attendee's own userinfo (name, photo). The token is not kept."""
    c = client or httpx.Client(timeout=15)
    try:
        r = c.post(TOKEN_URL, data={"grant_type": "authorization_code", "code": code, "redirect_uri": redirect_uri,
                                    "client_id": os.environ["LINKEDIN_CLIENT_ID"].strip(),
                                    "client_secret": os.environ["LINKEDIN_CLIENT_SECRET"].strip()})
        if r.status_code != 200 or "access_token" not in r.json():
            raise LinkedInError(f"token exchange answered {r.status_code}")
        u = c.get(USERINFO_URL, headers={"Authorization": f"Bearer {r.json()['access_token']}"})
        if u.status_code != 200:
            raise LinkedInError(f"userinfo answered {u.status_code}")
        info = _clean(u.json())
    except (httpx.HTTPError, ValueError) as e:
        raise LinkedInError(type(e).__name__) from e
    finally:
        if client is None:
            c.close()
    if not info["name"]:
        raise LinkedInError("no name in userinfo")
    return info


def new_ticket(info: dict, owner_hash: str) -> str:
    """A one-time ticket only the browser holding the secret behind `owner_hash` can read or use (#261)."""
    ticket = secrets.token_urlsafe(24)
    now = time.time()
    with _lock:
        _sweep(_tickets, now)
        for k in [k for k in _tickets_owner if k not in _tickets]:
            del _tickets_owner[k]
        if len(_tickets) >= MAX_PENDING:
            raise LinkedInError("too many sign-ins in progress")
        _tickets[ticket] = (info, now)
        _tickets_owner[ticket] = owner_hash
    return ticket


def _owned(ticket: str, secret: str) -> bool:
    return _same(_tickets_owner.get(ticket, ""), secret_hash(secret)) if secret else False


def peek(ticket: str, secret: str) -> dict | None:
    """The prefill for the form: name and photo only. Never the email: a ticket URL can be handed to someone else
    (#261), and a prefilled email would send that person's brief to whoever made the ticket. They type their own."""
    with _lock:
        _sweep(_tickets, time.time())
        got = _tickets.get(ticket) if _owned(ticket, secret) else None
    return dict(got[0]) if got else None


def take(ticket: str, secret: str) -> dict | None:
    with _lock:
        _sweep(_tickets, time.time())
        if not _owned(ticket, secret):
            return None
        got = _tickets.pop(ticket, None)
        _tickets_owner.pop(ticket, None)
    return got[0] if got else None
