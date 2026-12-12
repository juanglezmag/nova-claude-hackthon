"""Part 4. Platform models. Must not import store."""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.contracts import Event


class StandInfo(BaseModel):
    """What the organiser says about one person at a stand: the company they staff, and whether they are in Nova's network."""
    company: str = Field(default="", max_length=80)
    in_nova: bool = False
    # Public photo of a stand person, set by the organiser with the company's permission. LinkedIn's CDN only.
    photo: str = Field(default="", max_length=2000, pattern=r"^((https://media\.licdn\.com/|/partners/people/)[A-Za-z0-9._~/?&=+-]*)?$")
    title: str = Field(default="", max_length=160)   # their job title as shown at the stand
    # Company route (#214): the organiser says which agent fronts the company ("hiring") and which are its teams ("team").
    # Only this decides it, never the agent's own text. Empty: no role, the stand fronts its company as before.
    role: Literal["", "hiring", "team"] = ""

    @field_validator("photo")
    @classmethod
    def _no_dot_dot(cls, v: str) -> str:
        if ".." in v:                     # the browser would resolve it out of the allowed prefix
            raise ValueError("photo path may not contain ..")
        return v


class EventRecord(BaseModel):
    """An event the platform runs. Wraps the contract's Event (unchanged); `event.id` is the slug in URLs."""
    event: Event
    kind: Literal["default", "test", "demo"] = "demo"
    join_open: bool = True       # false: POST /events/{slug}/profiles answers 403
    seeded: bool = True          # true: the fictional seed attendees are in this event
    stands: list[str] | None = None  # person ids marked as stands (a company that recruits); None: the default suggestion
    stand_info: dict[str, StandInfo] = {}  # person id to company and Nova network, set by the organiser
    created_at: datetime


class Meeting(BaseModel):
    """One side requests a slot. Only the other side can confirm it."""
    at: datetime                 # timezone-aware
    place: str                   # free text: "Stand 12", "Coffee bar, ground floor"
    proposed_by: str
    status: Literal["proposed", "confirmed", "cancelled"]   # cancelled: one side said it cannot; the slot is free again
    updated_at: datetime
    agreed: bool = False         # explicit confirmation of this slot, never inferred from an automatic legacy booking
    by_agents: bool = False      # booked by the agents at the end of a run, not typed by a person


class PrepAnswer(BaseModel):
    """K1: what the stand's own agent (Karumi) answered before the meeting. Third-party text, shown quoted."""
    question: str
    answer: str
    source: str
    at: datetime


class Intro(BaseModel):
    id: str                      # opaque (uuid4 hex); used by accept and decline
    match_id: str                # conversation_id of the match it was requested from
    a_id: str                    # copy of the match at request time
    b_id: str
    score: int
    first_question: str          # what a_id should ask b_id
    from_id: str
    to_id: str
    status: Literal["requested", "accepted", "declined"]
    created_at: datetime
    decided_at: datetime | None = None
    answered_by: str = ""        # the recruiter who answered for a stand, as they typed their name; "" otherwise
    meeting: Meeting | None = None   # a proposal is not yet a double yes
    prep: list[PrepAnswer] = []      # K1: the stand agent's answers, after a double yes
    prep_status: Literal["none", "pending", "done", "failed"] = "none"
    # Company route (#214): the candidate talked to a company's hiring agent (`routed_from`), which passed them to one
    # of its team agents; this intro and its meeting are with that team agent (to_id). Empty: no routing.
    routed_from: str = ""
    route_reason: str = Field(default="", max_length=300)   # short and clean (<=120 written): the judge's public reason
    simulated: bool = False       # never a real introduction, even if an offline agent replies
    match_email_sent: bool = False   # #309 review: the match email goes out once per intro, whatever re-books it
    yes_signalled: bool = False      # the double yes was announced (room screen, Karumi prep) once for this intro


class RecruiterCode(BaseModel):
    """One company's access code at one event. The table key is the hash of the code; the code itself is never stored."""
    slug: str
    company: str
    created_at: datetime


class RecruiterSession(BaseModel):
    """One person signed in with a company code. Good only while the code it came from exists."""
    code_id: str                 # key in store.recruiter_codes
    name: str                    # what they typed: for the team and the candidate, not proof of who they are
    created_at: datetime


class IntroError(Exception):
    def __init__(self, code: str, message: str, http_status: int, limit: int | None = None) -> None:
        super().__init__(message)
        self.limit = limit           # cap_reached: how many requests that side can have waiting
        self.code = code
        self.message = message
        self.http_status = http_status


def simulated(i: Intro) -> bool:
    """An old automatic confirmation has no evidence of a human agreeing to that slot."""
    m = i.meeting
    return i.simulated or bool(m and m.by_agents and m.status == "confirmed" and not m.agreed)


def is_double_yes(i: Intro) -> bool:
    """Count accepted introductions and mutually confirmed slots, never proposals or simulations."""
    return i.status == "accepted" and not simulated(i) and (i.meeting is None or i.meeting.status == "confirmed")


def can_share(i: Intro) -> bool:
    return i.meeting is not None and is_double_yes(i)
