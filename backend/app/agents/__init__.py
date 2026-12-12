"""Part 2. Agents. Replace the stubs, keep the signatures."""
from __future__ import annotations

from app.contracts import AgentCard, Conversation, OnTurn, Person

TEAM_STYLE = "We speak for our team, never as one person."


def build_card(person: Person) -> AgentCard:
    """Person to agent persona. Delegates to Part 1's build_agent_card (Claude) when it exists, else builds it in code.
    Nova profiles never get an agent (ValueError). Fills card.ask from Person.extra["ask"] only (never the vault: the
    stored card carries no vault data). A company agent's card always says it speaks for a team (#289). Then drops
    public items, summary sentences and items forming a goal 5-gram across fields that copy the private goal's wording."""
    from app.agents.ask import ask_items, clean_items
    from app.agents.card_guard import guard_card
    from app.agents.conversation import speaks_as_team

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
    said = AgentCard(person_id=person.id, summary=person.cv_text, wants=[], offers=[], style=person.intro_style)
    if speaks_as_team(said) and not speaks_as_team(card):   # a company agent (#289): the rewritten card lost its "we"
        card = card.model_copy(update={"style": f"{TEAM_STYLE} {card.style}".strip()})
    if "ask" in AgentCard.model_fields:
        own = ask_items(person, card.private_goal)
        card = card.model_copy(update={"ask": clean_items([*(card.ask or []), *own], card.private_goal)})
    return guard_card(card, person.display_name, person.headline)


def converse(a: AgentCard, b: AgentCard, max_turns: int = 8, on_turn: OnTurn | None = None) -> Conversation:
    """Two agents talk. Call on_turn for every turn so the front can stream it. Real loop in app.agents.conversation.
    Each agent gets a copy of its card whose empty ask tier is filled from the vault items that cannot hint at a
    secret (card_guard.with_vault_ask); the caller's cards are never changed.
    Card text is untrusted (an attendee's own assistant may have written it): card_guard.as_data caps it and removes
    tags, role markers and instructions before any prompt sees it."""
    from app.agents.card_guard import as_data, with_vault_ask
    from app.agents.conversation import converse as run
    return run(as_data(with_vault_ask(a)), as_data(with_vault_ask(b)), max_turns=max_turns, on_turn=on_turn)
