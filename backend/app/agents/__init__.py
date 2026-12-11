"""Part 2. Agents. Replace the stubs, keep the signatures."""
from __future__ import annotations

import uuid

from app.contracts import AgentCard, Conversation, OnTurn, Person, Turn


def build_card(person: Person) -> AgentCard:
    """Person to agent persona. Delegates to Part 1's build_agent_card (Claude) when it exists, else builds it in code.
    Nova profiles never get an agent (ValueError). Fills card.ask from Person.extra["ask"] when the field exists."""
    from app.agents.ask import ask_items, clean_items

    try:
        from app.people.agent_card import build_agent_card
    except ImportError:
        build_agent_card = None
    if build_agent_card is not None:
        card = build_agent_card(person)     # raises NovaPersonError (a ValueError) for source="nova"
    else:
        if person.source == "nova":
            raise ValueError("Nova profiles never get an agent; only attendees do.")
        card = AgentCard(person_id=person.id, summary=", ".join(x for x in (person.display_name, person.headline) if x),
                         wants=list(person.interests), offers=list(person.offers), style=person.intro_style)
    if "ask" not in AgentCard.model_fields:
        return card
    ask = clean_items([*(card.ask or []), *ask_items(person, card.private_goal)], card.private_goal)
    return card.model_copy(update={"ask": ask})


def converse(a: AgentCard, b: AgentCard, max_turns: int = 8, on_turn: OnTurn | None = None) -> Conversation:
    """Two agents talk. Call on_turn for every turn so the front can stream it. STUB: scripted."""
    turns = [Turn(speaker=a.person_id, text=f"Hi, I am looking for: {', '.join(a.wants) or 'new people'}."),
             Turn(speaker=b.person_id, text=f"I can help with: {', '.join(b.offers) or 'not much yet'}.")]
    for t in turns:
        if on_turn:
            on_turn(t)
    return Conversation(id=str(uuid.uuid4()), a_id=a.person_id, b_id=b.person_id, turns=turns[:max_turns], model="stub")
