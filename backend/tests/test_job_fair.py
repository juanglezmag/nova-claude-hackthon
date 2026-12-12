"""Part 1. C10: the job fair seed (companies, staff who can refer, students) and the referral line in brief and email.
No network: the students are the committed file; Claude is never called."""
import json
from datetime import datetime, timezone

import pytest

from app.contracts import MatchResult, Person, Verdict
from app.matching import shortlisting
from app.people import brief_email, job_fair, match_email
from app.people.brief import build_brief
from app.platform.models import Intro, Meeting
from app.platform.paths import JSON_DIR
from app.platform.store import store


@pytest.fixture(autouse=True)
def fresh_store(monkeypatch):
    for name in ("people", "results", "intros", "edit_tokens", "cards"):
        monkeypatch.setattr(store, name, {})


@pytest.fixture(scope="module")
def fair():
    return job_fair.load_job_fair(job_fair.EVENT_SLUG)


def _staff(people):
    return [p for p in people if p.extra.get("role") == "staff"]


def test_six_to_eight_varied_companies_each_with_two_current_employees():
    history = json.loads((JSON_DIR / "historial_laboral.json").read_text(encoding="utf-8"))
    now_at = job_fair.current_jobs(history)
    cos = job_fair.companies()
    assert 6 <= len(cos) <= 8 and len({c.area for c in cos}) >= 4
    for c in cos:
        assert sum(j["empresa_id"] == c.id for j in now_at.values()) >= 2, c.id


def test_current_job_is_the_last_entry_without_an_end():
    history = [{"persona_id": "R1", "orden": 1, "empresa_id": "E1", "fin": ""},
               {"persona_id": "R1", "orden": 2, "empresa_id": "E2", "fin": "2024-01"},
               {"persona_id": "R2", "orden": 1, "empresa_id": "E3", "fin": "2020-01"},
               {"persona_id": "R2", "orden": 2, "empresa_id": "E4", "fin": ""}]
    assert {pid: j["empresa_id"] for pid, j in job_fair.current_jobs(history).items()} == {"R2": "E4"}


def test_staff_work_there_now_can_refer_and_come_from_different_departments(fair):
    people, stands = fair
    staff = _staff(people)
    history = json.loads((JSON_DIR / "historial_laboral.json").read_text(encoding="utf-8"))
    now_at = job_fair.current_jobs(history)
    assert stands == [p.id for p in staff]
    for c in job_fair.companies():
        mine = [p for p in staff if p.extra["company_id"] == c.id]
        assert 2 <= len(mine) <= 3, c.id
        assert len({p.extra["department"] for p in mine}) == len(mine)            # one per department
        assert any(p.extra["department"] == job_fair.HR for p in mine)
    for p in staff:
        x = p.extra
        assert x["can_refer"] is True and x["employer_ids"] == [x["company_id"]] and x["company_name"] and p.offers
        if p.source == "dataset":                                               # a real kit person, working there now
            assert now_at[x["dataset_id"]]["empresa_id"] == x["company_id"]


def test_two_colleagues_are_excluded_by_shortlisting_employer_ids(fair):
    people, _ = fair
    store.people.update({p.id: p for p in people})
    a, b = [p for p in _staff(people) if p.extra["company_id"] == "E010"][:2]
    other = next(p for p in _staff(people) if p.extra["company_id"] != "E010")
    student = next(p for p in people if p.extra.get("role") == "candidate")
    assert shortlisting.hard_excluded(a.id, b.id)
    assert not shortlisting.hard_excluded(a.id, other.id)
    assert not shortlisting.hard_excluded(student.id, a.id)


def test_students_are_fictional_and_look_for_a_first_job(fair):
    people, stands = fair
    students = [p for p in people if p.extra.get("role") == "candidate"]
    assert 15 <= len(students) <= 25 and not set(stands) & {p.id for p in students}
    kit = job_fair.dataset_names()
    invented_staff = {job_fair._norm(p.display_name) for p in _staff(people) if p.source == "simulated"}
    for p in students:
        assert p.source == "simulated" and p.extra["source"] == "simulated"
        assert job_fair._norm(p.display_name) not in kit | invented_staff
        assert "employer_ids" not in p.extra and not p.extra.get("can_refer")
    assert not invented_staff & kit                                              # the invented HR names too
    assert len({p.id for p in people}) == len(people)


def test_mock_students_are_deterministic(monkeypatch):
    monkeypatch.setenv("MOCK_LLM", "1")
    a, b = job_fair.generate_students(5), job_fair.generate_students(5)
    assert [p.model_dump() for p in a] == [p.model_dump() for p in b] and len(a) == 5
    assert all(p.extra["role"] == "candidate" for p in a)


def test_summary_has_no_names_or_cv(fair):
    people, _ = fair
    text = job_fair.summary()
    assert "Banco Meridia" in text and "students" in text
    for p in people:
        assert p.display_name not in text


# ---------- the referral line ----------

def _match(a: str, b: str, score: int = 80) -> MatchResult:
    v = Verdict(a_id=a, b_id=b, value_for_a=4, value_for_b=4, dealbreaker_hit=False, evidence=[],
                first_question="¿Qué buscáis en un junior?", reasons=["Buscan perfiles de datos junior."])
    return MatchResult(a_id=a, b_id=b, is_match=True, score=score, conversation_id="c1", verdict=v)


def _pair():
    student = Person(id="JS01", source="simulated", display_name="Lucía Prueba", headline="Máster en datos",
                     extra={"role": "candidate"})
    staff = Person(id="JF-R010", source="dataset", display_name="Pablo Ejemplo", headline="Analista en Nubeca",
                   extra={"role": "staff", "can_refer": True, "company_name": "Nubeca", "company_id": "E001"})
    peer = Person(id="JS02", source="simulated", display_name="Otro Estudiante", headline="Grado")
    return student, staff, peer


def test_brief_item_says_who_can_refer_and_the_stand_meeting():
    student, staff, peer = _pair()
    brief = build_brief("JS01", [_match("JS01", "JF-R010"), _match("JS01", "JS02", 60)], [student, staff, peer])
    assert brief.items[0].refer == "Puede recomendarte internamente en Nubeca" and brief.items[1].refer == ""
    meeting = Meeting(at=datetime(2026, 12, 13, 10, 30, tzinfo=timezone.utc), place="Stand Nubeca",
                      proposed_by="JF-R010", status="confirmed", updated_at=datetime.now(timezone.utc))
    intro = Intro(id="i1", match_id="m1", a_id="JS01", b_id="JF-R010", score=80, first_question="", from_id="JS01", to_id="JF-R010", status="accepted", meeting=meeting,
                  created_at=datetime.now(timezone.utc))
    _, html, text = brief_email.render(brief, student, intros=[intro])
    assert "Puede recomendarte internamente en Nubeca" in text and "Puede recomendarte internamente en Nubeca" in html
    assert "Reunión en su stand: Stand Nubeca, dom 13/12, 11:30" in text
    assert text.count("Puede recomendarte") == 1                                 # not on the other student


def test_match_email_names_the_stand():
    student, staff, _ = _pair()
    meeting = {"at": "2026-12-13T11:30:00+01:00", "place": "Stand Nubeca", "status": "confirmed"}
    _, html, text = match_email.render_match(student, staff, _match("JS01", "JF-R010"), meeting)
    assert "Puede recomendarte internamente en Nubeca" in text and "Reunión en su stand (confirmada): Stand Nubeca" in text
    _, _, plain = match_email.render_match(staff, student, _match("JF-R010", "JS01"), meeting)
    assert "recomendarte" not in plain and "Quedada confirmada" in plain
