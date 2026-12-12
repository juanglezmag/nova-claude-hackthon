"""Part 4. Offline stand-ins for Parts 1 to 3, frozen from the skeleton stubs (commit 3edb552) before the parts replace them.
Installed over the real functions by app.platform.parts.apply_mocks for every group listed in MOCK_PARTS: in tests and CI
(no API key), for the front's mock mode, and as the fallback when a real part is late or broken. No network, no LLM.
Differences from the stubs: converse plays 4 scripted turns (optional delay FAKE_TURN_DELAY_MS) and reports token counts,
judge returns 4 and 4 (a match under the current rule) so the double yes can be exercised."""
from __future__ import annotations

import os
import time
import uuid

from app.contracts import AgentCard, Candidate, Conversation, IntroResult, OnTurn, Person, Turn, Verdict
from app.platform import settings


def parse_cv(pdf_bytes: bytes) -> str:
    from io import BytesIO
    from pypdf import PdfReader
    return "\n".join((p.extract_text() or "") for p in PdfReader(BytesIO(pdf_bytes)).pages).strip()


def person_from_upload(person_id: str, name: str, cv_text: str, interests: list[str], offers: list[str]) -> Person:
    return Person(id=person_id, source="live", display_name=name, cv_text=cv_text, interests=interests, offers=offers)


def load_event_attendees(event_id: str) -> list[Person]:
    return [
        Person(id="R001", source="dataset", display_name="Ana", headline="Product manager, fintech", city="Madrid",
               cv_text="8 years in product at fintech startups.", interests=["Find a cofounder"], offers=["Mentoring in product"]),
        Person(id="R002", source="dataset", display_name="Luis", headline="Backend engineer", city="Madrid",
               cv_text="Python and data platforms.", interests=["Join an early startup"], offers=["Technical due diligence"]),
        Person(id="R003", source="dataset", display_name="Marta", headline="Recruiter, AI startups", city="Barcelona",
               cv_text="Hiring for AI teams.", interests=["Meet senior engineers"], offers=["Intros to hiring managers"]),
    ]


def search_nova(query: str, limit: int = 5) -> list[Person]:
    """Like the stub: nothing. FAKE_NOVA=1 adds one placeholder so the front can build the "outside the room" card.
    Never present the placeholder as a real Nova profile."""
    if os.getenv("FAKE_NOVA", "") != "1":
        return []
    return [Person(id="N001", source="nova", display_name="Nova placeholder (fake)", headline="Senior product, fintech", city="Madrid",
                   cv_text="Placeholder, not a Nova Recruiter profile.", interests=["Advisory roles"], offers=["Fintech product experience"],
                   extra={"fake": True, "why": ["Placeholder: shown outside the room, no agent"]})][:limit]


def build_card(person: Person) -> AgentCard:
    return AgentCard(person_id=person.id, summary=f"{person.display_name}, {person.headline}".strip(", "),
                     wants=person.interests, offers=person.offers, style=person.intro_style)


def converse(a: AgentCard, b: AgentCard, max_turns: int = 8, on_turn: OnTurn | None = None) -> Conversation:
    delay = settings.fake_turn_delay_s()
    script = [(a, f"Hi, I am looking for: {', '.join(a.wants) or 'new people'}."),
              (b, f"I can help with: {', '.join(b.offers) or 'not much yet'}. What are you building?"),
              (a, f"I offer: {', '.join(a.offers) or 'curiosity'}. Would a 15 minute coffee make sense?"),
              (b, "Yes, find me after the opening talk.")]
    turns = []
    for who, text in script[:max_turns]:
        if delay:
            time.sleep(delay)
        t = Turn(speaker=who.person_id, text=text)
        turns.append(t)
        if on_turn:
            on_turn(t)
    return Conversation(id=str(uuid.uuid4()), a_id=a.person_id, b_id=b.person_id, turns=turns, model="fake",
                        input_tokens=40 * len(turns), output_tokens=15 * len(turns))


def shortlist(me: AgentCard, pool: list[AgentCard], k: int = 5) -> list[Candidate]:
    return [Candidate(person_id=c.person_id, prefilter_score=0.5, why="fake") for c in pool if c.person_id != me.person_id][:k]


def judge(conv: Conversation, a: AgentCard, b: AgentCard) -> Verdict:
    return Verdict(a_id=a.person_id, b_id=b.person_id, value_for_a=4, value_for_b=4, dealbreaker_hit=False, outcome="yes",
                   evidence=[t.text for t in conv.turns[:1]], first_question="What are you working on now?", reasons=["fake"])


def intro_from_media(media: bytes, mime: str) -> IntroResult:
    return IntroResult(transcript="", style="")
