"""Part 2, A2. Agent-to-agent conversation: `converse(a, b, max_turns, on_turn, client)`.

Two agents alternate short turns, one Claude call per turn with structured output (text + decision). Each agent's
system prompt is built in code from ITS OWN card only: summary, wants, offers, style and the `ask` tier. Never
`private_goal`, never `dealbreakers` (dealbreaker detection is the judge's job). The other agent's words arrive as
user messages, wrapped in <other_agent> tags and treated as untrusted data.

Every generated turn goes through a leak check against the speaker's `private_goal` before `on_turn` sees it, then
through the grounding check (app.agents.grounding): claims not backed by the speaker's card or the other side's words
are counted, and with PART2_GROUNDING=regen the turn is regenerated once.
Language and voice (#289): the opener's card sets the language of the talk, and a card that speaks for a company's team
is told to say "we". A turn that still comes in the other language, or where a team says "I", is written again once.
A turn's call is retried on a transient API error while the deadline allows it: up to 3 times when the API is busy (429
rate limit, 529 overloaded), waiting what its `retry-after` header asks or 2, 4, 8 s, plus a random spread so parallel
talks do not come back together; once, after about 1 s, on another 5xx, a connection error or a timeout.
When the time left looks like two turns or fewer, the next turns must decide; that forced mode stays on for the rest of
the talk, and once both sides have decided under it the talk ends, even before turn 4 / 6.
Forced mode never starts before turn 3 (one slow opener must not cut the talk short); the hard deadline still holds.
A turn replaced by the neutral line counts as "undecided": it never ends the talk.
How each talk ended (decided, max_turns, failure, deadline) is kept per conversation id: `end_reason(conv_id)`.
Logs carry only model, prompt version, counts, tokens and seconds; never card text, turn text or the private goal.

CLI: `python -m app.agents.conversation R151 R153 [--max-turns 8] [--env-file .env]`.
"""
from __future__ import annotations

import json
import logging
import math
import os
import random
import re
import threading
import time
import unicodedata
import uuid
from collections import OrderedDict
from pathlib import Path
from typing import Literal

import pydantic
from pydantic import BaseModel

from app.contracts import DEFAULT_EVENT, AgentCard, Conversation, OnTurn, Turn

log = logging.getLogger(__name__)

DEFAULT_MODEL = "claude-sonnet-5-5"
MAX_TOKENS = 1500                 # Sonnet 5.5 adaptive thinking counts against it; the prompt asks for about 60 words
MAX_WORDS = 100                   # hard cap in code, in case the model ignores the prompt
CLIENT_TIMEOUT_S = 12.0
DEFAULT_DEADLINE_S = 45.0         # PART2_CONVERSE_TIMEOUT_S; the pipeline gives a part call 60 s
DEADLINE_MARGIN_S = 7.0           # no new turn starts in the last 7 s (38 s with the default)
DEBRIEF_MIN_LEFT_S = 8.0
REGEN_MIN_LEFT_S = 10.0           # a grounding regeneration needs at least this much of the deadline left
RETRY_MIN_LEFT_S = 14.0           # deadline left AFTER the wait for a retry to be worth it (one call takes up to 12 s)
RETRY_WAIT_S = 1.0                # wait before the one retry of a 5xx, connection error or timeout
BUSY_STATUS = (429, 529)          # rate limit, overloaded: the API asks callers to slow down
BUSY_RETRIES = 3
BUSY_WAIT_S = 2.0                 # first wait without a retry-after header; doubles on each retry
DECIDE_AVG_TURNS = 2.0            # fewer average turns than this left before the margin: the turn must decide
MIN_TURNS = 2                     # a cut-short conversation with fewer turns is an error, not a result
FORCED_MIN_TURN = 3               # forced mode never starts before this turn (the opener and its reply run normally)
MAX_ENDS = 2000                   # end reasons kept in memory, oldest dropped first
NEUTRAL_LINE = "I'd rather not go into that here."        # replaces a leaking turn (English talks)
NEUTRAL_LINE_ES = "Prefiero no entrar en eso aquí."          # same, for Spanish talks
NEUTRAL_LINE_TEAM = "We'd rather not go into that here."     # same, when a company agent speaks (#289)
NEUTRAL_LINE_TEAM_ES = "Preferimos no entrar en eso aquí."
NEUTRAL_LINES = (NEUTRAL_LINE, NEUTRAL_LINE_ES, NEUTRAL_LINE_TEAM, NEUTRAL_LINE_TEAM_ES)
STARTER = "The other attendee's agent is here. Open the conversation."

PHASE_BY_TURN = {1: "opener", 2: "opener", 3: "question", 4: "question", 5: "constraint", 6: "constraint",
                 7: "ask", 8: "close"}

# Small ES + EN stopword set for the leak check: a goal made only of these is too generic to check.
STOPWORDS = frozenset("""
a an and are as at be but by for from has have i in is it its me my of on or our so that the their them they this to
was we were what when where which who will with you your
al como con de del el en es esta este la las lo los mas me mi mis muy no o para pero por que se sin su sus un una
uno unos unas y ya yo
""".split())

# Language guess: words that are common in one language and rare in the other (accents stripped).
EN_HINTS = frozenset("""
and are be but for from has have i is it its my of or our that the their they this to was we were what when where
which who will with you your would can do not just about very in on at an by am looking years
""".split())
ES_HINTS = frozenset("""
al como con de del el en es esta este la las los mas mi mis muy para pero por que se sin su sus un una y ya yo
tu te le nos porque tambien hay ser estoy busco puedo quiero
""".split())
GREETINGS_ES = frozenset("hola buenas buenos encantado encantada gracias".split())
# "Banco de España", "María de la Cruz", "El Corte Inglés": the small words of a name say nothing about the language.
_CAP = r"[A-ZÁÉÍÓÚÑ]"
_NAME_JOIN = re.compile(rf"\b({_CAP}[\w.]*)(?:\s+(?:de|del|la|las|los|el|y))+(?=\s+{_CAP})")
_NAME_START = re.compile(rf"(?<=[a-z,]\s)(?:El|La|Las|Los)(?=\s+{_CAP})")


class TurnOut(BaseModel):
    """What the model returns for one turn."""
    text: str
    decision: Literal["undecided", "yes", "yes_if", "no"]


class TurnFailed(Exception):
    """A turn produced nothing usable: API error, refusal, max_tokens, no parsed output or empty text."""

    def __init__(self, reason: str, tokens: tuple[int, int] = (0, 0), retryable: bool = False, busy: bool = False,
                 retry_after: float | None = None):
        super().__init__(reason)
        self.tokens = tokens
        self.retryable = retryable   # transient API error: rate limit, 5xx / overloaded, connection or timeout
        self.busy = busy             # 429 or 529: worth more than one retry, with longer waits
        self.retry_after = retry_after   # seconds the API asked to wait, if it said so
        self.retries = 0             # retries spent before giving up


# ---- prompt --------------------------------------------------------------------------------------

def _prompt_path() -> Path:
    """v2 (default) is less biased towards "no" (#154). PART2_AGENT_PROMPT=v1 brings back the first version. Read on
    each call, not at import: the CLIs load their --env-file after importing this module."""
    name = "agent.v1.md" if os.environ.get("PART2_AGENT_PROMPT", "").strip().lower() == "v1" else "agent.v2.md"
    return Path(__file__).parent / "prompts" / name


def _prompt_parts() -> tuple[str, dict[str, str]]:
    """The prompt file: first line is a header, then the template, then '## Phases' with '- key: text' lines."""
    raw = _prompt_path().read_text(encoding="utf-8").split("\n", 1)[1]
    template, _, phases_raw = raw.partition("\n## Phases\n")
    phases = {}
    for line in phases_raw.splitlines():
        m = re.match(r"- (\w+): (.+)", line.strip())
        if m:
            phases[m.group(1)] = m.group(2)
    return template.strip(), phases


def own_card_data(card: AgentCard) -> dict:
    """The fields this agent may know and use. Never private_goal, never dealbreakers."""
    return {
        "summary": card.summary or "",
        "wants": list(card.wants or []),
        "offers": list(card.offers or []),
        "style": card.style or "",
        "ask": [str(x) for x in (getattr(card, "ask", None) or [])],
    }


def _escape(text: str, tag: str) -> str:
    """Stop data from closing its tag early."""
    return re.sub(rf"</({tag})", r"<\\/\1", text, flags=re.IGNORECASE)


def card_block(card: AgentCard) -> str:
    return _escape(json.dumps(own_card_data(card), ensure_ascii=False, indent=1), "my_card")


def phase_of(n: int, max_turns: int) -> str:
    if n == max_turns and n < 8:
        return "close"
    return PHASE_BY_TURN.get(n, "close")


LANGUAGE_NOTE = {lang: f"Write this turn in {name}, the language of this conversation, greeting included, even if a card, "
                       "a name or the other agent's words are in another language."
                 for lang, name in (("es", "Spanish"), ("en", "English"))}
TEAM_NOTE = ("You speak for a company's team, not for one person: \"my human\" in these rules means that team. Say \"we\" "
             "and \"our\"; never \"I\", \"me\", \"my\" or \"my human\".")

# How a company agent's card says it speaks for a team (docs/company-agents), also after Part 1's model rewrote it.
# Searched in normalize()d text.
_TEAM_CARD = re.compile(r"\b(?:never|not|rather than) (?:as|for) (?:one|a single) person\b|\bwe speak (?:for|as)\b|"
                        r"\bspeak(?:s|ing)? as the (?:\w+ ){1,6}team\b|\bwe are the (?:\w+ ){1,6}team\b|\bfirst person plural\b|"
                        r"\bhablamos (?:por|como|en nombre de)\b|\bnunca como una (?:sola )?persona\b")
_SINGULAR = {"en": re.compile(r"\bI\b(?!/)|(?i:\b(?:me|my|mine|myself)\b)"),
             "es": re.compile(r"\b(?:yo|mi|mí|mis|conmigo|soy|estoy|tengo|busco|quiero|puedo|creo|prefiero)\b", re.IGNORECASE)}


def speaks_as_team(card: AgentCard) -> bool:
    """True if the card speaks for a company's team. The contract has no field for it, so the card's text says it."""
    return bool(_TEAM_CARD.search(normalize(f"{card.summary or ''} {card.style or ''}")))


def card_language(card: AgentCard) -> str | None:
    """The language of the card's public text ("es"/"en"), or None when it can't tell."""
    return language_of(". ".join([card.summary or "", *(card.wants or []), *(card.offers or []), card.style or ""]))


def talk_language(turns: list[Turn], opener: AgentCard | None = None) -> str | None:
    """The language of the talk ("es"/"en"): that of the card of the agent that opens (the person the run is for, #289),
    else of the first turn, or None when neither can tell. Set in code because the prompt rule alone was not enough: an
    English opener got Spanish replies, and an English run opened with "Hola."."""
    lang = card_language(opener) if opener is not None else None
    return lang or (language_of(turns[0].text) if turns else None)


def voice_fix(text: str, lang: str | None, team: bool) -> str:
    """What a generated turn must change: it is not (all) in the language of the talk, or a company's team says "I".
    "" when it is fine."""
    fixes = []
    if lang and _off_language(text, lang):
        fixes.append(f"write every word, greeting included, in {'English' if lang == 'en' else 'Spanish'}")
    if team and _SINGULAR[lang or language_of(text) or "en"].search(text):
        fixes.append('speak as the team ("we", "our"), never as one person and never as "my human"')
    return "; ".join(fixes)


def _off_language(text: str, lang: str) -> bool:
    """The whole turn, its greeting or one of its sentences is in the other language."""
    other = "es" if lang == "en" else "en"
    if language_of(text) == other:
        return True
    if lang == "en" and (normalize(text).split() or [""])[0] in GREETINGS_ES:
        return True
    for part in re.split(r"[.!?;:¿¡\n]+", text):
        es, en = _hints(part)
        if (es - en if other == "es" else en - es) >= 2:
            return True
    return False


def system_prompt(card: AgentCard, n: int, max_turns: int, final: bool = False, lang: str | None = None) -> str:
    """`final`: the time limit will end the talk within about two turns, so this turn closes and must decide.
    `lang`: the language of the talk (`talk_language`); every turn is told to keep it."""
    template, phases = _prompt_parts()
    if final or n >= max_turns - 1:
        rule = phases["must_decide"]
    elif n <= 2:
        rule = phases["early"]
    else:
        rule = phases["may_decide"]
    phase = "close" if final else phase_of(n, max_turns)
    note = phases[phase].replace("{{N}}", str(n)) + "\n" + rule
    if lang in LANGUAGE_NOTE:
        note += "\n" + LANGUAGE_NOTE[lang]
    if speaks_as_team(card):
        note += "\n" + TEAM_NOTE
    # The card goes in last so nothing inside it can be mistaken for a placeholder.
    out = template.replace("{{EVENT}}", DEFAULT_EVENT.name).replace("{{MAX_TURNS}}", str(max_turns))
    out = out.replace("{{TURN_NOTE}}", note)
    return out.replace("{{CARD_JSON}}", card_block(card))


def messages_for(speaker_id: str, turns: list[Turn]) -> list[dict]:
    """The conversation from one speaker's point of view: own turns are assistant, the other's are user.
    Always starts with a user message and strictly alternates (the first speaker gets a synthetic starter)."""
    msgs: list[dict] = []
    if not turns or turns[0].speaker == speaker_id:
        msgs.append({"role": "user", "content": STARTER})
    for t in turns:
        if t.speaker == speaker_id:
            msgs.append({"role": "assistant", "content": t.text})
        else:
            msgs.append({"role": "user", "content": f"<other_agent>\n{_escape(t.text, 'other_agent')}\n</other_agent>"})
    return msgs


# ---- leak check ----------------------------------------------------------------------------------

def normalize(text: str) -> str:
    """Lowercase, accents stripped, punctuation removed, whitespace collapsed."""
    text = unicodedata.normalize("NFKD", (text or "").lower())
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return " ".join(re.sub(r"[^\w\s]|_", " ", text).split())


def _ngrams(words: list[str], n: int = 5) -> set[tuple[str, ...]]:
    return {tuple(words[i:i + n]) for i in range(len(words) - n + 1)}


def _public_text(card: AgentCard) -> str:
    d = own_card_data(card)
    return normalize(" ".join([d["summary"], d["style"], *d["wants"], *d["offers"], *d["ask"]]))


def _hints(text: str) -> tuple[int, int]:
    """How many Spanish and English hint words `text` has, outside names."""
    words = normalize(_NAME_START.sub("", _NAME_JOIN.sub(r"\1", text or ""))).split()
    return sum(w in ES_HINTS for w in words), sum(w in EN_HINTS for w in words)


def language_of(text: str) -> str | None:
    """"es" or "en" from a count of hint words; None when it is a tie (no hints, or as many of each)."""
    es, en = _hints(text)
    return "es" if es > en else "en" if en > es else None


def neutral_line(text: str, card: AgentCard, other_texts: list[str], lang: str | None = None) -> str:
    """The neutral line in the language of the talk (`lang`); else of the replaced turn, of the other turns, of the card;
    else English. A company agent says it as "we"."""
    others = " ".join(t for t in other_texts if t not in NEUTRAL_LINES)
    for source in (text, others, " ".join(str(v) for v in own_card_data(card).values())):
        lang = lang or language_of(source)
    if speaks_as_team(card):
        return NEUTRAL_LINE_TEAM_ES if lang == "es" else NEUTRAL_LINE_TEAM
    return NEUTRAL_LINE_ES if lang == "es" else NEUTRAL_LINE


def leak_checkable(goal: str) -> bool:
    g = normalize(goal)
    return len(g) >= 12 and sum(1 for w in g.split() if w not in STOPWORDS) >= 3


def leaks(text: str, card: AgentCard) -> bool:
    """True if `text` contains the card's private_goal (normalised substring) or 5 consecutive words of it.
    Only for goals long and specific enough; n-grams that are also in the card's public fields do not count."""
    goal = card.private_goal or ""
    if not leak_checkable(goal):
        return False
    g, t, public = normalize(goal), normalize(text), _public_text(card)
    if g in t and g not in public:
        return True
    allowed = _ngrams(public.split())
    for gram in _ngrams(g.split()) & _ngrams(t.split()):
        if gram not in allowed and any(w not in STOPWORDS for w in gram):
            return True
    return False


# ---- one turn ------------------------------------------------------------------------------------

def make_client():
    import anthropic
    if not os.getenv("ANTHROPIC_API_KEY"):   # an empty key would still build a client and go to the network
        raise TurnFailed("no ANTHROPIC_API_KEY")
    try:
        return anthropic.Anthropic(timeout=CLIENT_TIMEOUT_S, max_retries=0)
    except anthropic.AnthropicError as exc:   # no API key
        raise TurnFailed(type(exc).__name__) from exc


def _retry_after_s(exc: Exception) -> float | None:
    """Seconds in the `retry-after` header of an API error; None if it is missing, a date or not a usable number."""
    headers = getattr(getattr(exc, "response", None), "headers", None)
    try:
        v = float(headers.get("retry-after", "")) if headers is not None else -1.0
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) and v >= 0 else None


def _call(client, model: str, system: str, messages: list[dict]) -> tuple[TurnOut, int, int]:
    """One turn. Returns (output, input_tokens, output_tokens); raises TurnFailed with the tokens spent so far."""
    import anthropic
    try:
        response = client.messages.parse(model=model, max_tokens=MAX_TOKENS, system=system, messages=messages,
                                         output_format=TurnOut, output_config={"effort": "low"})
    except (anthropic.RateLimitError, anthropic.InternalServerError, anthropic.APIConnectionError) as exc:
        raise TurnFailed(type(exc).__name__, retryable=True,            # APITimeoutError is an APIConnectionError
                         busy=getattr(exc, "status_code", None) in BUSY_STATUS,
                         retry_after=_retry_after_s(exc)) from exc
    except (anthropic.AnthropicError, pydantic.ValidationError) as exc:
        raise TurnFailed(type(exc).__name__) from exc
    usage = getattr(response, "usage", None)
    tin, tout = int(getattr(usage, "input_tokens", 0) or 0), int(getattr(usage, "output_tokens", 0) or 0)
    parsed = getattr(response, "parsed_output", None)
    stop = getattr(response, "stop_reason", None)
    if parsed is None or stop != "end_turn" or not (parsed.text or "").strip():
        raise TurnFailed(f"stop_reason={stop} parsed={'yes' if parsed is not None else 'no'}", (tin, tout))
    return parsed, tin, tout


def _retry_wait_s(exc: TurnFailed, done: int, left: float) -> float | None:
    """Seconds to wait before the next retry, after `done` retries of this kind in this turn and with `left` s of the deadline; None
    when it must not be retried or RETRY_MIN_LEFT_S would not remain after the wait. Never less than the API asked for.
    The random part spreads the talks refused at the same moment; it never costs a retry that would fit without it."""
    if not exc.retryable or done >= (BUSY_RETRIES if exc.busy else 1):
        return None
    if not exc.busy:
        wait, spread = RETRY_WAIT_S, RETRY_WAIT_S / 2
    else:
        wait = BUSY_WAIT_S * 2 ** done if exc.retry_after is None else exc.retry_after
        spread = max(1.0, wait / 2)
    room = left - RETRY_MIN_LEFT_S - wait
    return None if room < 0 else wait + _jitter(0.0, min(spread, room))


def _call_retrying(client, model: str, system: str, messages: list[dict], left_s) -> tuple[TurnOut, int, int, int]:
    """_call, retried on transient errors (see _retry_wait_s) while the deadline allows it.
    Returns (output, input_tokens, output_tokens, retries); a TurnFailed carries the tokens of every attempt."""
    tin = tout = 0
    done = {True: 0, False: 0}      # retries by kind (busy or not), so a 429 does not use up the retry of a timeout
    while True:
        try:
            out, i, o = _call(client, model, system, messages)
            return out, tin + i, tout + o, sum(done.values())
        except TurnFailed as exc:
            tin, tout = tin + exc.tokens[0], tout + exc.tokens[1]
            wait, kind = _retry_wait_s(exc, done[exc.busy], left_s()), exc.busy
            if wait is None:
                exc.tokens, exc.retries = (tin, tout), sum(done.values())
                raise
        _sleep(wait)
        done[kind] += 1


def _clip(text: str) -> str:
    words = " ".join(text.split()).split(" ")
    return " ".join(words) if len(words) <= MAX_WORDS else " ".join(words[:MAX_WORDS]) + "..."


def _should_stop(n: int, latest: dict[str, str], forced_by: frozenset[str] | set[str] = frozenset()) -> bool:
    """Both sides decided; a "no" may end it from turn 4, a yes / yes_if needs at least 6 turns. `forced_by`: the
    speakers whose latest decision came under forced mode; when it covers both sides, the talk ends at once."""
    if len(latest) < 2 or "undecided" in latest.values():
        return False
    if set(latest) <= set(forced_by):
        return True
    return n >= 4 if "no" in latest.values() else n >= 6


def _deadline_s() -> float:
    try:
        v = float(os.getenv("PART2_CONVERSE_TIMEOUT_S", "") or DEFAULT_DEADLINE_S)
    except ValueError:
        return DEFAULT_DEADLINE_S
    return v if v > 0 else DEFAULT_DEADLINE_S


_clock = time.monotonic   # tests replace it
_sleep = time.sleep       # tests replace it
_jitter = random.uniform  # tests replace it

_ends_lock = threading.Lock()
_ends: OrderedDict[str, str] = OrderedDict()


def _record_end(conv_id: str, end: str) -> None:
    with _ends_lock:
        _ends[conv_id] = end
        _ends.move_to_end(conv_id)
        while len(_ends) > MAX_ENDS:
            _ends.popitem(last=False)


def end_reason(conv_id: str) -> str:
    """How that conversation ended: decided, max_turns, failure or deadline; "" if unknown."""
    with _ends_lock:
        return _ends.get(conv_id, "")


# ---- the loop ------------------------------------------------------------------------------------

def converse(a: AgentCard, b: AgentCard, max_turns: int = 8, on_turn: OnTurn | None = None, client=None) -> Conversation:
    """Two agents talk, A first. on_turn(Turn) runs for every turn as soon as it passed the leak check; an exception
    from on_turn (a cancelled run) propagates at once. Raises RuntimeError if a failure or the time limit leaves fewer
    than 2 turns."""
    if a.person_id == b.person_id:
        raise ValueError("converse needs two different people")
    model = os.getenv("PART2_MODEL", "").strip() or DEFAULT_MODEL
    deadline = _deadline_s()
    started = _clock()
    conv = Conversation(id=str(uuid.uuid4()), a_id=a.person_id, b_id=b.person_id, turns=[], model=model)
    from app.agents import grounding
    ground = grounding.mode()
    latest: dict[str, str] = {}
    forced_by: set[str] = set()     # speakers whose latest decision was given under forced mode
    final = False                   # forced mode: once on, it stays on for the rest of the talk
    leak_hits = flags = regens = retries = forced = voice = 0
    end = "max_turns"

    def left_s() -> float:
        return deadline - (_clock() - started)

    for n in range(1, max(0, max_turns) + 1):
        elapsed = _clock() - started
        if elapsed > deadline - DEADLINE_MARGIN_S:
            end = "deadline"
            break
        # Slow turns: if fewer than about two average turns fit before no new turn may start, decide now. A latch:
        # faster turns later must not switch it off again after one side was already told "this is your last turn".
        # Never before turn 3: one slow opener must not make B close before any question (the deadline above holds).
        avg = elapsed / len(conv.turns) if conv.turns else 0.0
        final = final or (FORCED_MIN_TURN <= n < max_turns - 1 and avg > 0
                          and deadline - DEADLINE_MARGIN_S - elapsed < DECIDE_AVG_TURNS * avg)
        forced += final
        me = a if n % 2 == 1 else b
        lang = talk_language(conv.turns, a)
        system = system_prompt(me, n, max_turns, final=final, lang=lang)
        msgs = messages_for(me.person_id, conv.turns)
        try:
            if client is None:
                client = make_client()
            out, tin, tout, r = _call_retrying(client, model, system, msgs, left_s)
            retries += r
        except TurnFailed as exc:
            retries += exc.retries
            tin, tout = exc.tokens
            conv.input_tokens += tin
            conv.output_tokens += tout
            log.warning("converse turn %d failed (%s); ending with %d turns", n, exc, len(conv.turns))
            end = "failure"
            break
        conv.input_tokens += tin
        conv.output_tokens += tout
        fix = voice_fix(out.text, lang, speaks_as_team(me))
        if fix and left_s() >= REGEN_MIN_LEFT_S:
            voice += 1
            try:
                out, tin, tout = _call(client, model, system, grounding.with_instruction(
                    msgs, f"{grounding.REGEN_MARK} In this turn, {fix}. Write your turn again with the same intent."))
            except TurnFailed as exc:   # keep the first version
                tin, tout = exc.tokens
                log.warning("converse turn %d voice rewrite failed (%s); keeping the first version", n, exc)
            conv.input_tokens += tin
            conv.output_tokens += tout
        context = [t.text for t in conv.turns if t.speaker != me.person_id]
        text, decision = _clip(out.text), out.decision
        if leaks(text, me):   # the neutral line never decides
            leak_hits += 1
            text, decision = neutral_line(text, me, [t.text for t in conv.turns], lang), "undecided"
        if ground != "off" and text not in NEUTRAL_LINES:
            bad = grounding.unsupported(text, me, context)
            if bad and ground == "regen" and deadline - (_clock() - started) >= REGEN_MIN_LEFT_S:
                regens += 1
                try:
                    out2, tin, tout = _call(client, model, system,
                                            grounding.with_instruction(msgs, grounding.instruction(bad, me)))
                except TurnFailed as exc:   # keep the first version
                    tin, tout = exc.tokens
                    log.warning("converse turn %d grounding regen failed (%s); keeping the first version", n, exc)
                    out2 = None
                conv.input_tokens += tin
                conv.output_tokens += tout
                if out2 is not None:
                    text, decision = _clip(out2.text), out2.decision
                    if leaks(text, me):
                        leak_hits += 1
                        text, decision = neutral_line(text, me, [t.text for t in conv.turns], lang), "undecided"
                    bad = grounding.unsupported(text, me, context) if text not in NEUTRAL_LINES else []
            flags += len(bad)
        turn = Turn(speaker=me.person_id, text=text)
        conv.turns.append(turn)
        latest[me.person_id] = decision
        if final and decision != "undecided":
            forced_by.add(me.person_id)
        else:
            forced_by.discard(me.person_id)
        if on_turn:
            on_turn(turn)
        if n < max_turns and _should_stop(n, latest, forced_by):
            end = "decided"
            break
    seconds = _clock() - started
    _record_end(conv.id, end)
    if ground != "off":
        grounding.record(conv.id, flags)
    log.info("converse model=%s prompt=%s turns=%d seconds=%.1f input_tokens=%d output_tokens=%d stopped_early=%s "
             "end=%s leak_hits=%d grounding=%s grounding_flags=%d grounding_regens=%d retries=%d forced_decide=%d "
             "voice_rewrites=%d",
             model, _prompt_path().stem, len(conv.turns), seconds, conv.input_tokens, conv.output_tokens,
             end == "decided", end, leak_hits, ground, flags, regens, retries, forced, voice)
    if end in ("failure", "deadline") and len(conv.turns) < MIN_TURNS:
        raise RuntimeError(f"converse ended with {len(conv.turns)} turns ({end})")
    _run_debrief(conv, a, b, deadline - (_clock() - started))
    return conv


def _run_debrief(conv: Conversation, a: AgentCard, b: AgentCard, left_s: float) -> None:
    """Hook for T3. Runs only with PART2_DEBRIEF=1, >= 8 s left, and app.agents.debrief.run_for present.
    run_for(conv, a, b) returns the debrief ({person_id: dict}) or a (debrief, usage) pair, where usage has
    input_tokens and output_tokens (attributes or keys). Any failure is logged and skipped."""
    if os.getenv("PART2_DEBRIEF", "") != "1" or left_s < DEBRIEF_MIN_LEFT_S:
        return
    try:
        import importlib
        try:
            module = importlib.import_module("app.agents.debrief")
        except ModuleNotFoundError:
            return
        run_for = getattr(module, "run_for", None)
        if not callable(run_for):
            return
        result = run_for(conv, a, b)
        usage = None
        if isinstance(result, tuple) and len(result) == 2:
            result, usage = result
        if usage is None and callable(getattr(module, "last_usage", None)):
            tokens_in, tokens_out = module.last_usage(conv.id)
            usage = {"input_tokens": tokens_in, "output_tokens": tokens_out}
        if usage is not None:
            get = usage.get if isinstance(usage, dict) else lambda k, d=0: getattr(usage, k, d)
            conv.input_tokens += int(get("input_tokens", 0) or 0)
            conv.output_tokens += int(get("output_tokens", 0) or 0)
        if "debrief" in type(conv).model_fields and isinstance(result, dict):
            conv.debrief = result
    except Exception as exc:  # the debrief is optional; never lose the conversation over it
        log.warning("converse debrief skipped (%s)", type(exc).__name__)


# ---- CLI -----------------------------------------------------------------------------------------

def load_env_file(path: Path) -> None:
    """KEY=VALUE lines into os.environ (existing values win). Values are never printed."""
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip().removeprefix("export ").strip()
        if key and not os.getenv(key):
            os.environ[key] = value.strip().strip("\"'")


def main(argv: list[str] | None = None) -> int:
    import argparse
    import sys

    parser = argparse.ArgumentParser(description="Run one agent-to-agent conversation between two seed attendees.")
    parser.add_argument("a_id", nargs="?", default="R151")
    parser.add_argument("b_id", nargs="?", default="R153")
    parser.add_argument("--max-turns", type=int, default=8)
    parser.add_argument("--env-file", type=Path, help="read KEY=VALUE lines from this file (not printed)")
    args = parser.parse_args(argv)
    if args.env_file:
        load_env_file(args.env_file)
    if not os.getenv("ANTHROPIC_API_KEY"):
        print("ANTHROPIC_API_KEY is not set (pass --env-file backend/.env or export it).", file=sys.stderr)
        return 2
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    from app import agents, people
    attendees = {p.id: p for p in people.load_event_attendees(DEFAULT_EVENT.id)}
    missing = [pid for pid in (args.a_id, args.b_id) if pid not in attendees]
    if missing:
        print(f"Unknown id(s): {', '.join(missing)}. Available: {', '.join(sorted(attendees))}", file=sys.stderr)
        return 2
    pa, pb = attendees[args.a_id], attendees[args.b_id]
    names = {pa.id: pa.display_name or pa.id, pb.id: pb.display_name or pb.id}
    card_a, card_b = agents.build_card(pa), agents.build_card(pb)
    from app.agents import card_guard                       # same card copies as agents.converse uses
    card_a, card_b = (card_guard.as_data(card_guard.with_vault_ask(c)) for c in (card_a, card_b))
    t0 = time.monotonic()
    conv = converse(card_a, card_b, max_turns=args.max_turns,
                    on_turn=lambda t: print(f"\n[{names.get(t.speaker, t.speaker)}] {t.text}", flush=True))
    print(f"\n{len(conv.turns)} turns, model {conv.model}, tokens {conv.input_tokens} in + {conv.output_tokens} out, "
          f"{time.monotonic() - t0:.1f} s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
