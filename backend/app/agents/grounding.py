"""Part 2, A2. Grounding check for agent turns: every claim an agent makes must trace to its own card.

`claims(text)` pulls the checkable claims out of one turn, conservatively (precision over recall): numbers with
context (years of experience, amounts with a currency or k/M, percentages, counts such as "3 startups") and proper
names (capitalised words not at the start of a sentence and not in a small ES + EN common-word list).

`unsupported(text, card, context_texts)` keeps the claims found neither in the speaker's public card fields (summary,
wants, offers, style, ask) nor in `context_texts` (the other agent's earlier turns: repeating the other side is fine)
nor in the event name and city (they are in the agent's prompt). It never reads `private_goal` or `dealbreakers`:
they are not in the agent's prompt, so a claim that only they back is unsupported too.

`converse` counts the unsupported claims per conversation (`flags_for(conv_id)`) and, with PART2_GROUNDING=regen,
regenerates a flagged turn once. Nothing here logs text.
"""
from __future__ import annotations

import re
import threading
from collections import OrderedDict

from app.contracts import DEFAULT_EVENT, AgentCard

MODES = ("flag", "regen", "off")
DEFAULT_MODE = "flag"
REGEN_MARK = "[grounding]"
INSTRUCTION = "Only state facts that are in your card"
MAX_STORE = 2000

# ---- numbers -------------------------------------------------------------------------------------

_NUM = r"\d+(?:[.,]\d+)*"
_MULT = r"(?:k|mil|millones|millón|millon|million|millions|bn|billion|m)"
_CUR_POST = r"(?:€|\$|£|eur|euros?|usd|dólares|dolares|dollars?|libras|pounds?)"
_LB = r"(?<![\w.,:€$£])"   # not inside a word, a decimal, a time or after a currency sign (handled by _MONEY_PRE)
_I = re.IGNORECASE

_NUMBER_PATTERNS = [
    re.compile(rf"{_LB}{_NUM}\s?(?:%|por\s+ciento\b|percent\b|per\s+cent\b)", _I),
    re.compile(rf"[€$£]\s?{_NUM}(?:\s?{_MULT}\b)?", _I),
    re.compile(rf"{_LB}{_NUM}(?:\s?{_MULT})?\s?{_CUR_POST}(?!\w)", _I),
    re.compile(rf"{_LB}{_NUM}\s?(?:[kK]|M|mil|millones|millón|millon|million|millions|bn|billion)\b"),
    re.compile(rf"{_LB}{_NUM}\s?\+?\s?(?:años|año|anos|ano|years?|yrs?)\b", _I),
]
_COUNT = re.compile(rf"{_LB}({_NUM})\+?\s+([^\W\d_]{{3,}})(?![:\w])")
_SUPPORT_NUM = re.compile(rf"(?<![\w.,]){_NUM}(?:\s?({_MULT})\b)?", _I)

# Words after a number that do not make a checkable count (scheduling, connectors).
_NOT_COUNT_NOUNS = frozenset("""
min mins minuto minutos minute minutes hora horas hour hours hrs segundo segundos second seconds
del los las una uno unos unas por para con sin que the and for with from per pero but
""".split())

_MULTIPLIER = {"k": 1e3, "mil": 1e3, "m": 1e6, "millones": 1e6, "millón": 1e6, "millon": 1e6, "million": 1e6,
               "millions": 1e6, "bn": 1e9, "billion": 1e9}

_NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "uno": 1, "una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8,
    "nueve": 9, "diez": 10,
}

# ---- names ---------------------------------------------------------------------------------------

_WORD = re.compile(r"[^\W\d_][\w'’\-]*")
_SENTENCE_BREAK = set(".!?:;¿¡\"“”«»()[]*-–—•#>")
_CONNECTORS = frozenset({"de", "del", "of"})

# Capitalised words that are not claims: pronouns, greetings, yes/no, titles and common job or business acronyms.
COMMON = frozenset("""
i i'm yo you tu tú usted we nosotros he she they it ella el él ellos
ok okay vale yes no si sí hola hi hello hey gracias thanks thank perfecto perfect genial great cool claro sure
buenas buenos dear estimado estimada
mr mrs ms dr sr sra srta don doña
ai ia ml llm llms gpt cto ceo cfo coo cpo cmo vp pm pms mvp b2b b2c saas api apis ux ui hr rrhh kpi kpis okr okrs
qa devops pyme pymes startup startups linkedin email mail whatsapp internet web online pdf cv faq
""".split())


def _strip_possessive(tok: str) -> str:
    return re.sub(r"['’](s|m|d|ll|ve|re|t)$", "", tok, flags=_I)


def _norm(text: str) -> str:
    from app.agents.conversation import normalize
    return normalize(text)


def _is_sentence_start(text: str, start: int) -> bool:
    i = start - 1
    saw_newline = False
    while i >= 0 and text[i].isspace():
        saw_newline = saw_newline or text[i] == "\n"
        i -= 1
    return i < 0 or saw_newline or text[i] in _SENTENCE_BREAK


def _name_claims(text: str) -> list[str]:
    tokens = list(_WORD.finditer(text))
    out: list[str] = []
    run: list[str] = []          # current name, possibly with a trailing connector
    prev_end = None

    def flush():
        while run and run[-1].lower() in _CONNECTORS:
            run.pop()
        if run:
            out.append(" ".join(run))
        run.clear()

    for m in tokens:
        tok = _strip_possessive(m.group(0)).strip("-'’")
        gap = text[prev_end:m.start()] if prev_end is not None else None
        joined = gap is not None and gap.strip() == "" and "\n" not in gap
        prev_end = m.end()
        if not joined:
            flush()
        if _is_sentence_start(text, m.start()):
            flush()
            continue
        low = tok.lower()
        if run and low in _CONNECTORS and joined:
            run.append(tok)
            continue
        if len(tok) < 2 or not tok[0].isupper() or low in COMMON or _norm(tok) in COMMON:
            flush()
            continue
        run.append(tok)
    flush()
    return out


def _number_claims(text: str) -> list[str]:
    taken: list[tuple[int, int]] = []
    found: list[tuple[int, str]] = []

    def free(a: int, b: int) -> bool:
        return all(b <= x or a >= y for x, y in taken)

    for pat in _NUMBER_PATTERNS:
        for m in pat.finditer(text):
            if free(m.start(), m.end()):
                taken.append((m.start(), m.end()))
                found.append((m.start(), m.group(0)))
    for m in _COUNT.finditer(text):
        noun = m.group(2).lower()
        if noun in _NOT_COUNT_NOUNS or not free(m.start(), m.end()):
            continue
        taken.append((m.start(), m.end()))
        found.append((m.start(), m.group(0)))
    return [" ".join(s.split()) for _, s in sorted(found)]


def _typed_claims(text: str) -> list[tuple[str, str]]:
    """(kind, claim) pairs, numbers first then names, deduplicated by normalised form."""
    seen: set[str] = set()
    out: list[tuple[str, str]] = []
    for kind, items in (("number", _number_claims(text or "")), ("name", _name_claims(text or ""))):
        for item in items:
            key = _norm(item)
            if key and key not in seen:
                seen.add(key)
                out.append((kind, item))
    return out


def claims(text: str) -> list[str]:
    """Checkable claims in one turn: numbers with context, then proper names. Conservative on purpose."""
    return [c for _, c in _typed_claims(text)]


# ---- support -------------------------------------------------------------------------------------

def _value(num: str) -> float | None:
    s = num
    if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", s):
        s = re.sub(r"[.,]", "", s)
    else:
        s = s.replace(",", ".")
        if s.count(".") > 1:
            s = s.replace(".", "")
    try:
        return round(float(s), 6)
    except ValueError:
        return None


def _support_values(text: str) -> set[float]:
    """Every number in the text, with and without its multiplier (500k counts as 500 and 500000), plus 1-10 words."""
    values: set[float] = set()
    for m in _SUPPORT_NUM.finditer(text):
        v = _value(re.match(_NUM, m.group(0)).group(0))
        if v is None:
            continue
        values.add(v)
        if m.group(1):
            values.add(round(v * _MULTIPLIER.get(m.group(1).lower(), 1), 6))
    for w in _norm(text).split():
        if w in _NUMBER_WORDS:
            values.add(float(_NUMBER_WORDS[w]))
    return values


def _claim_value(claim: str) -> float | None:
    m = re.search(rf"({_NUM})(?:\s?({_MULT})\b)?", claim, _I)
    if not m:
        return None
    v = _value(m.group(1))
    if v is None:
        return None
    mult = (m.group(2) or "").lower()
    return round(v * _MULTIPLIER.get(mult, 1), 6)


def public_text(card: AgentCard) -> str:
    """The card fields the agent sees in its prompt, joined. Never private_goal, never dealbreakers."""
    from app.agents.conversation import own_card_data
    d = own_card_data(card)
    return " ".join([d["summary"], d["style"], *d["wants"], *d["offers"], *d["ask"]])


def unsupported(text: str, card: AgentCard, context_texts: list[str] | tuple[str, ...] = ()) -> list[str]:
    """The claims of `text` that neither the speaker's public card, the other agent's earlier turns nor the event
    name and city back."""
    typed = _typed_claims(text)
    if not typed:
        return []
    support = " \n ".join([public_text(card), *[t or "" for t in context_texts], DEFAULT_EVENT.name, DEFAULT_EVENT.city])
    words = set(_norm(support).split())
    values = _support_values(support)
    out = []
    for kind, claim in typed:
        if kind == "number":
            v = _claim_value(claim)
            ok = v is not None and v in values
        else:
            parts = [w for w in _norm(claim).split() if w not in _CONNECTORS]
            ok = bool(parts) and all(w in words for w in parts)
        if not ok:
            out.append(claim)
    return out


# ---- regeneration --------------------------------------------------------------------------------

def _private_words(card: AgentCard) -> set[str]:
    from app.agents.conversation import STOPWORDS
    raw = " ".join([card.private_goal or "", *(card.dealbreakers or [])])
    return {w for w in _norm(raw).split() if w not in STOPWORDS}


def instruction(bad: list[str], card: AgentCard) -> str:
    """The extra user-side line for a regenerated turn. Claims that share a word with private_goal or the
    dealbreakers are left out of the list, so no private text ever goes into a prompt."""
    private = _private_words(card)
    listed = [c for c in bad if not (set(_norm(c).split()) & private)]
    tail = ", ".join(listed) if listed else "anything that is not in your card"
    return f"{REGEN_MARK} {INSTRUCTION}; remove: {tail}. Rewrite your turn with the same intent."


def with_instruction(messages: list[dict], line: str) -> list[dict]:
    """A copy of the messages with `line` appended to the last user message (roles keep alternating)."""
    msgs = [dict(m) for m in messages]
    if msgs and msgs[-1]["role"] == "user":
        msgs[-1]["content"] = f"{msgs[-1]['content']}\n\n{line}"
    else:
        msgs.append({"role": "user", "content": line})
    return msgs


def is_regen(messages: list[dict]) -> bool:
    """True if the last user message carries the regeneration line (outside any <other_agent> block)."""
    if not messages or messages[-1].get("role") != "user":
        return False
    content = str(messages[-1].get("content", ""))
    return REGEN_MARK in content.rsplit("</other_agent>", 1)[-1]


def mode() -> str:
    import os
    m = os.getenv("PART2_GROUNDING", "").strip().lower()
    return m if m in MODES else DEFAULT_MODE


# ---- per-conversation counts ---------------------------------------------------------------------

_lock = threading.Lock()
_flags: OrderedDict[str, int] = OrderedDict()


def record(conv_id: str, n: int) -> None:
    with _lock:
        _flags[conv_id] = int(n)
        _flags.move_to_end(conv_id)
        while len(_flags) > MAX_STORE:
            _flags.popitem(last=False)


def flags_for(conv_id: str) -> int:
    """Unsupported claims left in the final turns of that conversation; 0 if unknown (or grounding was off)."""
    with _lock:
        return _flags.get(conv_id, 0)
