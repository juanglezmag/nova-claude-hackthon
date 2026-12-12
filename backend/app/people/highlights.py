"""Part 1. BEER1 (#337): the fun highlights of a conversation between two people, for the 🍺 tab.

    highlights(conversation, card_a, card_b, client=None) -> list[Highlight]

One Claude Haiku call per conversation, JSON out, saved in the store by conversation id: generated lazily on first open
and never asked twice. With MOCK_LLM=1 or no ANTHROPIC_API_KEY it returns fixed highlights, with no network.

Privacy: the model only sees the conversation turns and the public card fields (summary, wants, offers, interests) and
the people's display names. Every line it writes is scrubbed of contact details (people/scrub) and dropped when it
carries a private card field (private_goal, ask, dealbreakers) or a person's email. A failed call returns the fixed
highlights without caching them, so the next open tries again.
"""
from __future__ import annotations

import json
import logging
import os
import re
import threading
import time
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from app.contracts import AgentCard, Conversation
from app.people.scrub import scrub_contact
from app.platform import tombstone
from app.platform.models import Highlight
from app.platform.store import store

log = logging.getLogger(__name__)

MODEL = "claude-haiku-5-5"
PROMPT_PATH = Path(__file__).parent / "prompts" / "highlights.md"
TEXT_MAX = 120
MIN_ITEMS, MAX_ITEMS = 3, 5
TURNS_MAX = 40                       # a long conversation: its first turns are enough for a few fun lines
TURN_CHARS = 600

FIXED: list[Highlight] = [
    Highlight(kind="funny", text="Los dos agentes se cayeron bien desde el primer mensaje: buena señal para una caña."),
    Highlight(kind="common", text="Os interesa conocer gente nueva en el evento a los dos."),
    Highlight(kind="curious", text="La conversación tomó un giro que ninguno de los dos esperaba."),
]

_locks: dict[str, threading.Lock] = {}
_locks_guard = threading.Lock()


class _Item(BaseModel):
    kind: Literal["funny", "common", "curious"]
    text: str


class _Draft(BaseModel):
    highlights: list[_Item]


def use_mock() -> bool:
    return os.getenv("MOCK_LLM") == "1" or not os.getenv("ANTHROPIC_API_KEY")


def _lock_for(cid: str) -> threading.Lock:
    with _locks_guard:
        return _locks.setdefault(cid, threading.Lock())


def highlights(conversation: Conversation, card_a: AgentCard | None, card_b: AgentCard | None,
               client=None) -> list[Highlight]:
    """The conversation's highlights, from the cache or made once. `client`: an Anthropic client (tests pass a stub;
    passing one always uses it instead of the fixed highlights)."""
    cid = conversation.id
    if (hit := store.highlights.get(cid)) is not None:
        return list(hit)
    with _lock_for(cid):                               # two first opens at once: one model call
        if (hit := store.highlights.get(cid)) is not None:
            return list(hit)
        cards = [c for c in (card_a, card_b) if c is not None]
        if tombstone.is_erased(conversation.a_id) or tombstone.is_erased(conversation.b_id):
            return _fixed(cards)                       # never send an erased person's card to the model
        if client is None and use_mock():
            out = _fixed(cards)
        else:
            drafted = _llm(conversation, cards, client)
            if drafted is None:
                return _fixed(cards)                   # not cached: the next open tries the model again
            out = _pad(clean(drafted, cards, _emails(conversation)), cards)
        # #343 review: an erase can land during the model call. The erase marks the tombstone first, so writing only
        # while neither person is tombstoned (atomically with the erase) leaves no row quoting an erased card.
        tombstone.write_unless_erased([conversation.a_id, conversation.b_id],
                                      lambda: store.highlights.__setitem__(cid, out))
        return list(out)


WARM_WORKERS = 4
WARM_SLOTS = threading.BoundedSemaphore(3)   # #343 review: at most 3 warm-up model calls at once across all runs,
                                             # so warm-ups after many parallel runs never crowd out the runs' own calls


def warm(person_id: str) -> int:
    """Make the highlights of this person's beer conversations before anyone opens the tab (the end of a run calls it,
    in a thread), so the first open reads the cache instead of waiting for one model call per conversation.
    A few calls at once. Never raises; returns how many conversations it went through."""
    from concurrent.futures import ThreadPoolExecutor

    from app.platform import intros

    try:
        convs = [c for cid in intros.beer_results(person_id)
                 if (c := store.conversations.get(cid)) is not None and cid not in store.highlights]
    except Exception:
        log.warning("highlights warm %s: could not list the conversations", person_id, exc_info=True)
        return 0

    def one(c: Conversation) -> None:
        try:
            with WARM_SLOTS:
                highlights(c, store.cards.get(c.a_id), store.cards.get(c.b_id))
        except Exception:
            log.warning("highlights warm %s failed", c.id, exc_info=True)

    with ThreadPoolExecutor(max_workers=WARM_WORKERS, thread_name_prefix="beer-warm") as pool:
        list(pool.map(one, convs))
    return len(convs)


def _fixed(cards: list[AgentCard]) -> list[Highlight]:
    """The mock: fixed lines; the "common" one names a public interest both cards share, when there is one."""
    if len(cards) == 2:
        mine = {i.casefold(): i for i in cards[0].interests}
        shared = [mine[i.casefold()] for i in cards[1].interests if i.casefold() in mine]
        if shared:
            text = _cut(scrub_contact(f"Os gusta a los dos: {shared[0]}."))
            if text and not _private_hit(text, cards):
                return [FIXED[0], Highlight(kind="common", text=text), FIXED[2]]
    return list(FIXED)


def _pad(items: list[Highlight], cards: list[AgentCard]) -> list[Highlight]:
    """At least MIN_ITEMS: the fixed lines of a missing kind fill the gap."""
    out = list(items[:MAX_ITEMS])
    for f in _fixed(cards):
        if len(out) >= MIN_ITEMS:
            break
        if all(h.text != f.text for h in out):
            out.append(f)
    return out


# ---- privacy -------------------------------------------------------------------------------------------------------

def _private_bits(cards: list[AgentCard]) -> list[str]:
    bits: list[str] = []
    for c in cards:
        bits += [c.private_goal, *c.ask, *c.dealbreakers]
    return [b for b in (" ".join(str(x).split()).casefold() for x in bits) if len(b) >= 4]


def _private_hit(text: str, cards: list[AgentCard], emails: list[str] = ()) -> bool:
    """The line repeats a private field (or a long part of one), or an email of the people."""
    low = " ".join(text.split()).casefold()
    for bit in _private_bits(cards):
        if bit in low or (len(low) >= 12 and low.rstrip(".!") in bit):
            return True
        words = bit.split()
        for n in range(len(words) - 4):                 # five words in a row of a private field
            if " ".join(words[n:n + 5]) in low:
                return True
    return any(e and e.casefold() in low for e in emails)


def _emails(conversation: Conversation) -> list[str]:
    out = []
    for pid in (conversation.a_id, conversation.b_id):
        p = store.people.get(pid)
        if p is not None and p.email:
            out.append(p.email)
    return out


def _cut(text: str) -> str:
    text = " ".join(text.split())
    if len(text) <= TEXT_MAX:
        return text
    head = text[:TEXT_MAX - 1].rsplit(" ", 1)[0].rstrip(" ,;:")
    return head + "…"


def clean(items: list[_Item], cards: list[AgentCard], emails: list[str] = ()) -> list[Highlight]:
    """Scrubbed, at most TEXT_MAX characters, no duplicate and no private field. Bad lines are dropped, never fixed."""
    out: list[Highlight] = []
    seen: set[str] = set()
    for it in items:
        text = _cut(scrub_contact(it.text))
        if not text or text.casefold() in seen or _private_hit(text, cards, emails):
            continue
        seen.add(text.casefold())
        out.append(Highlight(kind=it.kind, text=text))
    return out[:MAX_ITEMS]


# ---- the model -----------------------------------------------------------------------------------------------------

def _name(pid: str) -> str:
    p = store.people.get(pid)
    name = scrub_contact(p.display_name if p else "") or "Asistente"
    return name.split("·")[0].strip()[:60]


def _public(card: AgentCard | None) -> dict:
    if card is None:
        return {}
    data = {"summary": card.summary, "wants": card.wants, "offers": card.offers, "interests": card.interests}
    return {k: v for k, v in data.items() if v}


def _escape(blob: str, tag: str) -> str:
    return re.sub(rf"</({tag})", r"<\\/\1", blob, flags=re.IGNORECASE)


def user_message(conversation: Conversation, cards: list[AgentCard]) -> str:
    by_id = {c.person_id: c for c in cards}
    label = {conversation.a_id: "A", conversation.b_id: "B"}
    people = {label[pid]: {"name": _name(pid), **_public(by_id.get(pid))} for pid in (conversation.a_id, conversation.b_id)}
    turns = [f"{label.get(t.speaker, '?')}: {' '.join(t.text.split())[:TURN_CHARS]}"
             for t in conversation.turns[:TURNS_MAX]]
    cards_blob = _escape(json.dumps(people, ensure_ascii=False, indent=1), "public_cards")
    conv_blob = _escape("\n".join(turns), "conversation")
    return (f"<public_cards>\n{cards_blob}\n</public_cards>\n\n<conversation>\n{conv_blob}\n</conversation>\n\n"
            "Write the highlights.")


def _llm(conversation: Conversation, cards: list[AgentCard], client=None) -> list[_Item] | None:
    import anthropic

    client = client or anthropic.Anthropic(timeout=30.0, max_retries=1)
    started = time.monotonic()
    try:
        response = client.messages.parse(
            model=MODEL,
            max_tokens=800,
            system=PROMPT_PATH.read_text(encoding="utf-8"),
            messages=[{"role": "user", "content": user_message(conversation, cards)}],
            output_format=_Draft,
        )
    except anthropic.APIError as exc:
        log.warning("highlights llm call failed (%s); fixed highlights, not cached", type(exc).__name__)
        return None
    draft = getattr(response, "parsed_output", None)
    usage = getattr(response, "usage", None)
    log.info("highlights model=%s input_tokens=%s output_tokens=%s seconds=%.2f", MODEL,
             getattr(usage, "input_tokens", "?"), getattr(usage, "output_tokens", "?"), time.monotonic() - started)
    if getattr(response, "stop_reason", None) != "end_turn" or draft is None:
        log.warning("highlights: no JSON from the model (stop_reason=%s)", getattr(response, "stop_reason", None))
        return None
    return draft.highlights
