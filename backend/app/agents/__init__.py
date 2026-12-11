"""Part 2. Agents. Replace the stubs, keep the signatures."""
from __future__ import annotations

from app.contracts import AgentCard, Conversation, OnTurn, Person


def build_card(person: Person) -> AgentCard:
    """Person to agent persona. STUB: copies fields; the real one calls Claude."""
    return AgentCard(person_id=person.id, summary=f"{person.display_name}, {person.headline}".strip(", "),
                     wants=person.interests, offers=person.offers)


def converse(a: AgentCard, b: AgentCard, max_turns: int = 8, on_turn: OnTurn | None = None) -> Conversation:
    """Two agents talk. Call on_turn for every turn so the front can stream it. Real loop in app.agents.conversation."""
    from app.agents.conversation import converse as run
    return run(a, b, max_turns=max_turns, on_turn=on_turn)
