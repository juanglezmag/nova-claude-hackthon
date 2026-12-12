"""Two-call mediator. The scorer reads secrets and returns numbers; the writer never sees a vault object."""
from __future__ import annotations

import logging
import os
import re
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from app.contracts import AgentCard, Conversation
from app.interview.card import normalize
from app.matching import claude_client, vault

log = logging.getLogger(__name__)
PROMPTS = Path(__file__).parent / "prompts"
SCORE_PROMPTS = {"v2": "score.v2.md", "v3": "score.v3.md"}
DEFAULT_SCORE_PROMPT = "v3"  # v3 by default since the decide rule went to 60 / min 2 (#154); v2 with PART3_SCORE_PROMPT
WRITE_PROMPTS = {"v1": "write.v1.md", "v2": "write.v2.md", "v3": "write.v3.md"}
# v3 since #287: first_question is only the question (the web adds "Ask <other>: "), asked by the candidate to the stand,
# in the candidate's profile language. v2 (#203) or v1 with PART3_WRITE_PROMPT.
DEFAULT_WRITE_PROMPT = "v3"
# The opening question when the writer gives none, in the conversation's language (#267 F4).
DEFAULT_QUESTIONS = {"es": "¿En qué te estás centrando este trimestre?",
                     "en": "What are you focusing on this quarter?"}
DEFAULT_QUESTION = DEFAULT_QUESTIONS["es"]
# The opening question a candidate asks a stand (a company agent) when the writer gives none (#287).
STAND_QUESTIONS = {"es": "¿Qué perfiles estáis buscando ahora mismo?",
                   "en": "What profiles are you hiring for right now?"}
# Company agents on the stands are named "<Company> · <Team>" (#281): that whole name is the label, never its first word.
COMPANY_SEP = " · "
# A "no" with nothing public to say (#203), in the conversation's language.
NEUTRAL_NO_REASONS = {"es": "No hay un tema claro que os convenga tratar ahora",
                      "en": "There is no clear topic for you two to discuss right now"}
NEUTRAL_NO_REASON = NEUTRAL_NO_REASONS["es"]
_ES_WORDS = frozenset("que de el la los las y en un una es por con para pero mi tu su yo estoy busco tengo ya muy más también".split())
_EN_WORDS = frozenset("the and of to a in is for with but my your i am im looking have already very more also you".split())
MAX_ITEMS = 3


def conservative() -> dict:
    """Fresh fields for the verdict returned when the scorer fails."""
    return dict(value_for_a=0, value_for_b=0, dealbreaker_hit=False, outcome="no", evidence=[], first_question="", reasons=[])


def defang(text: str) -> str:
    """Data goes between tags in the prompt: neutralize angle brackets so it cannot close or open a tag."""
    return text.replace("<", "\u2039").replace(">", "\u203a")


class Score(BaseModel):
    value_for_a: int = Field(ge=0, le=5)
    value_for_b: int = Field(ge=0, le=5)
    dealbreaker_hit: bool
    outcome: Literal["yes", "yes_if", "no"]
    has_public_topic: bool


class Words(BaseModel):
    topic: str
    reasons: list[str]
    evidence: list[str]
    first_question: str


def _prompt(name: str) -> str:
    return (PROMPTS / name).read_text(encoding="utf-8")


def _bullets(items: list[str]) -> str:
    return "\n".join(f"- {i}" for i in items) or "- (none)"


def _identity(card: AgentCard) -> tuple[str, str]:
    """(first name, surname initial) from the platform store; ("", "") if unknown."""
    from app.platform.store import store

    p = store.people.get(card.person_id)
    words = (p.display_name or "").split() if p is not None else []
    if not words:
        return "", ""
    return words[0], (words[1][0] + "." if len(words) > 1 else "")


def display_label(card: AgentCard) -> str:
    """How the writer names a person: the first name from the platform store, else the public headline, else the id.
    A company agent ("Prosper AI · Hiring", #287) keeps its whole display name."""
    from app.platform.store import store

    p = store.people.get(card.person_id)
    name = " ".join((p.display_name or "").split()) if p is not None else ""
    if COMPANY_SEP in name:
        return name
    first, _ = _identity(card)
    if first:
        return first
    if p is not None and (p.headline or "").strip():
        return p.headline.strip()
    return card.person_id


def pair_labels(a: AgentCard, b: AgentCard) -> tuple[str, str]:
    """Both names for one pair. Same first name: add each surname initial ("Ana G." and "Ana R.") when there is one."""
    la, lb = display_label(a), display_label(b)
    if la.casefold() != lb.casefold():
        return la, lb
    (_, ia), (_, ib) = _identity(a), _identity(b)
    return (f"{la} {ia}" if ia else la), (f"{lb} {ib}" if ib else lb)


_PERSON_LABEL = re.compile(r"\b(?:[Pp]ersona|[Pp]erson)\s+([AB])\b")


def name_labels(text: str, name_a: str, name_b: str) -> str:
    """Replace "Persona A" / "Person B" with the two names (#203). Bare letters stay: "A Lucía le interesa", "plan B" and
    "Serie A" are ordinary words, and write.v2 already asks for names."""
    names = {"A": name_a, "B": name_b}
    return _PERSON_LABEL.sub(lambda m: names[m[1]], text)


# Person ids that can reach the writer's text: kit R###, simulated S###, hackathon H###, job fair JS##, QR/LinkedIn
# sign-ups "L" + 8 hex (main.py). An id is only replaced when the store knows the person.
_PERSON_ID = re.compile(r"\b(?:[RSH]\d{3}|JS\d{2}|L(?=[0-9a-f]*\d)[0-9a-f]{6,})\b")


def _label_for_id(pid: str) -> str:
    """display_label for a bare id; the id itself when the store does not know it."""
    return display_label(AgentCard(person_id=pid, summary="", wants=[], offers=[]))


def name_ids(text: str, names: dict[str, str]) -> str:
    """Replace raw person ids with names (#267 F4: "Ld5c2191a solo contrata..."). The pair's own ids use `names`
    (id -> name); any other known id gets its display label."""
    for pid, name in names.items():
        if pid and name:
            text = re.sub(rf"(?<![\w-]){re.escape(pid)}(?![\w-])", lambda _: name, text)
    return _PERSON_ID.sub(lambda m: _label_for_id(m[0]), text)


def _counts(text: str) -> tuple[int, int]:
    """(Spanish, English) signals in a text: common words, plus Spanish-only letters."""
    words = re.findall(r"[a-záéíóúñü]+", text.lower())
    es = sum(w in _ES_WORDS for w in words) + sum(ch in "ñ¿¡áéíóú" for w in words for ch in w)
    return es, sum(w in _EN_WORDS for w in words)


def conversation_language(conv: Conversation) -> str:
    """"es" or "en", from common words in the transcript; Spanish on a tie (the event is in Madrid)."""
    es, en = _counts(" ".join(t.text for t in conv.turns))
    return "en" if en > es else "es"


def text_language(text: str) -> str | None:
    """"es" or "en" from a person's own text; None when it gives no signal either way."""
    es, en = _counts(text)
    return "en" if en > es else "es" if es > en else None


def neutral_no_reason(conv: Conversation, lang: str | None = None) -> str:
    return NEUTRAL_NO_REASONS[lang if lang in NEUTRAL_NO_REASONS else conversation_language(conv)]


def default_question(conv: Conversation, lang: str | None = None, to_stand: bool = False) -> str:
    """The fallback opening question: in `lang` if given, else the conversation's; a candidate asks a stand what it hires."""
    lang = lang if lang in DEFAULT_QUESTIONS else conversation_language(conv)
    return (STAND_QUESTIONS if to_stand else DEFAULT_QUESTIONS)[lang]


def is_stand(pid: str) -> bool:
    """A stand of the person's event (EventRecord.stands, set by the organiser; read only) or a company agent, whose
    display name is "<Company> · <Team>" (#281). False when the platform cannot tell."""
    from app.platform.store import store

    p = store.people.get(pid)
    if p is not None and COMPANY_SEP in " ".join((p.display_name or "").split()):
        return True
    try:
        from app.platform import events

        rec = events.record(events.event_of(pid))
    except Exception:
        log.warning("is_stand: could not read the event; treated as not a stand", exc_info=True)
        return False
    return bool(rec is not None and rec.stands and pid in rec.stands)


def stand_of(a: AgentCard, b: AgentCard) -> str | None:
    """The stand's person id when exactly one side of the pair is a stand (a candidate and a company); else None."""
    sa, sb = is_stand(a.person_id), is_stand(b.person_id)
    return (a.person_id if sa else b.person_id) if sa != sb else None


def profile_language(card: AgentCard) -> str | None:
    """The language the person joined in (#287), from what they gave themselves and never from a transcript: the
    language their agent declared (Person.extra["language"]), else their latest interview's, else the language of their
    CV, headline and public card. None when none of them tells."""
    from app.platform.store import store

    p = store.people.get(card.person_id)
    declared = str((p.extra or {}).get("language") or "").strip().lower()[:2] if p is not None else ""
    if declared in ("es", "en"):
        return declared
    try:
        from app.interview.routes import language_of

        said = language_of(card.person_id)
    except Exception:
        log.warning("profile_language: could not read interviews", exc_info=True)
        said = None
    if said in ("es", "en"):
        return said
    own = " ".join([p.cv_text, p.headline, *p.interests, *p.offers] if p is not None else [])
    return text_language(f"{own} {card_public_text(card)}")


def brief_language(conv: Conversation, a: AgentCard, b: AgentCard, stand: str | None = None) -> str:
    """One language per brief. Candidate and stand: the candidate's profile language (an agent opening with "Hola." must
    not decide it). Otherwise, or when the profile does not tell, the conversation's language as before."""
    if stand is not None:
        candidate = b if stand == a.person_id else a
        lang = profile_language(candidate)
        if lang:
            return lang
    return conversation_language(conv)


# "Lucía could ask Marco: ", "Lucía podría preguntar a Marco: ", "Ask Marco: ", "Pregúntale a Marco: " at the start of a
# first_question (#287): the brief shows only the question, the web adds "Ask <other>: ". Names may hold " · ".
_ASK_PREFIX = re.compile(
    r"^\s*(?:[^:?¿!\n]{1,80}?\s(?:could|can|might|should|may)\s+ask(?:\s[^:?¿!\n]{1,80})?"
    r"|[^:?¿!\n]{1,80}?\s(?:podría|puede|podrían|pueden|debería)\s+preguntar(?:le)?(?:\s[^:?¿!\n]{1,80})?"
    r"|ask(?:\s[^:?¿!\n]{1,80})?|preg[uú]nta(?:le)?(?:\s[^:?¿!\n]{1,80})?)\s*:\s*",
    re.IGNORECASE)


def strip_ask_prefix(text: str) -> str:
    """The question alone, without a leading "X could ask Y:" / "X podría preguntar a Y:" / "Ask Y:"."""
    return _ASK_PREFIX.sub("", text, count=1).strip()


def card_public_text(card: AgentCard) -> str:
    """What the person's own card shows to everyone: a secret marker found here is not a secret any more (#267 F4)."""
    return " ".join([card.summary, *card.wants, *card.offers, card.style or ""])


def public_card(card: AgentCard, ask: list[str], name: str = "") -> str:
    """Public fields plus the ask items' text. Never private_goal or dealbreakers. `name` only for the writer."""
    first = f"name: {name}\n" if name else ""
    return defang(f"person: {card.person_id}\n{first}summary: {card.summary}\nwants:\n{_bullets(card.wants)}\n"
                  f"offers:\n{_bullets(card.offers)}\nstyle: {card.style or '(none)'}\nshared when asked:\n{_bullets(ask)}")


def transcript_text(conv: Conversation) -> str:
    lines = [f"[{t.speaker}] {t.text}" for t in conv.turns]
    return defang("\n".join(lines))


def debrief_text(conv: Conversation) -> str:
    """Each agent's post-call answers as `person_id: key=value` lines. Scorer only: it is private to each side."""
    debrief = getattr(conv, "debrief", None)  # Part 2 may add it: person_id -> {key: value}
    if not isinstance(debrief, dict):
        return ""
    lines = []
    for pid, answers in debrief.items():
        if isinstance(answers, dict):
            lines.extend(f"{pid}: {k}={' '.join(str(v).split())}" for k, v in answers.items())
        else:
            lines.append(f"{pid}: {' '.join(str(answers).split())}")
    return defang("\n".join(lines))


def _ask_texts(card: AgentCard, use_vault: bool = True) -> list[str]:
    """The card's own `ask` tier (Part 2, from Person.extra["ask"]) when it has one, else the vault's ask items."""
    if card.ask:
        return list(card.ask)
    entry = vault.get(card.person_id) if use_vault else None
    return [i.text for i in entry.ask] if entry else []


def said_in(texts: list[str], conv: Conversation, speaker: str) -> list[str]:
    """The texts whose normalized form appears, on word boundaries, inside one turn spoken by `speaker`."""
    turns = [f" {normalize(t.text)} " for t in conv.turns if t.speaker == speaker]
    return [t for t in texts if (n := normalize(t)) and any(f" {n} " in turn for turn in turns)]


def writer_input(public_a: str, public_b: str, transcript: str, outcome: str = "", asker: str = "",
                 answerer: str = "", language: str = "") -> str:
    """Built from public strings only: no vault object can reach the writer. `outcome` is only "no" or empty: the
    scorer's verdict, never its reasons. write.v3 (#287): `asker` and `answerer` (names) when the first question has a
    direction (a candidate asks a stand), `language` ("es"/"en") when the brief's language is fixed."""
    public_a, public_b, transcript = defang(public_a), defang(public_b), defang(transcript)
    out = f"<card_a>\n{public_a}\n</card_a>\n<card_b>\n{public_b}\n</card_b>\n<transcript>\n{transcript}\n</transcript>"
    if asker and answerer:
        out += f"\n<question_from>{defang(asker)}</question_from>\n<question_to>{defang(answerer)}</question_to>"
    if language in LANGUAGE_NAMES:
        out += f"\n<language>{LANGUAGE_NAMES[language]}</language>"
    return out + ("\n<outcome>no</outcome>" if outcome == "no" else "")


LANGUAGE_NAMES = {"es": "Spanish", "en": "English"}


def _private_notes(card: AgentCard, entry: "vault.VaultEntry | None") -> str:
    secrets = [i.text for i in entry.secrets] if entry else []
    avoid = list(entry.do_not_tell) if entry else []
    return defang(f"private goal: {card.private_goal or '(none)'}\ndealbreakers:\n{_bullets(card.dealbreakers)}\n"
                  f"secrets:\n{_bullets(secrets)}\ndo not tell:\n{_bullets(avoid)}")


def scorer_input(conv: Conversation, a: AgentCard, b: AgentCard, use_vault: bool = True) -> str:
    ea = vault.get(a.person_id) if use_vault else None
    eb = vault.get(b.person_id) if use_vault else None
    ask_a, ask_b = _ask_texts(a, use_vault), _ask_texts(b, use_vault)
    out = f"<card_a>\n{public_card(a, ask_a)}\n</card_a>\n<card_b>\n{public_card(b, ask_b)}\n</card_b>\n"
    out += f"<private_a>\n{_private_notes(a, ea)}\n</private_a>\n<private_b>\n{_private_notes(b, eb)}\n</private_b>\n"
    out += f"<transcript>\n{transcript_text(conv)}\n</transcript>"
    debrief = debrief_text(conv)
    return out + (f"\n<debrief>\n{debrief}\n</debrief>" if debrief else "")


def score_prompt_version() -> str:
    """PART3_SCORE_PROMPT picks the scorer prompt (v2 or v3, #154). Unknown values fall back to the default."""
    raw = (os.getenv("PART3_SCORE_PROMPT") or DEFAULT_SCORE_PROMPT).strip().lower()
    if raw not in SCORE_PROMPTS:
        log.warning("unknown PART3_SCORE_PROMPT, using %s", DEFAULT_SCORE_PROMPT)
        return DEFAULT_SCORE_PROMPT
    return raw


def score_pair(conv: Conversation, a: AgentCard, b: AgentCard, use_vault: bool = True) -> Score:
    """Sonnet. Reads both cards, private notes and secrets (if use_vault) and the transcript. Numbers only."""
    prompt = _prompt(SCORE_PROMPTS[score_prompt_version()])
    return claude_client.ask(claude_client.SONNET, prompt, scorer_input(conv, a, b, use_vault), Score)


def write_prompt_version() -> str:
    """PART3_WRITE_PROMPT picks the writer prompt (v1, v2 #203 or v3 #287). Unknown values fall back to the default."""
    raw = (os.getenv("PART3_WRITE_PROMPT") or DEFAULT_WRITE_PROMPT).strip().lower()
    if raw not in WRITE_PROMPTS:
        log.warning("unknown PART3_WRITE_PROMPT, using %s", DEFAULT_WRITE_PROMPT)
        return DEFAULT_WRITE_PROMPT
    return raw


def write_pair(conv: Conversation, a: AgentCard, b: AgentCard, outcome: str = "", stand: str | None = None,
               language: str = "") -> Words:
    """Sonnet. Public cards with first names, ask items their owner actually said, and the transcript. Never a vault
    object, secret, private note or an ask item that was not said (the other side never shared it).
    outcome="no" asks for the public reasons not to meet now, on Haiku: one or two short lines need no Sonnet.
    write.v3 only (#287): `stand` (the stand's person id) makes the first question go from the candidate to the stand,
    and `language` fixes the brief's language. Both default to the v2 behaviour."""
    ask_a, ask_b = said_in(_ask_texts(a), conv, a.person_id), said_in(_ask_texts(b), conv, b.person_id)
    name_a, name_b = pair_labels(a, b)
    version = write_prompt_version()
    asker = answerer = ""
    if version == "v3" and stand in (a.person_id, b.person_id):
        asker, answerer = (name_b, name_a) if stand == a.person_id else (name_a, name_b)
    user = writer_input(public_card(a, ask_a, name_a), public_card(b, ask_b, name_b), transcript_text(conv), outcome,
                        asker, answerer, language if version == "v3" else "")
    model = claude_client.HAIKU if outcome == "no" else claude_client.SONNET
    return claude_client.ask(model, _prompt(WRITE_PROMPTS[version]), user, Words)


def quotes_in_transcript(quotes: list[str], conv: Conversation) -> list[str]:
    """Quotes found verbatim (normalized, on word boundaries) in a turn's text."""
    turns = [f" {normalize(t.text)} " for t in conv.turns]
    out = []
    for q in quotes:
        n = normalize(q)
        if n and any(f" {n} " in t for t in turns):
            out.append(q)
    return out
