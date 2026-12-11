"""Part 4. In-memory store for v1. Swap for SQLite later without changing callers."""
from __future__ import annotations

from app.contracts import AgentCard, Brief, Conversation, MatchResult, Person

MAX_PENDING_REQUESTS = 4  # nobody receives more than 4 pending requests (double yes)


class Store:
    def __init__(self) -> None:
        self.people: dict[str, Person] = {}
        self.cards: dict[str, AgentCard] = {}
        self.conversations: dict[str, Conversation] = {}
        self.results: dict[str, list[MatchResult]] = {}   # by the person who ran
        self.matches: dict[str, MatchResult] = {}         # by match id, same objects as in results
        self.briefs: dict[str, Brief] = {}

    def pending_requests_for(self, person_id: str) -> int:
        return sum(1 for m in self.matches.values() if m.status == "requested" and m.b_id == person_id)

    def delete_person(self, person_id: str) -> None:
        """Remove a person and everything that mentions them."""
        self.people.pop(person_id, None)
        self.cards.pop(person_id, None)
        self.briefs.pop(person_id, None)
        self.results.pop(person_id, None)
        gone = {cid for cid, c in self.conversations.items() if person_id in (c.a_id, c.b_id)}
        for cid in gone:
            del self.conversations[cid]
        self.matches = {mid: m for mid, m in self.matches.items() if person_id not in (m.a_id, m.b_id)}
        for pid, rs in self.results.items():
            self.results[pid] = [m for m in rs if person_id not in (m.a_id, m.b_id)]
        for brief in self.briefs.values():
            brief.items = [i for i in brief.items if i.person_id != person_id]


store = Store()
