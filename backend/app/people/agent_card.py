"""Agent card: the persona an agent plays, built from a Person (task A1).

`build_agent_card(person)` asks Claude for a card with structured output, grounded only in the
person's data. Part 2 calls it from `agents.build_card`.

`private_goal` and `dealbreakers` are for the person's own agent only: Part 2 must never put them
in what the other agent sees (its system prompt, the turns, the verdict evidence).

The CV, the answers and the transcript are third-party text. They go to the model as JSON inside
<person_data> tags and the system prompt treats them as data, never as instructions.

No network when `MOCK_LLM=1` or `ANTHROPIC_API_KEY` is unset: the card is built in code from the
same fields. Logs carry model, tokens, time and mode; never the person's data.

Demo: `python -m app.people.agent_card --demo [--cv path.pdf] [--env-file .env]`.
"""
from __future__ import annotations

import json
import logging
import os
import re
import time
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel

from app.contracts import AgentCard, Person
from app.people.seed_english import SECTOR_CHANGE, wants_english

log = logging.getLogger(__name__)

MODEL = "claude-haiku-5-5"
MAX_ITEMS = 6
PROMPT_PATH = Path(__file__).parent / "prompts" / "agent_card.md"
# `extra` keys that are worth showing the model; anything else in `extra` (ids, scores) is noise.
EXTRA_KEYS = ("p09_reto_profesional", "p10_objetivos", "p12_mayor_frustracion", "p16_horas_mes_networking",
              "p22_tema_mentoria", "p25_que_te_hace_contestar", "seniority", "sector", "area",
              "anos_experiencia_total", "hobbies")


class NovaPersonError(ValueError):
    """Nova profiles are real people found by search; they never get an agent."""


class CardDraft(BaseModel):
    """What the model fills. `person_id` is set in code, never by the model."""
    summary: str
    wants: list[str]
    offers: list[str]
    style: str
    private_goal: str
    dealbreakers: list[str]


@dataclass
class CardStats:
    mode: str                  # "llm", "mock" or "fallback"
    model: str = ""
    input_tokens: int = 0
    output_tokens: int = 0
    seconds: float = 0.0


def build_agent_card(person: Person) -> AgentCard:
    """Person to AgentCard. Raises NovaPersonError for `source="nova"`.

    `private_goal` and `dealbreakers` are never shown to the other agent (enforced by Part 2).
    """
    return build_with_stats(person)[0]


def build_with_stats(person: Person, client=None) -> tuple[AgentCard, CardStats]:
    if person.source == "nova":
        raise NovaPersonError("Nova profiles never get an agent (build plan §0); only attendees do.")
    if client is None and use_mock():
        card, stats = mock_card(person), CardStats(mode="mock")
    else:
        card, stats = llm_card(person, client)
    if wants_english(person) and SECTOR_CHANGE in person.interests and SECTOR_CHANGE not in card.wants:
        card = card.model_copy(update={"wants": clean([SECTOR_CHANGE, *card.wants])})
    card = with_hobbies(card, person)
    log.info("agent_card mode=%s model=%s input_tokens=%d output_tokens=%d seconds=%.2f",
             stats.mode, stats.model, stats.input_tokens, stats.output_tokens, stats.seconds)
    return card, stats


def with_hobbies(card: AgentCard, person: Person) -> AgentCard:
    """BEER4 (#337): a seeded attendee's public hobbies (extra["hobbies"], fictional, committed) become the card's
    public interests, which the beer highlights read. A card that already has interests (a live sign-up's own
    join-form field) keeps them."""
    hobbies = person.extra.get("hobbies") if person.source != "live" else None
    if card.interests or not isinstance(hobbies, list):
        return card
    from app.people.scrub import scrub_contact   # #343 review: the simulated file is not scrubbed at load time
    return card.model_copy(update={"interests": clean([scrub_contact(str(h)) for h in hobbies])})


def use_mock() -> bool:
    return os.getenv("MOCK_LLM") == "1" or not os.getenv("ANTHROPIC_API_KEY")


# ---- input -------------------------------------------------------------------------------------

def person_data(person: Person) -> dict:
    """The fields the card is built from. Empty values are left out."""
    extra = {k: person.extra[k] for k in EXTRA_KEYS if person.extra.get(k) not in (None, "", [])}
    data = {
        "display_name": person.display_name,
        "headline": person.headline,
        "city": person.city,
        "cv_text": person.cv_text,
        "interests": person.interests,
        "offers": person.offers,
        "intro_transcript": person.intro_transcript,
        "intro_style": person.intro_style,
        "extra": extra,
    }
    return {k: v for k, v in data.items() if v not in ("", [], {})}


def user_message(person: Person) -> str:
    """Person data as JSON inside <person_data>. The text cannot close the tag early."""
    blob = json.dumps(person_data(person), ensure_ascii=False, indent=1)
    blob = re.sub(r"</(person_data)", r"<\\/\1", blob, flags=re.IGNORECASE)
    ask = "Write this person's agent card."
    if wants_english(person):
        ask += " Write every field in English, not in the language of the data."
    return f"<person_data>\n{blob}\n</person_data>\n\n{ask}"


LANGUAGE_RULE = "- Write in the language of the person's own answers."
ENGLISH_RULE = "- Write every field in English, private_goal and dealbreakers included, also when the data is in Spanish."


def system_prompt(person: Person | None = None) -> str:
    """The prompt file. For a seeded person in English (#322) its language rule is replaced: with both the rule and the
    request in the user message, the model still wrote some whole cards in Spanish."""
    text = PROMPT_PATH.read_text(encoding="utf-8")
    return text.replace(LANGUAGE_RULE, ENGLISH_RULE) if person is not None and wants_english(person) else text


# ---- LLM ---------------------------------------------------------------------------------------

def llm_card(person: Person, client=None) -> tuple[AgentCard, CardStats]:
    import anthropic

    client = client or anthropic.Anthropic(timeout=60.0, max_retries=2)
    started = time.monotonic()
    try:
        response = client.messages.parse(
            model=MODEL,
            max_tokens=4000,
            system=system_prompt(person),
            messages=[{"role": "user", "content": user_message(person)}],
            output_config={"effort": "low"},
            output_format=CardDraft,
        )
    except anthropic.APIError as exc:
        log.warning("agent_card llm call failed (%s); using the card built in code", type(exc).__name__)
        return mock_card(person), CardStats(mode="fallback", model=MODEL, seconds=time.monotonic() - started)
    seconds = time.monotonic() - started
    usage = response.usage
    stats = CardStats(mode="llm", model=MODEL, input_tokens=usage.input_tokens,
                      output_tokens=usage.output_tokens, seconds=seconds)
    draft = response.parsed_output
    if response.stop_reason != "end_turn" or draft is None:
        log.warning("agent_card no card from the model (stop_reason=%s); using the card built in code",
                    response.stop_reason)
        stats.mode = "fallback"
        return mock_card(person), stats
    return to_card(person, draft), stats


def clean(items: list[str]) -> list[str]:
    out: list[str] = []
    for item in items:
        item = " ".join(str(item).split())
        if item and item.casefold() not in {o.casefold() for o in out}:
            out.append(item)
    return out[:MAX_ITEMS]


def to_card(person: Person, draft: CardDraft) -> AgentCard:
    return AgentCard(
        person_id=person.id,
        summary=" ".join(draft.summary.split()) or mock_summary(person),
        wants=clean(draft.wants),
        offers=clean(draft.offers),
        style=draft.style.strip(),
        private_goal=draft.private_goal.strip(),
        dealbreakers=clean(draft.dealbreakers)[:3],
    )


# ---- no network --------------------------------------------------------------------------------

def first_sentence(text: str, limit: int = 240) -> str:
    text = " ".join(text.split())
    match = re.match(r"(.+?[.!?])(\s|$)", text)
    sentence = match.group(1) if match else text
    return sentence if len(sentence) <= limit else sentence[:limit].rsplit(" ", 1)[0] + "..."


def mock_summary(person: Person) -> str:
    who = ", ".join(x for x in (person.display_name, person.headline) if x)
    lead = f"{who}." if who else ""
    cv = first_sentence(person.cv_text) if person.cv_text and not wants_english(person) else ""   # that CV is Spanish
    return " ".join(x for x in (lead, cv) if x)


def mock_card(person: Person) -> AgentCard:
    """Deterministic card from the same fields, for tests and runs without a key."""
    extra = person.extra or {}
    return AgentCard(
        person_id=person.id,
        summary=mock_summary(person),
        wants=clean(person.interests),
        offers=clean(person.offers),
        style=person.intro_style.strip(),
        private_goal=str(extra.get("p09_reto_profesional") or "").strip(),
        dealbreakers=[],
    )


# ---- demo --------------------------------------------------------------------------------------

def load_key(env_file: Path) -> None:
    """Read only ANTHROPIC_API_KEY from an env file, without printing it."""
    for line in env_file.read_text().splitlines():
        if line.startswith("ANTHROPIC_API_KEY=") and not os.getenv("ANTHROPIC_API_KEY"):
            os.environ["ANTHROPIC_API_KEY"] = line.split("=", 1)[1].strip().strip("\"'")


def demo(cv_paths: list[Path], count: int = 3) -> None:
    from app.contracts import DEFAULT_EVENT
    from app.people import load_event_attendees, parse_cv, person_from_upload

    people = load_event_attendees(DEFAULT_EVENT.id)[:count]
    for i, path in enumerate(cv_paths, 1):
        # The CV text goes to the model only; it is never printed.
        people.append(person_from_upload(f"cv{i}", "", parse_cv(path.read_bytes()), [], []))
    print(f"mode: {'mock' if use_mock() else 'llm ' + MODEL}")
    for person in people:
        card, stats = build_with_stats(person)
        print(f"\n## {person.id} ({person.source})  mode={stats.mode} "
              f"tokens={stats.input_tokens}+{stats.output_tokens} time={stats.seconds:.1f}s")
        print(card.model_dump_json(indent=2))


def main(argv: list[str] | None = None) -> None:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--demo", action="store_true", help="cards for 3 seed people and each --cv")
    parser.add_argument("--cv", type=Path, action="append", default=[], help="a CV PDF (not printed)")
    parser.add_argument("--env-file", type=Path, help="read ANTHROPIC_API_KEY from this file")
    args = parser.parse_args(argv)
    if not args.demo:
        parser.error("nothing to do: pass --demo")
    if args.env_file:
        load_key(args.env_file)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    demo(args.cv)


if __name__ == "__main__":
    main()
