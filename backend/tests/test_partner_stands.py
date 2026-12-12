"""Part 4. Partners at the fair: the organiser sets each stand person's company and Nova network; rows carry kind and in_nova."""
from app.contracts import Person
from app.main import _attendee_rows
from app.platform import events, roles
from app.platform.models import StandInfo
from tests.test_admin_events import AUTH, admin, client, join  # noqa: F401  (fixture)


def test_kind_from_extra_or_headline():
    assert roles.kind("Talent Acquisition Lead at Nova") == "hr"
    assert roles.kind("Computer Science student, UC3M") == "student"
    assert roles.kind("Senior backend engineer") == "engineering"
    assert roles.kind("Co-founder at a fintech") == "founder"
    assert roles.kind("Something else entirely") == ""
    assert roles.kind("Engineer", {"kind": "Design"}) == "design"        # the dataset wins when it is a known kind
    assert roles.kind("Engineer", {"kind": "astronaut"}) == "engineering"


def test_rows_use_the_organiser_company_and_nova(monkeypatch):
    rec = events.record(events.DEFAULT_EVENT.id).model_copy(update={
        "stands": ["s1", "s2"], "stand_info": {"s1": StandInfo(company="Nova", in_nova=True)}})
    monkeypatch.setattr(events, "get", lambda slug: rec)
    monkeypatch.setattr(events, "stand_ids", lambda r: ["s1", "s2"])
    ppl = [Person(id="s1", display_name="Marta", headline="Talent partner", source="live", extra={"company": "Old"}),
           Person(id="s2", display_name="Iker", headline="Engineer", source="live", extra={"company": "Karumi"}),
           Person(id="c1", display_name="Ana", headline="Data student", source="live", extra={"in_nova": True})]
    rows = {r["id"]: r for r in _attendee_rows(ppl, "x")}
    assert rows["s1"]["company"] == "Nova" and rows["s1"]["in_nova"] is True and rows["s1"]["kind"] == "hr"
    assert rows["s2"]["company"] == "Karumi" and "in_nova" not in rows["s2"]
    # a candidate's Nova network would hint they are job hunting: never on the public list (#249)
    assert "in_nova" not in rows["c1"] and rows["c1"]["kind"] == "student" and "company" not in rows["c1"]


def test_admin_sets_stand_info_for_stands_only(admin):  # noqa: F811
    a, b = join("ad-one", "Stand Person"), join("ad-one", "Candidate")
    r = client.patch("/admin/events/ad-one", headers=AUTH, json={"stands": [a], "stand_info": {a: {"company": " Karumi ", "in_nova": True}}})
    assert r.status_code == 200, r.text
    st = client.get("/admin/events/ad-one/stands", headers=AUTH).json()
    assert st[0]["company"] == "Karumi" and st[0]["in_nova"] is True
    bad = client.patch("/admin/events/ad-one", headers=AUTH, json={"stand_info": {b: {"company": "X"}}})
    assert bad.status_code == 422 and bad.json()["detail"]["code"] == "not_a_stand"
    row = next(x for x in client.get("/events/ad-one/attendees").json() if x["id"] == a)
    assert row["company"] == "Karumi" and row["in_nova"] is True
