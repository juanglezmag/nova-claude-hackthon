"""Part 1. People data. Replace the stubs, keep the signatures."""
from __future__ import annotations

from app.contracts import Person


def parse_cv(pdf_bytes: bytes) -> str:
    """PDF bytes to plain text."""
    from io import BytesIO
    from pypdf import PdfReader
    from pypdf.errors import PyPdfError
    try:
        pages = PdfReader(BytesIO(pdf_bytes)).pages
        return "\n".join((p.extract_text() or "") for p in pages).strip()
    except PyPdfError:
        return ""


def person_from_upload(person_id: str, name: str, cv_text: str, interests: list[str], offers: list[str]) -> Person:
    return Person(id=person_id, source="live", display_name=name, cv_text=cv_text, interests=interests, offers=offers)


def load_event_attendees(event_id: str) -> list[Person]:
    """Seed attendees: 30 from the dataset plus the committed fictional ones (source="simulated").

    Real Nova profiles are never attendees; simulated ones are invented people derived from them (#35).
    """
    from app.people.seed import load_event_attendees as load
    from app.people.simulate import load_simulated
    return load(event_id) + load_simulated()


def search_nova(query: str, limit: int = 5) -> list[Person]:
    """People from Nova Recruiter (MCP), as Person(source="nova"). Returns [] on any failure."""
    from app.people.nova import search
    return search(query, limit)
