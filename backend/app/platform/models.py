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
    """Where and when two people who both said yes will meet. One side proposes, the other confirms."""
    at: datetime                 # timezone-aware
    place: str                   # free text: "Stand 12", "Coffee bar, ground floor"
    proposed_by: str
    status: Literal["proposed", "confirmed", "cancelled"]
    updated_at: datetime
    cancelled_by: str = ""                 # person id of the side that cancelled
    reminders_sent: list[str] = []         # "24h", "1h": each sent at most once
    contacts_sent: bool = False            # the after-meeting contact email went out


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
    meeting: Meeting | None = None   # only after a double yes
    prep: list[PrepAnswer] = []      # K1: the stand agent's answers, after a double yes
    prep_status: Literal["none", "pending", "done", "failed"] = "none"
    recruiter_email: str = ""    # PRIVATE: work email of the recruiter who answered or handled it; never in an API row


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
    email: str = ""              # PRIVATE: work email typed at sign-in; never in an API row


class SlotOffer(BaseModel):
    """A meeting spot a candidate freed at a company stand, offered to the next candidate on its waitlist for 15 minutes."""
    id: str                                # uuid4 hex
    slug: str                              # event
    company: str
    stand_id: str                          # the stand whose meeting was freed
    candidate_id: str                      # who is offered the spot
    at: datetime
    place: str                             # the freed slot
    status: Literal["open", "claimed", "declined", "expired"]
    created_at: datetime
    expires_at: datetime                   # created_at + 15 min
    freed_from: str                        # intro id that was cancelled
    skipped: list[str] = []                # candidate ids already offered this freed slot (the chain)


class IntroError(Exception):
    def __init__(self, code: str, message: str, http_status: int, limit: int | None = None) -> None:
        super().__init__(message)
        self.limit = limit           # cap_reached: how many requests that side can have waiting
        self.code = code
        self.message = message
        self.http_status = http_status
