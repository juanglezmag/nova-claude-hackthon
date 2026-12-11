"""Shared contract between the four backend parts. Change it only after telling the whole team.

Owners:
  people/    Part 1  People data: CV, interests, dataset seed, Nova MCP
  agents/    Part 2  Agents: agent card and agent-to-agent conversation
  matching/  Part 3  Matching: shortlist, classifier, match or no match
  interview/ Part 3  Video or audio interview that enriches the profile
  platform/  Part 4  Platform: API, store, pipeline, deploy
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Callable, Literal

from pydantic import BaseModel, Field

Source = Literal["dataset", "nova", "live"]
MatchStatus = Literal["proposed", "requested", "accepted", "declined"]
Outcome = Literal["yes", "yes_if", "no"]     # how a conversation ends: yes / yes, if... / no


def now() -> datetime:
    return datetime.now(timezone.utc)


class Event(BaseModel):
    id: str
    name: str
    city: str
    starts: str
    ends: str
    theme: str


# The only event in v1. Everything is scoped to it.
DEFAULT_EVENT = Event(
    id="nova-claude-hackathon",
    name="Claude Community x Nova Hackathon: Reinventing Networking",
    city="Madrid",
    starts="2026-12-11T18:00:00+01:00",
    ends="2026-12-13T18:00:00+01:00",
    theme="AI solutions that help people connect professionally",
)


class Person(BaseModel):
    """Raw person data. Produced by Part 1, from any source."""
    id: str
    source: Source
    display_name: str
    headline: str = ""
    city: str = ""
    cv_text: str = ""               # free text: CV, career summary or Nova profile
    interests: list[str] = []       # what they want from the event
    offers: list[str] = []          # what they can give
    extra: dict = {}                # anything source-specific (seniority, dataset answers...)
    intro_transcript: str = ""      # from the video or audio interview (interview/)
    intro_style: str = ""           # how they talk, from the interview
    consent_at: datetime | None = None  # set when a live attendee accepts the terms on sign-up
    email: str = ""                 # live attendees only; the brief is sent here. Private: never log or expose it


class AgentCard(BaseModel):
    """The persona an agent plays. Produced by Part 2 from a Person."""
    person_id: str
    summary: str                    # who I am, 2 or 3 sentences
    wants: list[str]                # what I am looking for at this event
    offers: list[str]               # what I can give
    style: str = ""                 # how I talk
    private_goal: str = ""          # never shown to the other agent
    dealbreakers: list[str] = []    # never shown to the other agent


class Turn(BaseModel):
    speaker: str                    # person_id
    text: str


class Conversation(BaseModel):
    id: str
    a_id: str
    b_id: str
    turns: list[Turn]
    model: str = ""
    input_tokens: int = 0
    output_tokens: int = 0


class IntroResult(BaseModel):
    """Output of the interview. Produced by Part 3 (interview/)."""
    transcript: str
    style: str = ""
    highlights: list[str] = []


class Candidate(BaseModel):
    """Pre-filter result. Produced by Part 3."""
    person_id: str
    prefilter_score: float = Field(ge=0, le=1)
    why: str


class Verdict(BaseModel):
    """Judge output on one conversation. Produced by Part 3."""
    a_id: str
    b_id: str
    value_for_a: int = Field(ge=0, le=5)
    value_for_b: int = Field(ge=0, le=5)
    dealbreaker_hit: bool
    evidence: list[str]             # quotes from the conversation
    first_question: str             # what A should ask B when they meet
    reasons: list[str]
    outcome: Outcome = "no"         # negotiated result of the conversation


class MatchResult(BaseModel):
    """Final decision, made in code by Part 3 from a Verdict. Also the unit of the double yes."""
    id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    a_id: str
    b_id: str
    is_match: bool
    score: int = Field(ge=0, le=100)
    verdict: Verdict
    conversation_id: str
    status: MatchStatus = "proposed"


class BriefItem(BaseModel):
    """One person worth meeting, as shown on the phone."""
    person_id: str
    display_name: str
    headline: str = ""
    score: int = Field(ge=0, le=100)
    why: list[str]
    first_question: str
    conversation_id: str
    is_match: bool


class OutsideItem(BaseModel):
    """Someone outside the room worth inviting (from Nova Recruiter). No agent, conversation or score."""
    person_id: str
    display_name: str
    headline: str = ""
    why: str = ""
    source: Literal["nova"] = "nova"


class Brief(BaseModel):
    """Top 3 to 5 by score for one person. Low scores are included too (not filtered by is_match)."""
    person_id: str
    items: list[BriefItem]
    outside: list[OutsideItem] = []


class RunEvent(BaseModel):
    """What the pipeline streams to the front (Part 4)."""
    type: Literal["shortlist", "turn", "verdict", "result", "brief", "done", "error"]
    data: dict
    at: datetime = Field(default_factory=now)


OnTurn = Callable[[Turn], None]
