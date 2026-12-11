"""Part 1. People data. Replace the stubs, keep the signatures."""
from __future__ import annotations

from app.contracts import Person


def parse_cv(pdf_bytes: bytes) -> str:
    """PDF bytes to plain text."""
    from io import BytesIO
    from pypdf import PdfReader
    return "\n".join((p.extract_text() or "") for p in PdfReader(BytesIO(pdf_bytes)).pages).strip()


def person_from_upload(person_id: str, name: str, cv_text: str, interests: list[str], offers: list[str]) -> Person:
    return Person(id=person_id, source="live", display_name=name, cv_text=cv_text, interests=interests, offers=offers)


def load_event_attendees(event_id: str) -> list[Person]:
    """Seed attendees for the event: about 30 from the dataset. STUB: returns 3 fixtures."""
    return [
        Person(id="R001", source="dataset", display_name="Ana", headline="Product manager, fintech", city="Madrid",
               cv_text="8 years in product at fintech startups.", interests=["Find a cofounder"], offers=["Mentoring in product"]),
        Person(id="R002", source="dataset", display_name="Luis", headline="Backend engineer", city="Madrid",
               cv_text="Python and data platforms.", interests=["Join an early startup"], offers=["Technical due diligence"]),
        Person(id="R003", source="dataset", display_name="Marta", headline="Recruiter, AI startups", city="Barcelona",
               cv_text="Hiring for AI teams.", interests=["Meet senior engineers"], offers=["Intros to hiring managers"]),
    ]


def search_nova(query: str, limit: int = 5) -> list[Person]:
    """People from Nova Recruiter (MCP), as Person(source="nova"). Returns [] on any failure."""
    from app.people.nova import search
    return search(query, limit)
