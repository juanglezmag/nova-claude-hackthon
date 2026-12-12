"""Part 1. BEER1 (#337): the fun highlights of a conversation between two people, for the 🍺 tab.

    highlights(conversation, card_a, card_b, client=None) -> list[Highlight]    makes them now (waits for the model)
    ready(conversation, card_a, card_b) -> list[Highlight]                      for the tab: never waits for the model
    prepare(cids) -> None                                                       makes them in the background
    warm(person_id) -> int                                                      the same, for a person whose run ended

One Claude Haiku call per conversation, JSON out, saved in the store by conversation id and never asked twice. BEER4: a
run that ends calls `warm`, so the tab finds them made. With MOCK_LLM=1 or no ANTHROPIC_API_KEY it
returns fixed highlights, with no network.
English, like the app. Rows saved before that (Spanish, no `lang`) still show, and are made again once when the tab opens.

Privacy: the model only sees the conversation turns and the public card fields (summary, wants, offers, interests) and
the people's display names. Every line it writes is scrubbed of contact details (people/scrub) and dropped when it
carries a private card field (private_goal, ask, dealbreakers) or a person's email. A failed call returns the fixed
highlights without caching them, so a later open tries again. Nothing is asked or saved about a person who was erased,
also when the erase lands while the model is writing (platform/tombstone).
"""
from __future__ import annotations

import json
import logging
import os
import re
import threading
import time
from collections import deque
from collections.abc import Iterable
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
LANG = "en"
PROMPT_PATH = Path(__file__).parent / "prompts" / "highlights.md"
TEXT_MAX = 120
MAX_ITEMS = 5
TURNS_MAX = 40                       # a long conversation: its first turns are enough for a few fun lines
TURN_CHARS = 600

FIXED: list[Highlight] = [
    Highlight(kind="funny", text="The two agents got along from the first message: a good sign for a beer."),
    Highlight(kind="common", text="You both came to the event to meet new people."),
    Highlight(kind="curious", text="The conversation took a turn neither of them expected."),
]

_locks: dict[str, threading.Lock] = {}
_locks_guard = threading.Lock()

# The background queue. Daemon threads, not a ThreadPoolExecutor: its exit hook would hold a deploy until the queue ends.
WORKERS = 4                          # model calls at once for the whole server; the runs need the API too
RETRY_S = 60.0                       # after a failed call: the tab asks again every few seconds, the model must not
_queue: deque[str] = deque()
_pending: set[str] = set()           # queued or being made
_retry_at: dict[str, float] = {}
_workers = 0
_queue_guard = threading.Lock()      # the four above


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


def _saved(cid: str) -> list[Highlight] | None:
    """The saved highlights, or None when there are none in LANG."""
    hit = store.highlights.get(cid)
    return hit if hit is not None and all(h.lang == LANG for h in hit) else None


def highlights(conversation: Conversation, card_a: AgentCard | None, card_b: AgentCard | None,
               client=None) -> list[Highlight]:
    """The conversation's highlights, from the cache or made once. `client`: an Anthropic client (tests pass a stub;
    passing one always uses it instead of the fixed highlights)."""
    cid = conversation.id
    if (hit := _saved(cid)) is not None:
        return list(hit)
    with _lock_for(cid):                               # two first opens at once: one model call
        if (hit := _saved(cid)) is not None:
            return list(hit)
        cards = [c for c in (card_a, card_b) if c is not None]
        if client is None and use_mock():
            out = _fixed(cards)
        else:
            drafted = _llm(conversation, cards, client)
            if drafted is None:
                return _fixed(cards)                   # not cached: the next open tries the model again
            out = clean(drafted, cards, _emails(conversation))   # BEER5 (#352): [] = nothing fun, no filler
        out = [h.model_copy(update={"lang": LANG}) for h in out]
        # Atomic with the erase's tombstone: after it nothing is written; before it, the erase deletes what we wrote.
        if not tombstone.write_unless_erased((conversation.a_id, conversation.b_id),
                                             lambda: store.highlights.__setitem__(cid, out)):
            return list(FIXED)
        return list(out)


def ready(conversation: Conversation, card_a: AgentCard | None, card_b: AgentCard | None) -> list[Highlight]:
    """What the tab shows right now. Not made yet: the fixed highlights, and the real ones are made in the background
    for a later open (the web asks again every 5 seconds)."""
    if (hit := _saved(conversation.id)) is not None:
        return list(hit)
    if use_mock():
        return highlights(conversation, card_a, card_b)          # no network: nothing to wait for
    prepare([conversation.id])
    if (old := store.highlights.get(conversation.id)) is not None:
        return list(old)                                         # real lines in Spanish beat the fixed ones
    return _fixed([c for c in (card_a, card_b) if c is not None])


# ---- in the background ---------------------------------------------------------------------------------------------

def prepare(cids: Iterable[str]) -> None:
    """Make the highlights of these stored conversations in the background. Returns at once and skips the ones already
    made, queued or just failed. The caller passes only conversations the tab lists (intros.beer_results)."""
    global _workers
    if use_mock():
        return
    with _queue_guard:
        for cid in cids:
            if cid in _pending or _saved(cid) is not None or time.monotonic() < _retry_at.get(cid, 0):
                continue
            _pending.add(cid)
            _queue.append(cid)
        for _ in range(min(WORKERS - _workers, len(_queue))):     # a worker ends when the queue is empty: none is idle
            try:
                threading.Thread(target=_work, daemon=True, name="highlights").start()
            except RuntimeError:                                  # no thread left: the next call tries again
                log.warning("highlights: could not start a worker; %d waiting", len(_queue))
                break
            _workers += 1


def _work() -> None:
    global _workers
    while True:
        with _queue_guard:
            if not _queue:
                _workers -= 1
                return
            cid = _queue.popleft()
        try:
            _make(cid)
        except Exception as exc:                # the type only: the message can quote the conversation
            log.warning("highlights of %s failed (%s)", cid, type(exc).__name__)
        with _queue_guard:
            if _saved(cid) is not None or cid not in store.conversations:
                _retry_at.pop(cid, None)
            else:
                _retry_at[cid] = time.monotonic() + RETRY_S
            _pending.discard(cid)


def _make(cid: str) -> None:
    c = store.conversations.get(cid)
    if c is None or tombstone.is_erased(c.a_id) or tombstone.is_erased(c.b_id):
        return                                  # deleted while it waited in the queue: no call
    highlights(c, store.cards.get(c.a_id), store.cards.get(c.b_id))


def warm(person_id: str) -> int:
    """Make the highlights of this person's beer conversations before anyone opens the tab (platform/runs.py calls it
    when a run ends). They go through the same queue as `ready`, so no conversation is asked twice. Never raises;
    returns how many conversations it found to make."""
    from app.platform import intros

    try:
        convs = [c for cid in intros.beer_results(person_id)
                 if (c := store.conversations.get(cid)) is not None and _saved(cid) is None]
        if use_mock():
            for c in convs:
                highlights(c, store.cards.get(c.a_id), store.cards.get(c.b_id))
        else:
            prepare([c.id for c in convs])
        return len(convs)
    except Exception:
        log.warning("highlights warm-up of %s failed", person_id, exc_info=True)
        return 0


def _fixed(cards: list[AgentCard]) -> list[Highlight]:
    """Without the model (mock, or a failed call): the fun facts in the public cards. A hobby both share, then one
    hobby of each person. No public hobby at all: the generic FIXED lines, which `is_fun` treats as nothing fun."""
    out: list[Highlight] = []
    if len(cards) == 2:
        mine = {i.casefold(): i for i in cards[0].interests}
        shared = [mine[i.casefold()] for i in cards[1].interests if i.casefold() in mine]
        if shared:
            out.append(Highlight(kind="common", text=_cut(scrub_contact(f"Common ground: {_low(shared[0])}."))))
    for c in cards:
        hobby = next((i for i in c.interests if all(i.casefold() not in h.text.casefold() for h in out)), None)
        if hobby:
            who = _name(c.person_id).split()[0] if c.person_id in store.people else "One of you"
            out.append(Highlight(kind="curious", text=_cut(scrub_contact(f"{who}: {_low(hobby)}."))))
    out = [h for h in out if h.text and not _private_hit(h.text, cards)]
    return out or list(FIXED)


def _low(t: str) -> str:
    t = t.strip().rstrip(".")
    return t[:1].lower() + t[1:] if t[1:2].islower() else t


GENERIC = {h.text for h in FIXED}


def is_fun(items: list[Highlight]) -> bool:
    """BEER5 (#352): the tab shows a conversation only when it has a real fun line, not just the generic ones."""
    return any(h.text not in GENERIC for h in items)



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
    name = scrub_contact(p.display_name if p else "") or "Attendee"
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
            max_tokens=1500,   # 800 cut some replies mid-JSON in production
            system=PROMPT_PATH.read_text(encoding="utf-8"),
            messages=[{"role": "user", "content": user_message(conversation, cards)}],
            output_format=_Draft,
        )
    except Exception as exc:   # an API error, or a reply cut off mid-JSON (pydantic ValidationError): never a 500 for the tab
        log.warning("highlights llm call failed (%s); fixed highlights, not cached", type(exc).__name__, exc_info=True)
        return None
    draft = getattr(response, "parsed_output", None)
    usage = getattr(response, "usage", None)
    log.info("highlights model=%s input_tokens=%s output_tokens=%s seconds=%.2f", MODEL,
             getattr(usage, "input_tokens", "?"), getattr(usage, "output_tokens", "?"), time.monotonic() - started)
    if getattr(response, "stop_reason", None) != "end_turn" or draft is None:
        log.warning("highlights: no JSON from the model (stop_reason=%s)", getattr(response, "stop_reason", None))
        return None
    return draft.highlights
