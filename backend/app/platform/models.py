"""Part 4. Platform models. Must not import store."""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel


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


class IntroError(Exception):
    def __init__(self, code: str, message: str, http_status: int) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.http_status = http_status
