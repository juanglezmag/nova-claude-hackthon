"""Interview script: required topics, timing and the interviewer prompt (shared by text and voice)."""
from __future__ import annotations

import logging
import os

from pydantic import BaseModel


class Topic(BaseModel):
    id: str
    question: dict[str, str]


TOPICS: list[Topic] = [
    Topic(id="goal_now", question={
        "es": "¿Qué buscas de verdad ahora mismo, en tu trabajo o en los eventos?",
        "en": "What are you really looking for right now, at work or at events?"}),
    # Each question stands alone (#321): the person may read it with nothing before it.
    Topic(id="timing", question={
        "es": "¿Para cuándo te gustaría que pasara?",
        "en": "By when would you like this to happen?"}),
    Topic(id="who_must_not_know", question={
        "es": "¿Hay alguien, por ejemplo en tu empresa, que no debería enterarse de esto?",
        "en": "Is there anyone, for example at your company, who should not find out about this?"}),
    Topic(id="what_you_offer", question={
        "es": "¿Qué puedes ofrecer tú a las personas que conozcas en el evento?",
        "en": "What can you offer the people you meet at the event?"}),
    Topic(id="how_to_approach", question={
        "es": "¿Cómo prefieres que te contacten las personas que quieran conocerte?",
        "en": "How do you like to be approached by people who want to meet you?"}),
]

OPENING = {
    "es": "Te haré unas pocas preguntas y, antes de guardar nada, revisarás tú la ficha resultante.",
    "en": "I will ask you a few questions and you will review the resulting card before anything is saved.",
}
CLOSING = {
    "es": "Gracias, con esto tengo lo necesario; ahora revisa tu ficha antes de guardarla.",
    "en": "Thanks, that is all I need; now review your card before it is saved.",
}

log = logging.getLogger(__name__)


def _seconds() -> int:
    raw = os.getenv("INTERVIEW_SECONDS", "360")
    try:
        n = int(raw)
        if n > 0:
            return n
    except ValueError:
        pass
    log.warning("INTERVIEW_SECONDS is not a positive integer, using 360")
    return 360


TOTAL_SECONDS = _seconds()
HARD_CAP_SECONDS = TOTAL_SECONDS + 60


def _required() -> list[str]:
    known = [t.id for t in TOPICS]
    raw = [s.strip() for s in os.getenv("INTERVIEW_TOPICS", "").split(",") if s.strip()]
    unknown = [t for t in raw if t not in known]
    if unknown:
        log.warning("INTERVIEW_TOPICS has unknown topics, ignored: %s", ", ".join(unknown))
    chosen = [t for t in known if t in raw]
    return chosen or known


REQUIRED: list[str] = _required()


def script_prompt(language: str, mode: str = "text") -> str:
    lang = "Spanish" if language == "es" else "English"
    topics = "\n".join(f"{n}. {t.id}: {t.question[language if language in ('es', 'en') else 'es']}"
                       for n, t in enumerate((t for t in TOPICS if t.id in REQUIRED), 1))
    return (
        f"You interview a person for a networking event. Speak {lang}. Ask the required topics in this order:\n"
        f"{topics}\n"
        "Rules: one question per turn; at most two follow-ups per topic; start each turn with a short neutral "
        "reaction; never judge the answers; never mention tiers, cards or privacy levels. "
        f"When every topic is covered say the closing line ({CLOSING['es' if language == 'es' else 'en']}) "
        + ("and then call end_interview." if mode == "voice" else "and stop: that line ends the interview.")
    )


def reaction_prompt(language: str) -> str:
    """Text interview (#267 F6): the code picks the next topic, Haiku only writes the short reaction before it."""
    lang = "Spanish" if language == "es" else "English"
    return (
        f"You interview a person for a networking event. Write in {lang} one short neutral reaction (at most 12 words) "
        "to the person's last answer, for example 'Entendido.' or 'Thanks, noted.'. Return it as `question`. "
        "Do not ask anything: the next question is added after your reaction. Never judge the answer; never mention "
        "tiers, cards or privacy levels."
    )


def can_end(started_at: float, now: float, user_turns: int) -> bool:
    return user_turns >= len(REQUIRED) or now - started_at >= HARD_CAP_SECONDS
