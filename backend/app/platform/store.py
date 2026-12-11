"""Part 4. In-memory store for v1. Swap for SQLite later without changing callers."""
from __future__ import annotations

from app.contracts import AgentCard, Conversation, MatchResult, Person
from app.platform.models import Intro


class Store:
    def __init__(self) -> None:
        self.people: dict[str, Person] = {}
        self.cards: dict[str, AgentCard] = {}
        self.conversations: dict[str, Conversation] = {}
        self.results: dict[str, list[MatchResult]] = {}
        self.intros: dict[str, Intro] = {}  # key: intro.id
        self.edit_tokens: dict[str, str] = {}  # profile id to the secret its owner got at sign-up


store = Store()
