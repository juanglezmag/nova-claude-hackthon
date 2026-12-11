"""Part 2. Agents. Replace the stubs, keep the signatures."""
from __future__ import annotations

import uuid

from app.contracts import AgentCard, Conversation, OnTurn, Person, Turn


def build_card(person: Person) -> AgentCard:
    """Person to agent persona. STUB: copies fields; the real one calls Claude."""
    return AgentCard(person_id=person.id, summary=f"{person.display_name}, {person.headline}".strip(", "),
                     wants=person.interests, offers=person.offers)


def converse(a: AgentCard, b: AgentCard, max_turns: int = 8, on_turn: OnTurn | None = None) -> Conversation:
    """Two agents talk. Call on_turn for every turn so the front can stream it. STUB: scripted."""
    turns = [Turn(speaker=a.person_id, text=f"Hi, I am looking for: {', '.join(a.wants) or 'new people'}."),
             Turn(speaker=b.person_id, text=f"I can help with: {', '.join(b.offers) or 'not much yet'}.")]
    for t in turns:
        if on_turn:
            on_turn(t)
    return Conversation(id=str(uuid.uuid4()), a_id=a.person_id, b_id=b.person_id, turns=turns[:max_turns], model="stub")
