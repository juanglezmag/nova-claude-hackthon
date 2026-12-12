"""Meetings v2 (round 2) test world: one fair with two companies, fictional people with their own ids (R...), fixtures
that capture every email function instead of sending it, and helpers. No test here calls Claude, Resend or Nova."""
import math
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app import people
from app.contracts import MatchResult, Person, Verdict, now
from app.main import app
from app.platform import admin as admin_mod
from app.platform import auth, events, intros, recruiters, tombstone
from app.platform.models import EventRecord, Intro, Meeting, SlotOffer, StandInfo
from app.platform.store import store

client = TestClient(app)
SLUG = "mv2r-fair"
TOKENS: dict[str, str] = {}
MAILS: list[tuple] = []                      # (function name, *args) of every email function the platform called
LOGIN_CODES: list[tuple[str, str, str]] = []  # (email, code, company)
REC_EMAIL = "rita.vega@karumi.example"
NAMES = {"RkH": "Karumi · Hiring", "RkE": "Karumi · Engineering", "RpH": "Prosper AI · Hiring",
         "Rc1": "Ana Ruiz", "Rc2": "Bea Gil", "Rc3": "Carlos Sanz", "Rc4": "Dana Lim", "Rc5": "Eli Roca",
         "Rc6": "Fran Mir", "Rc7": "Gus Pena", "Rc8": "Hana Soto"}
TABLES = ("people", "event_of", "edit_tokens", "results", "intros", "events", "recruiter_codes", "recruiter_sessions",
          "slot_offers")


def person(pid: str, name: str | None = None, email: str | None = None) -> None:
    store.people[pid] = Person(id=pid, source="live", display_name=name or NAMES.get(pid, pid),
                               email=f"{pid.lower()}@mail.example" if email is None else email)
    store.event_of[pid] = SLUG
    TOKENS[pid] = auth.new_token(pid)


def hdr(pid: str) -> dict:
    return {"X-Edit-Token": TOKENS[pid]}


@pytest.fixture
def fair(monkeypatch):
    monkeypatch.setenv("MEETING_CLOCK", "0")
    monkeypatch.delenv("RESEND_API_KEY", raising=False)
    monkeypatch.setattr(admin_mod, "CACHE_TTL", 0)
    for t in TABLES:         # a private copy of every table: other tests leave meetings behind that the clock would find
        monkeypatch.setattr(store, t, dict(getattr(store, t).items()) if t == "events" else {})
    tombstone._reset()
    recruiters._wrong.clear()
    recruiters.forget_indexes()
    TOKENS.clear()
    MAILS.clear()
    LOGIN_CODES.clear()
    for name in ("send_reminder", "send_cancelled", "send_spot_offer", "send_contacts"):
        monkeypatch.setattr(people, name, lambda *a, _n=name: MAILS.append((_n, *a)) or {}, raising=False)
    monkeypatch.setattr(people, "send_login_code",
                        lambda email, code, company: LOGIN_CODES.append((email, code, company)) or "id", raising=False)
    base = events.record(events.DEFAULT_EVENT.id).event
    store.events[SLUG] = EventRecord(event=base.model_copy(update={"id": SLUG, "name": "Fair"}), created_at=now(),
                                     stands=["RkH", "RkE", "RpH"],
                                     stand_info={"RkH": StandInfo(company="Karumi"), "RkE": StandInfo(company="Karumi"),
                                                 "RpH": StandInfo(company="Prosper AI")})
    for pid in NAMES:
        person(pid)
    yield
    tombstone._reset()
    recruiters._wrong.clear()
    recruiters.forget_indexes()


# ---- building blocks -------------------------------------------------------------------------------------------------

def grid(hours: float = 30, minutes: float = 0) -> datetime:
    """A 15-minute slot boundary that far from now (UTC)."""
    t = (datetime.now(timezone.utc) + timedelta(hours=hours, minutes=minutes)).timestamp()
    return datetime.fromtimestamp(math.ceil(t / 900) * 900, timezone.utc)


def match(a: str, b: str, is_match: bool = True, score: int = 80) -> str:
    cid = f"c-{a}-{b}"
    v = Verdict(a_id=a, b_id=b, value_for_a=4, value_for_b=4, dealbreaker_hit=False, evidence=["q"],
                first_question="q", reasons=["Both build data tools"], outcome="yes" if is_match else "no")
    store.results[a] = [*store.results.get(a, []),
                        MatchResult(a_id=a, b_id=b, is_match=is_match, score=score, verdict=v, conversation_id=cid)]
    return cid


def meet(cand: str, stand: str, hours: float = 30, status: str = "confirmed", place: str | None = None,
         proposed_by: str | None = None, at: datetime | None = None, by_agents: bool = False) -> Intro:
    """An accepted intro with a meeting, written straight into the store (a real match behind it). The place is the
    company's stand place ("Stand N · Company", #309 captain) unless given."""
    place = place or intros.stand_place(stand) or "Mesa 1, zona central"      # people meet at the tables
    cid = match(cand, stand)
    when = at or grid(hours)
    i = Intro(id=f"i-{cand}-{stand}", match_id=cid, a_id=cand, b_id=stand, score=80, first_question="q", from_id=cand,
              to_id=stand, status="accepted", created_at=now() - timedelta(days=3), decided_at=now() - timedelta(days=3),
              meeting=Meeting(at=when, place=place, proposed_by=proposed_by or stand, status=status,
                              updated_at=now() - timedelta(days=2), by_agents=by_agents))
    store.intros[i.id] = i
    return i


def waiting(*cands: tuple[str, int, bool], stand: str = "RkH") -> None:
    """Candidates on the stand's waitlist: (id, score, is_match)."""
    for pid, score, is_match in cands:
        match(pid, stand, is_match=is_match, score=score)


def offers(freed_from: str | None = None) -> list[SlotOffer]:
    return [o for o in store.slot_offers.values() if freed_from is None or o.freed_from == freed_from]


def sent(name: str) -> list[tuple]:
    return [m for m in MAILS if m[0] == name]


def code(company: str = "Karumi") -> str:
    return recruiters.new_code(SLUG, company)


def login(co: str, name: str = "Rita Vega", email: str | None = None):
    body = {"code": co, "name": name}
    if email is not None:
        body["email"] = email
    return client.post("/recruiter/login", json=body)


def verified_session(co: str, email: str = REC_EMAIL, name: str = "Rita Vega") -> dict:
    """Sign in with an email and verify it with the mailed code; returns the recruiter's headers."""
    r = login(co, name, email)
    assert r.status_code == 200, r.text
    h = {"X-Recruiter-Token": r.json()["token"]}
    assert client.post("/recruiter/email/verify", json={"code": LOGIN_CODES[-1][1]}, headers=h).status_code == 200
    return h


def pending_session(co: str, email: str = REC_EMAIL, name: str = "Rita Vega") -> dict:
    r = login(co, name, email)
    assert r.status_code == 200, r.text
    return {"X-Recruiter-Token": r.json()["token"]}


def rec_post(path: str, h: dict, body: dict | None = None):
    return client.post(f"/recruiter{path}", json=body or {}, headers=h)


def cand_cancel(iid: str, by: str):
    return client.post(f"/intros/{iid}/meeting/cancel", json={"by": by}, headers=hdr(by))


def claim(offer: SlotOffer, by: str, slot: dict | None = None):
    if slot is None:
        view = client.get(f"/offers/{offer.id}", params={"by": by}, headers=hdr(by)).json()
        slot = view["slots"][0]
    return client.post(f"/offers/{offer.id}/claim", json={"by": by, "at": slot["at"], "place": slot["place"]},
                       headers=hdr(by))


def open_offer(cand: str, stand: str = "RkH", hours: float = 30, place: str | None = None) -> SlotOffer:
    """An offer written straight into the store (for claim tests that do not need a cancel first), at the stand place."""
    place = place or intros.stand_place(stand) or "Mesa 1, zona central"      # people meet at the tables
    o = SlotOffer(id=f"o-{cand}-{len(store.slot_offers)}", slug=SLUG, company="Karumi", stand_id=stand, candidate_id=cand,
                  at=grid(hours), place=place, status="open", created_at=now(), expires_at=now() + timedelta(minutes=15),
                  freed_from=f"gone-{cand}")
    store.slot_offers[o.id] = o
    return o


