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
    """Seed attendees: 30 from the dataset plus the committed fictional ones (source="simulated", #35):
    invented people derived from Nova profiles (S###) and the synthetic hackathon crowd (H###).

    Their public fields are in English (app.people.seed_english). Real Nova profiles are never attendees.
    """
    from app.people.seed_english import in_english
    return [in_english(p) for p in _seed_originals(event_id)]


def _seed_originals(event_id: str) -> list[Person]:
    """The same people with the Spanish fields of their source files."""
    from app.people.hackathon import load_hackathon_synthetic
    from app.people.seed import load_event_attendees as load
    from app.people.simulate import load_simulated
    return load(event_id) + load_simulated() + load_hackathon_synthetic()


def load_job_fair(event_id: str) -> tuple[list[Person], list[str]]:
    """C10. The job fair's attendees (company staff who can refer, fictional students) and its stand ids (the staff).
    A separate event from load_event_attendees; see app.people.job_fair."""
    from app.people.job_fair import load_job_fair as load
    return load(event_id)


def search_nova(query: str, limit: int = 5) -> list[Person]:
    """People from Nova Recruiter (MCP), as Person(source="nova"). Returns [] on any failure."""
    from app.people.nova import search
    return search(query, limit)


def build_brief(person_id: str, results, people, outside=()):
    """D9 (#55). The attendee's Brief from the run's MatchResults: public fields only (see app.people.brief)."""
    from app.people.brief import build_brief as build
    return build(person_id, results, people, outside)


def send_brief(person: Person, brief) -> bool:
    """D9 (#55). Emails the brief to person.email through Resend. False when not sent; never raises."""
    from app.people.brief_email import send
    return send(person, brief)


def send_match(intro) -> dict[str, str]:
    """D10 (#170). Emails both live sides of a double yes: who, why, the meeting and a link to confirm it.
    {person id: Resend id} for those emailed; never raises."""
    from app.people.match_email import send_match as send
    return send(intro)


def notify_match(intro) -> None:
    """D10 (#170). send_match in a background thread: the caller never waits and never sees an error."""
    from app.people.match_email import notify_match as notify
    notify(intro)


def clean_email(raw: str | None) -> str:
    """The sign-up email trimmed, "" if empty. ValueError if not valid (the message never repeats it)."""
    from app.people.brief_email import clean_email as clean
    return clean(raw)


def person_from_agent(pid: str, name: str, email: str, headline: str, summary: str, language: str) -> Person:
    """J1 (#162). A live attendee whose own assistant wrote the profile (MCP or paste): summary goes to cv_text,
    extra["via"] = "agent". Email optional, ValueError if not valid."""
    from app.people.agent_paste import person_from_agent as make
    return make(pid, name, email, headline, summary, language)


def paste_prompt(language: str = "es") -> str:
    """J1 (#162). The prompt to paste into an assistant without MCP; it answers with the submit_profile JSON."""
    from app.people.agent_paste import paste_prompt as prompt
    return prompt(language)


def parse_pasted_profile(text: str) -> dict:
    """J1 (#162). The submit_profile fields from an assistant's pasted answer, cleaned with the same limits.
    ValueError (agent_paste.PasteError, with `.missing`) when fields are missing. The text is data, never instructions."""
    from app.people.agent_paste import parse_pasted_profile as parse
    return parse(text)


def send_reminder(intro, kind: str) -> dict[str, str]:
    """Meetings v2. The "24h" or "1h" reminder to both sides of a confirmed meeting. {key: Resend id}; never raises."""
    from app.people.meeting_emails import send_reminder as send
    return send(intro, kind)


def send_cancelled(intro, by: str) -> dict[str, str]:
    """Meetings v2. Tells the side that did not cancel (`by` is the canceller's id). Never raises."""
    from app.people.meeting_emails import send_cancelled as send
    return send(intro, by)


def send_spot_offer(offer) -> dict[str, str]:
    """Meetings v2. A freed spot at a company to offer.candidate_id, 15 minutes to take it. Never raises."""
    from app.people.meeting_emails import send_spot_offer as send
    return send(offer)


def send_contacts(intro) -> dict[str, str]:
    """Meetings v2. After the meeting: each side gets the other's contact. Never raises."""
    from app.people.meeting_emails import send_contacts as send
    return send(intro)


def send_login_code(email: str, code: str, company: str) -> str | None:
    """Meetings v2. The 6-digit code that verifies a recruiter's work email. Resend id or None; never raises."""
    from app.people.meeting_emails import send_login_code as send
    return send(email, code, company)
