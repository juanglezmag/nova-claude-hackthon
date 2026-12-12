"""Part 4. Join with LinkedIn (OpenID Connect): off without keys, state and ticket bound to the browser that signed in,
the attendee's own name and photo only. LinkedIn itself is always mocked: no test calls it."""
from urllib.parse import parse_qs, urlparse

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.platform import linkedin
from app.platform.store import store

SECRET = "browser-secret-abc"
H = linkedin.secret_hash(SECRET)
INFO = {"name": "Ana  Pérez", "email": "ana@example.com", "email_verified": True,
        "picture": "https://media.licdn.com/dms/image/abc"}


@pytest.fixture
def keys(monkeypatch):
    monkeypatch.setenv("LINKEDIN_CLIENT_ID", "cid")
    monkeypatch.setenv("LINKEDIN_CLIENT_SECRET", "csecret")
    monkeypatch.setenv("WEB_URL", "https://web.example")
    linkedin._states.clear()
    linkedin._tickets.clear()
    linkedin._tickets_owner.clear()


@pytest.fixture
def mock_linkedin(monkeypatch):
    """LinkedIn answers a good token and userinfo for code=good; nothing leaves the process."""
    def fake(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/accessToken"):
            assert b"client_secret=csecret" in request.content and b"code=good" in request.content
            return httpx.Response(200, json={"access_token": "tok", "expires_in": 3600})
        assert request.headers["authorization"] == "Bearer tok"
        return httpx.Response(200, json=INFO)
    real = linkedin.exchange
    monkeypatch.setattr(linkedin, "exchange", lambda code, uri: real(code, uri, httpx.Client(transport=httpx.MockTransport(fake))))


def _start(c: TestClient):
    r = c.get(f"/auth/linkedin/start?h={H}", follow_redirects=False)
    assert r.status_code == 302, r.text
    return r, parse_qs(urlparse(r.headers["location"]).query)["state"][0]


def _signed_in(c: TestClient) -> str:
    _, state = _start(c)
    cb = c.get(f"/auth/linkedin/callback?code=good&state={state}", follow_redirects=False)
    loc = urlparse(cb.headers["location"])
    assert loc.netloc == "web.example" and loc.path == "/join" and loc.fragment == "about"
    assert "tok" not in cb.headers["location"] and "good" not in cb.headers["location"]
    return parse_qs(loc.query)["li"][0]


def test_off_without_keys(monkeypatch):
    monkeypatch.delenv("LINKEDIN_CLIENT_ID", raising=False)
    c = TestClient(app)
    assert c.get("/auth/linkedin/status").json() == {"enabled": False}
    assert c.get(f"/auth/linkedin/start?h={H}", follow_redirects=False).status_code == 404


def test_start_needs_the_secret_hash_and_sets_a_safe_cookie(keys):
    c = TestClient(app)
    assert c.get("/auth/linkedin/start", follow_redirects=False).status_code == 422
    assert c.get("/auth/linkedin/start?h=nothex", follow_redirects=False).status_code == 422
    r = c.get(f"/auth/linkedin/start?h={H}", follow_redirects=False, headers={"x-forwarded-proto": "https"})
    q = parse_qs(urlparse(r.headers["location"]).query)
    assert urlparse(r.headers["location"]).netloc == "www.linkedin.com"
    assert q["scope"] == ["openid profile"] and q["client_id"] == ["cid"]
    assert q["redirect_uri"][0].endswith("/auth/linkedin/callback")
    cookie = r.headers["set-cookie"].lower()
    assert "li_nonce=" in cookie and "httponly" in cookie and "samesite=lax" in cookie
    assert "path=/auth/linkedin" in cookie and "secure" in cookie


def test_full_flow_prefills_name_and_photo_and_signs_up(keys, mock_linkedin):
    c = TestClient(app)
    ticket = _signed_in(c)
    assert c.get(f"/auth/linkedin/ticket/{ticket}", headers={"X-Li-Secret": SECRET}).json() == {
        "name": "Ana Pérez", "photo": "https://media.licdn.com/dms/image/abc"}          # never the email
    r = c.post("/events/nova-claude-hackathon/profiles",
               data={"consent": True, "name": "Ana Pérez", "interests": "AI", "offers": "x", "cv_text": "Engineer.", "li": ticket, "li_secret": SECRET})
    assert r.status_code == 200, r.text
    pid = r.json()["profile_id"]
    try:
        p = store.people[pid]
        assert not p.email and p.extra["photo"].startswith("https://media.licdn.com/") and p.extra["via_linkedin"] is True
        assert c.get(f"/auth/linkedin/ticket/{ticket}", headers={"X-Li-Secret": SECRET}).status_code == 404     # taken
    finally:
        for t in (store.edit_tokens, store.cards, store.people, store.event_of):
            t.pop(pid, None)


def test_state_is_single_use(keys, mock_linkedin):
    c = TestClient(app)
    _, state = _start(c)
    c.get(f"/auth/linkedin/callback?code=good&state={state}", follow_redirects=False)
    again = c.get(f"/auth/linkedin/callback?code=good&state={state}", follow_redirects=False)
    assert "li_error=1" in again.headers["location"]


def test_callback_from_another_browser_is_refused_and_does_not_burn_the_state(keys, mock_linkedin):
    a = TestClient(app)
    _, state = _start(a)
    for other in (TestClient(app), TestClient(app, cookies={linkedin.COOKIE: "wrong"})):
        r = other.get(f"/auth/linkedin/callback?code=good&state={state}", follow_redirects=False)
        assert r.status_code == 302 and "li_error=1" in r.headers["location"]
        assert "li=" not in r.headers["location"].replace("li_error", "")
    assert linkedin._same("abc", "é") is False                         # a non-ASCII cookie is a no, not a 500
    ok = a.get(f"/auth/linkedin/callback?code=good&state={state}", follow_redirects=False)   # the real browser still can
    assert "li=" in ok.headers["location"].replace("li_error", "")


def test_handed_over_ticket_is_useless_in_another_browser(keys, mock_linkedin):
    """#261: Mallory signs in and sends Victim her /join?li=<ticket> URL. Without Mallory's secret it prefills nothing
    and Victim's sign-up takes nothing from it."""
    ticket = _signed_in(TestClient(app))
    victim = TestClient(app)
    assert victim.get(f"/auth/linkedin/ticket/{ticket}").status_code == 404
    assert victim.get(f"/auth/linkedin/ticket/{ticket}", headers={"X-Li-Secret": "guess"}).status_code == 404
    r = victim.post("/events/nova-claude-hackathon/profiles", data={"consent": True, "name": "Victim", "cv_text": "y", "li": ticket})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "linkedin_expired"
    assert linkedin.peek(ticket, SECRET) is not None                     # still usable by its owner


def test_photo_from_another_host_is_dropped_and_email_never_kept():
    assert linkedin._clean({"name": "A", "picture": "https://evil.example/x.png"})["photo"] == ""
    assert "email" not in linkedin._clean({"name": "A", "email": "a@x.com", "email_verified": True})


def test_expired_ticket_on_sign_up():
    r = TestClient(app).post("/events/nova-claude-hackathon/profiles", data={"consent": True, "name": "X", "cv_text": "y", "li": "nope"})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "linkedin_expired"


def test_wrong_secret_on_sign_up_and_validation_errors_do_not_burn_the_ticket(keys, mock_linkedin):
    c = TestClient(app)
    ticket = _signed_in(c)
    wrong = c.post("/events/nova-claude-hackathon/profiles", data={"consent": True, "name": "A", "cv_text": "y", "li": ticket, "li_secret": "nope"})
    assert wrong.status_code == 422 and wrong.json()["detail"]["code"] == "linkedin_expired"
    bad = c.post("/events/nova-claude-hackathon/profiles", data={"consent": True, "name": "A", "cv_text": "y", "email": "not-an-email",
                                                                 "li": ticket, "li_secret": SECRET})
    assert bad.status_code == 422                                             # a typo in the form...
    assert linkedin.peek(ticket, SECRET) is not None                          # ...keeps the LinkedIn sign-in
    ok = c.post("/events/nova-claude-hackathon/profiles", data={"consent": True, "name": "A", "cv_text": "y", "li": ticket, "li_secret": SECRET})
    assert ok.status_code == 200, ok.text
    pid = ok.json()["profile_id"]
    for t in (store.edit_tokens, store.cards, store.people, store.event_of):
        t.pop(pid, None)
    assert linkedin.peek(ticket, SECRET) is None


def test_start_keeps_the_hash_and_tickets_forget_their_owner_when_gone(keys):
    linkedin.start_url("nova-claude-hackathon", "https://api/cb", "n1", H)
    assert next(iter(linkedin._states.values()))[0][2] == H
    t = linkedin.new_ticket({"name": "A", "photo": ""}, H)
    linkedin._tickets.pop(t)                                                  # expired
    linkedin.new_ticket({"name": "B", "photo": ""}, H)
    assert t not in linkedin._tickets_owner
