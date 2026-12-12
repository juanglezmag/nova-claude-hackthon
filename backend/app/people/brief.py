"""Part 1. D9 (#55): the brief an attendee receives at the end of a run.

`build_brief` turns the run's MatchResults into a `contracts.Brief`: the top 3 to 5 people by score (low scores
included, with their reason), plus the Nova people found outside the event.

Only public fields go in: the verdict's `reasons` and `first_question` (the fields the live stream already shows,
runs.VERDICT_PUBLIC) and the other person's public profile (name, headline, interests, offers). Never the verdict's
`evidence` (quotes of the conversation, kept off the stream by Part 3) nor anything from an agent card or the vault
(`private_goal`, `dealbreakers`, `ask`, secrets): this module never reads them. Free text is scrubbed of contact
details and clipped.
"""
from __future__ import annotations

import re
from collections.abc import Iterable, Mapping

from app.contracts import Brief, BriefItem, MatchResult, OutsideItem, Person
from app.people.scrub import scrub_contact

MAX_ITEMS = 5
MAX_OUTSIDE = 3
LOW_SCORE = 50                  # below this the brief says it is a weak fit
WHY_MAX = 2                     # reasons shown as "why"
TOPICS_MAX = 3
REASON_WORDS = 22
QUESTION_WORDS = 22
TOPIC_WORDS = 12
NO_REASON = "Encaje bajo: la conversación no encontró un interés común claro."


class TalkItem(BriefItem):
    """A BriefItem plus what to talk about. Same contract fields; `topics` is only read by the email.
    Serialised as a plain BriefItem wherever a Brief goes through the API."""
    topics: list[str] = []
    refer: str = ""         # job fair (C10): "Puede recomendarte internamente en {company}" when they can refer


def refer_line(other: Person) -> str:
    """The job fair line for someone whose Person.extra says they can refer (staff of a company), else ""."""
    extra = other.extra or {}
    company = _clean(extra.get("company_name"), 8)
    return f"Puede recomendarte internamente en {company}" if extra.get("can_refer") is True and company else ""


def _words(text: str, n: int) -> str:
    """At most n words; adds an ellipsis when it cut."""
    w = text.split()
    return " ".join(w) if len(w) <= n else " ".join(w[:n]).rstrip(",;:.") + "…"


def _clean(text, n: int) -> str:
    return _words(scrub_contact(text if isinstance(text, str) else ""), n)


def _tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"\w+", text.lower()) if len(t) > 3}


def _overlap(theirs: list[str], mine: list[str]) -> list[str]:
    """Items of `theirs` that share a word with any of `mine`."""
    want = set().union(*(_tokens(m) for m in mine)) if mine else set()
    return [t for t in theirs if _tokens(t) & want]


def _topics(reasons: list[str], me: Person | None, other: Person) -> list[str]:
    """What to talk about: the reasons not shown as "why", then where their public offers meet my interests and
    the other way round. Falls back to what they offer."""
    out = [_clean(r, TOPIC_WORDS) for r in reasons[WHY_MAX:]]
    if me is not None:
        out += [f"Lo que ofrece: {_clean(o, TOPIC_WORDS)}" for o in _overlap(other.offers, me.interests)]
        out += [f"Lo que tú le puedes aportar: {_clean(o, TOPIC_WORDS)}" for o in _overlap(me.offers, other.interests)]
    if not any(out):
        out += [f"Lo que ofrece: {_clean(o, TOPIC_WORDS)}" for o in other.offers[:2]]
    seen: list[str] = []
    for t in out:
        if t and t not in seen:
            seen.append(t)
    return seen[:TOPICS_MAX]


def _index(people: Mapping[str, Person] | Iterable[Person]) -> Mapping[str, Person]:
    return people if isinstance(people, Mapping) else {p.id: p for p in people}


def _item(r: MatchResult, me: Person | None, other: Person) -> TalkItem:
    reasons = [x for x in (_clean(s, REASON_WORDS) for s in r.verdict.reasons) if x]
    why = reasons[:WHY_MAX] or [NO_REASON]
    if r.score < LOW_SCORE and why[0] != NO_REASON:
        why[0] = f"Encaje bajo. {why[0]}"
    return TalkItem(person_id=other.id, display_name=_clean(other.display_name, 8) or other.id,
                    headline=_clean(other.headline, 16), source=other.source, score=r.score, why=why,
                    first_question=_clean(r.verdict.first_question, QUESTION_WORDS),
                    conversation_id=r.conversation_id, topics=_topics(reasons, me, other), refer=refer_line(other))


def _outside(o) -> OutsideItem | None:
    """An outside entry: an OutsideItem, its dict (as the pipeline's shortlist event carries it) or a nova Person."""
    if isinstance(o, Person):
        if o.source != "nova":
            return None
        why = (o.extra or {}).get("why")
        o = {"person_id": o.id, "display_name": o.display_name, "headline": o.headline,
             "why": [why] if isinstance(why, str) else why if isinstance(why, list) else []}
    elif isinstance(o, OutsideItem):
        o = o.model_dump()
    if not isinstance(o, dict) or not o.get("person_id"):
        return None
    why = [x for x in (_clean(w, REASON_WORDS) for w in (o.get("why") or []) if isinstance(w, str)) if x][:WHY_MAX]
    return OutsideItem(person_id=str(o["person_id"]), display_name=_clean(o.get("display_name"), 8) or "Perfil de Nova",
                       headline=_clean(o.get("headline"), 16), why=why)


def build_brief(person_id: str, results: list[MatchResult], people: Mapping[str, Person] | Iterable[Person],
                outside: Iterable = ()) -> Brief:
    """The brief of `person_id`: up to MAX_ITEMS people by score (best first), then up to MAX_OUTSIDE from Nova.
    Results of other people, results with someone unknown, and real Nova people (never at the event) are skipped."""
    idx = _index(people)
    me = idx.get(person_id)
    items: list[BriefItem] = []
    seen: set[str] = set()
    for r in sorted((r for r in results if r.a_id == person_id), key=lambda r: r.score, reverse=True):
        other = idx.get(r.b_id)
        if other is None or other.source == "nova" or other.id in seen or other.id == person_id:
            continue
        items.append(_item(r, me, other))
        seen.add(other.id)
        if len(items) >= MAX_ITEMS:
            break
    out = [x for x in (_outside(o) for o in outside) if x is not None and x.person_id not in seen][:MAX_OUTSIDE]
    return Brief(person_id=person_id, items=items, outside=out)
