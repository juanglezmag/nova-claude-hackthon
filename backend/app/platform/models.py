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


# the meeting places' names before they were in English -> now
_OLD_PLACES = {
    "Bar tras el evento": "Bar after the event",
    "Mesa 1, zona central": "Table 1, central area",
    "Mesa 2, zona central": "Table 2, central area",
    "Mesa 3, junto al escenario": "Table 3, next to the stage",
    "Mesa 4, junto al escenario": "Table 4, next to the stage",
    "Barra del café": "Coffee bar",
    "Zona de sofás, junto a la entrada": "Sofa area, next to the entrance",
    "Terraza": "Terrace",
}


class Meeting(BaseModel):
    """Where and when two people who both said yes will meet. One side proposes, the other confirms or says it cannot.
    C10 (#297): after a run the agents book it themselves (by_agents); `proposed_by` is the person whose run booked it."""
    at: datetime                 # timezone-aware
    place: str                   # free text: "Stand 12", "Coffee bar, ground floor"
    proposed_by: str
    status: Literal["proposed", "confirmed", "cancelled"]   # cancelled: one side said it cannot; the slot is free again
    updated_at: datetime
    by_agents: bool = False      # booked by the agents at the end of a run, not typed by a person
    cancelled_by: str = ""       # meetings v2: person id of the side that cancelled
    reminders_sent: list[str] = []   # meetings v2: "24h" and "1h", each sent at most once
    contacts_sent: bool = False  # meetings v2: the after-meeting contact email went out

    @field_validator("place")
    @classmethod
    def _english_place(cls, v: str) -> str:
        """BEER4 (#337), D9 (#322): meetings saved while the places had Spanish names read like the new ones
        (intros.BAR, people.meeting.DEFAULT_SPOTS), so an old and a new booking of the same table still clash."""
        return _OLD_PLACES.get(v, v)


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
    # Company route (#214): the candidate talked to a company's hiring agent (`routed_from`), which passed them to one
    # of its team agents; this intro and its meeting are with that team agent (to_id). Empty: no routing.
    routed_from: str = ""
    route_reason: str = Field(default="", max_length=300)   # short and clean (<=120 written): the judge's public reason
    match_email_sent: bool = False   # #309 review: the match email goes out once per intro, whatever re-books it
    yes_signalled: bool = False      # the double yes was announced (room screen, Karumi prep) once for this intro
    recruiter_email: str = ""        # PRIVATE (meetings v2): the VERIFIED work email of the recruiter who handled it; never in a row
    # BEER (#337): "beer" is a Cheers between two people, to meet at the bar after the event. Never a match: it stays out
    # of the match metrics, the room screen and company_counts (is_double_yes), and professional booking never sees it.
    kind: Literal["intro", "beer"] = "intro"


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
    email: str = ""              # PRIVATE: work email typed at sign-in; only copied to an intro once verified
    email_verified: bool = False
    email_code_hash: str = ""    # sha256 of the 6-digit code (salted with the session id); never the code
    email_code_expires: datetime | None = None
    email_code_tries: int = 0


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


def is_double_yes(i: "Intro") -> bool:
    """Both people said yes. A meeting the agents booked counts once a person confirmed it (C10): until then only the
    agents agreed. Shared by the admin counts and the room screen, so the two never disagree. A beer is never one (#337)."""
    m = i.meeting
    return i.kind == "intro" and i.status == "accepted" and not (m is not None and m.by_agents and m.status != "confirmed")


class Highlight(BaseModel):
    """BEER1 (#337): one fun line about a conversation between two people. Only from the conversation text and public
    card fields, scrubbed; never private_goal, ask, dealbreakers or contact details."""
    kind: Literal["funny", "common", "curious"]
    text: str = Field(max_length=120)
    lang: str = ""                # what it was written in; "": saved when they were in Spanish, made again on open


class BeerCard(BaseModel):
    """BEER2 (#337): one person-to-person conversation as its participant sees it in the 🍺 tab."""
    conversation_id: str
    person_id: str                # the other person
    display_name: str
    headline: str
    matched: bool
    highlights: list[Highlight]   # 3 to 5 (fewer only if the model gave fewer clean ones)
    cheers: Literal["none", "sent", "received", "accepted", "declined"]
    meeting: Meeting | None       # at the bar, once both said yes
    intro_id: str | None = None   # added to the fixed shape: the id the intro accept and decline routes take
    interests: list[str] = []     # BEER5 (#352): the other person's public card interests (hobbies), chips on the card
