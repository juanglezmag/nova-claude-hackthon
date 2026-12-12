"""Part 4. Job fair: attendee rows carry the company of each stand, so the front can group a company's people."""
from app.contracts import Person
from app.main import _attendee_rows
from app.platform import events


def test_attendee_rows_carry_the_company_of_stands_only(monkeypatch):
    rec = events.record(events.DEFAULT_EVENT.id).model_copy(update={"stands": ["s1", "s2"]})
    monkeypatch.setattr(events, "get", lambda slug: rec)
    monkeypatch.setattr(events, "stand_ids", lambda r: ["s1", "s2"])
    ppl = [Person(id="s1", display_name="Laura", headline="Talent", source="live", extra={"company": " Lumen "}),
           Person(id="s2", display_name="Iker", source="live", extra={"company": ["x"]}),
           Person(id="c1", display_name="Ana", source="live", extra={"company": "Secret Co"})]
    rows = {r["id"]: r for r in _attendee_rows(ppl, "x")}
    assert rows["s1"]["company"] == "Lumen"
    assert "company" not in rows["s2"] and "company" not in rows["c1"]          # odd type; not a stand
