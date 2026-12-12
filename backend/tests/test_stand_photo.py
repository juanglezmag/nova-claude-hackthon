"""Part 4. The organiser can give a stand person a LinkedIn photo and a title; only stand rows carry them."""
import pytest
from pydantic import ValidationError

from app.platform.models import StandInfo


def test_photo_must_be_linkedin_cdn():
    assert StandInfo(photo="https://media.licdn.com/dms/image/v2/x?e=1&t=y").photo.startswith("https://media.licdn.com/")
    assert StandInfo().photo == ""
    with pytest.raises(ValidationError):
        StandInfo(photo="https://evil.example/x.png")
    with pytest.raises(ValidationError):
        StandInfo(photo="javascript:alert(1)")


def test_only_stand_rows_carry_photo_and_title(monkeypatch):
    from app.contracts import Person
    from app.main import _attendee_rows
    from app.platform import events
    pic = "https://media.licdn.com/dms/image/v2/abc?e=1&t=x"
    rec = events.record(events.DEFAULT_EVENT.id).model_copy(update={
        "stands": ["s1"], "stand_info": {"s1": StandInfo(company="Karumi", photo=pic, title="CEO at Karumi")}})
    monkeypatch.setattr(events, "get", lambda slug: rec)
    monkeypatch.setattr(events, "stand_ids", lambda r: ["s1"])
    ppl = [Person(id="s1", display_name="J", headline="old", source="live"),
           Person(id="c1", display_name="A", headline="Student", source="live")]
    rows = {r["id"]: r for r in _attendee_rows(ppl, "x")}
    assert rows["s1"]["photo"] == pic and rows["s1"]["headline"] == "CEO at Karumi"
    assert "photo" not in rows["c1"] and rows["c1"]["headline"] == "Student"


from tests.test_admin_events import AUTH, admin, client, join  # noqa: E402,F401,F811  (fixture)

PIC = "https://media.licdn.com/dms/image/v2/abc?e=1&t=x"


def test_patch_saves_photo_and_title_and_keeps_them_on_partial_edits(admin):  # noqa: F811
    """Through HTTP: photo and title are stored; a later edit of company only (what the admin UI sends) keeps them."""
    a, c = join("ad-two", "Stand Person"), join("ad-two", "Candidate")
    r = client.patch("/admin/events/ad-two", headers=AUTH,
                     json={"stands": [a], "stand_info": {a: {"company": "Karumi", "photo": PIC, "title": " CEO \n at  Karumi "}}})
    assert r.status_code == 200, r.text
    rows = {x["id"]: x for x in client.get("/events/ad-two/attendees").json()}
    assert rows[a]["photo"] == PIC and rows[a]["headline"] == "CEO at Karumi"
    assert "photo" not in rows[c]
    client.patch("/admin/events/ad-two", headers=AUTH, json={"stand_info": {a: {"company": "Karumi AI", "in_nova": False}}})
    row = next(x for x in client.get("/events/ad-two/attendees").json() if x["id"] == a)
    assert row["company"] == "Karumi AI" and row["photo"] == PIC and row["headline"] == "CEO at Karumi"
    # no longer a stand: the entry is dropped, so marking them again later shows no stale photo
    client.patch("/admin/events/ad-two", headers=AUTH, json={"stands": []})
    client.patch("/admin/events/ad-two", headers=AUTH, json={"stands": [a]})
    row = next(x for x in client.get("/events/ad-two/attendees").json() if x["id"] == a)
    assert "photo" not in row


def test_patching_one_stand_keeps_the_others(admin):  # noqa: F811
    a, b = join("ad-two", "Stand A"), join("ad-two", "Stand B")
    client.patch("/admin/events/ad-two", headers=AUTH, json={"stands": [a, b]})
    client.patch("/admin/events/ad-two", headers=AUTH, json={"stand_info": {a: {"photo": PIC, "title": "CEO"}}})
    client.patch("/admin/events/ad-two", headers=AUTH, json={"stand_info": {b: {"company": "Nova"}}})
    rows = {x["id"]: x for x in client.get("/events/ad-two/attendees").json()}
    assert rows[a]["photo"] == PIC and rows[a]["headline"] == "CEO" and rows[b]["company"] == "Nova"
    client.patch("/admin/events/ad-two", headers=AUTH, json={"stands": [a, b]})        # stands only: info stays
    assert next(x for x in client.get("/events/ad-two/attendees").json() if x["id"] == a)["photo"] == PIC
    bad = client.patch("/admin/events/ad-two", headers=AUTH, json={"stands": [b], "stand_info": {a: {"title": "x"}}})
    assert bad.status_code == 422                                                       # new list applies first
    client.patch("/admin/events/ad-two", headers=AUTH, json={"stand_info": {a: {"photo": ""}}})
    assert "photo" not in next(x for x in client.get("/events/ad-two/attendees").json() if x["id"] == a)   # explicit clear


def test_photo_hosts_are_an_allowlist():
    from app.platform.models import StandInfo
    for ok in ("/partners/people/andrea-marino.webp", "https://media.licdn.com/dms/image/v2/x/0/1?e=1&v=beta&t=a_b-c", ""):
        assert StandInfo(photo=ok).photo == ok
    for bad in ("https://www.novatalent.com/about/team/x.webp", "/partners/people/../../admin", "/partners/people/%2e%2e/x",
                "https://media.licdn.com/../evil.png", "/partners/people/x\"onerror=1", "//evil.example/x.png", "/admin"):
        with pytest.raises(ValidationError):
            StandInfo(photo=bad)
