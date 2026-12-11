"""Part 4. In-memory store for v1. Swap for SQLite later without changing callers."""
from __future__ import annotations

from app.contracts import AgentCard, Conversation, MatchResult, Person


class Store:
    def __init__(self) -> None:
        self.people: dict[str, Person] = {}
        self.cards: dict[str, AgentCard] = {}
        self.conversations: dict[str, Conversation] = {}
        self.results: dict[str, list[MatchResult]] = {}


store = Store()
