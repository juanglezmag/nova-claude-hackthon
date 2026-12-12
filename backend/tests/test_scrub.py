"""C6: no Nova scores or contact details in public text. No network."""
import pytest

from app.people import hackathon, nova, simulate
from app.people.scrub import scrub_contact


@pytest.mark.parametrize("text", [
    "Engineer, ana.lopez@example.com",
    "Engineer, ana.lopez+x@mail.example.co.uk",
    "Engineer +34 612 345 678",
    "Engineer 612345678",
    "Engineer 612-34-56-78",
    "Engineer +1 (415) 555-0100",
    "Engineer https://example.com/in/ana",
    "Engineer www.example.com/ana",
    "Engineer linkedin.com/in/ana-lopez",
])
def test_contact_details_are_removed(text):
    assert scrub_contact(text) == "Engineer"


def test_normal_text_is_untouched():
    for t in ("Product Manager at B*** Payments, 11 years of experience", "E*** O.", "2019 a 2021, 92 equipos", ""):
        assert scrub_contact(t) == t
    assert scrub_contact(None) == ""


def test_multiline_keeps_lines():
    assert scrub_contact("Line one\nmail: a@b.com\nLine three") == "Line one\nmail\nLine three"


def row(**kw):
    base = {"profileId": "anon-aaaabbbbcccc1111", "fullName": "E*** O.", "title": "Engineer",
            "headline": "Engineer, write me at eo@example.com or +34 612 345 678 https://x.io/eo",
            "latestExperience": {"title": "Engineer", "company": "Acme"}, "matchPercentage": 92,
            "totalYearsOfExperience": 5, "location": "Madrid"}
    return {**base, **kw}


def test_nova_why_has_no_percentage_and_score_is_internal():
    p = nova.to_person(row())
    assert "%" not in p.extra["why"] and "match" not in p.extra["why"]
    assert p.extra["why"] == "Engineer at Acme, 5 years of experience"
    assert p.extra["nova_match"] == 92 and "match_percentage" not in p.extra


def test_nova_public_text_is_scrubbed_and_name_stays_masked():
    p = nova.to_person(row(latestExperience={"title": "Engineer", "company": "Acme eo@example.com"}))
    assert p.display_name == "E*** O."
    for text in (p.headline, p.cv_text, p.extra["why"]):
        assert "@" not in text and "612" not in text and "http" not in text
    assert p.headline == "Engineer, write me at or"


def test_nova_contact_in_name_is_scrubbed():
    assert nova.to_person(row(fullName="eo@example.com")).display_name == "Nova profile"


def test_synthetic_attendees_are_scrubbed():
    p = hackathon.to_person({
        "id": "H001", "name": "Ana Ruiz", "role": "CTO", "industry": "fintech",
        "bio": "Escribeme a ana@example.com o al 612 345 678, www.ana.dev", "skills": ["python"],
    })
    assert p.display_name == "Ana Ruiz"
    assert "@" not in p.cv_text and "612" not in p.cv_text and "www" not in p.cv_text
    assert "python" in p.cv_text


def test_simulated_attendees_are_scrubbed():
    sim = simulate.SimulatedProfile(
        display_name="Marta Gil", headline="Founder, marta@example.com", cv_text="Ver https://marta.io y llamar al +34 600 111 222",
        interests=["x"], offers=["y"], seniority="senior", sector="fintech", trayectoria="t",
    )
    p = simulate.to_person(sim, 1)
    assert p.headline == "Founder"
    assert "http" not in p.cv_text and "600" not in p.cv_text
