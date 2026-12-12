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
