"""Part 4. Join with LinkedIn (OpenID Connect): off without keys, state checked, the attendee's own data only."""
from urllib.parse import parse_qs, urlparse

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.platform import linkedin
from app.platform.store import store

client = TestClient(app)


@pytest.fixture
def keys(monkeypatch):
    monkeypatch.setenv("LINKEDIN_CLIENT_ID", "cid")
    monkeypatch.setenv("LINKEDIN_CLIENT_SECRET", "csecret")
    monkeypatch.setenv("WEB_URL", "https://web.example")


def test_off_without_keys(monkeypatch):
    monkeypatch.delenv("LINKEDIN_CLIENT_ID", raising=False)
    assert client.get("/auth/linkedin/status").json() == {"enabled": False}
    assert client.get("/auth/linkedin/start", follow_redirects=False).status_code == 404


def test_start_sends_to_linkedin_with_openid_scopes(keys):
    r = client.get("/auth/linkedin/start", follow_redirects=False)
    assert r.status_code == 302
    u = urlparse(r.headers["location"])
    q = parse_qs(u.query)
    assert u.netloc == "www.linkedin.com" and q["scope"] == ["openid profile"] and q["client_id"] == ["cid"]
    assert q["redirect_uri"][0].endswith("/auth/linkedin/callback") and q["state"][0]


def test_callback_rejects_unknown_state(keys):
    r = client.get("/auth/linkedin/callback?code=x&state=forged", follow_redirects=False)
    assert r.status_code == 302 and "li_error=1" in r.headers["location"]


def test_full_flow_prefills_and_signs_up_with_photo(keys, monkeypatch):
    start = client.get("/auth/linkedin/start", follow_redirects=False)
    state = parse_qs(urlparse(start.headers["location"]).query)["state"][0]

    def fake(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/accessToken"):
            assert b"client_secret=csecret" in request.content and b"code=good" in request.content
            return httpx.Response(200, json={"access_token": "tok", "expires_in": 3600})
        assert request.headers["authorization"] == "Bearer tok"
        return httpx.Response(200, json={"name": "Ana  Pérez", "email": "ana@example.com", "email_verified": True,
                                         "picture": "https://media.licdn.com/dms/image/abc"})
    real = linkedin.exchange
    monkeypatch.setattr(linkedin, "exchange", lambda code, uri: real(code, uri, httpx.Client(transport=httpx.MockTransport(fake))))
    cb = client.get(f"/auth/linkedin/callback?code=good&state={state}", follow_redirects=False)
    loc = urlparse(cb.headers["location"])
    assert loc.netloc == "web.example" and loc.path == "/join"
    ticket = parse_qs(loc.query)["li"][0]
    assert loc.fragment == "about"                     # the web opens the "Tell us about you" box
    assert "tok" not in cb.headers["location"] and "good" not in cb.headers["location"]
    assert client.get(f"/auth/linkedin/ticket/{ticket}").json() == {
        "name": "Ana Pérez", "photo": "https://media.licdn.com/dms/image/abc"}          # never the email (#261)
    # a state is good once
    again = client.get(f"/auth/linkedin/callback?code=good&state={state}", follow_redirects=False)
    assert "li_error=1" in again.headers["location"]
    r = client.post("/events/nova-claude-hackathon/profiles",
                    data={"name": "Ana Pérez", "interests": "AI", "offers": "x", "cv_text": "Engineer.", "li": ticket})
    assert r.status_code == 200, r.text
    pid = r.json()["profile_id"]
    try:
        p = store.people[pid]
        assert not p.email and p.extra["photo"].startswith("https://media.licdn.com/")   # a handed-over ticket can't set an email
        assert p.extra["via_linkedin"] is True
        assert client.get(f"/auth/linkedin/ticket/{ticket}").status_code == 404     # taken
    finally:
        for t in (store.edit_tokens, store.cards, store.people, store.event_of):
            t.pop(pid, None)


def test_photo_from_another_host_is_dropped():
    assert linkedin._clean({"name": "A", "picture": "https://evil.example/x.png"})["photo"] == ""
    assert "email" not in linkedin._clean({"name": "A", "email": "a@x.com", "email_verified": True})   # never kept (#261)


def test_expired_ticket_on_sign_up():
    r = client.post("/events/nova-claude-hackathon/profiles", data={"name": "X", "cv_text": "y", "li": "nope"})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "linkedin_expired"


def test_callback_from_another_browser_is_refused(keys):
    """A state started in one browser can't be finished in another (no nonce cookie, or a different one)."""
    start = client.get("/auth/linkedin/start", follow_redirects=False)
    assert "li_nonce" in start.headers["set-cookie"] and "HttpOnly" in start.headers["set-cookie"]
    state = parse_qs(urlparse(start.headers["location"]).query)["state"][0]
    other = TestClient(app)                      # a fresh browser: no cookie
    r = other.get(f"/auth/linkedin/callback?code=good&state={state}", follow_redirects=False)
    assert "li_error=1" in r.headers["location"] and "li=" not in r.headers["location"].replace("li_error", "")


def test_handed_over_ticket_carries_no_email(keys, monkeypatch):
    """#261: a ticket made by A and opened by B prefills no email and sets none on B's sign-up."""
    linkedin._tickets.clear()
    t = linkedin.new_ticket(linkedin._clean({"name": "Attacker", "email": "evil@x.com", "email_verified": True}))
    b = TestClient(app)
    assert "email" not in b.get(f"/auth/linkedin/ticket/{t}").json()
    r = b.post("/events/nova-claude-hackathon/profiles", data={"name": "Victim", "cv_text": "y", "li": t})
    pid = r.json()["profile_id"]
    try:
        assert not store.people[pid].email
    finally:
        for tb in (store.edit_tokens, store.cards, store.people, store.event_of):
            tb.pop(pid, None)
