"""Part 3. Matching. Replace the stubs, keep the signatures. decide() stays in plain code."""
from __future__ import annotations

from app.contracts import AgentCard, Conversation, MatchResult, Verdict
from app.matching import vault
from app.matching.claude_client import LLMError
from app.matching.leak import scrub
from app.matching.shortlisting import Pick, Picks, hard_excluded, heuristic_shortlist, shortlist, shortlist_with_stands  # noqa: F401
from app.matching.mediator import (MAX_ITEMS, Score, DEFAULT_QUESTION, brief_language, card_public_text,  # noqa: F401
                                   conservative, default_question, name_ids, name_labels, neutral_no_reason, pair_labels,
                                   quotes_in_transcript, score_pair, stand_of, strip_ask_prefix, write_pair)

MATCH_THRESHOLD = 60  # was 65; lowered after measuring (#154): a 3/3 pair worth meeting scored 60 and was dropped
MIN_SIDE_VALUE = 2  # was 3; a one-sided pair (4/2) can match when the giving side explicitly offers the help
MAX_MATCHES_PER_RUN = 3  # top_matches keeps at most this many per run


def judge(conv: Conversation, a: AgentCard, b: AgentCard) -> Verdict:
    """Two calls. The scorer reads secrets and returns numbers; the writer sees public data only.
    #287: with a stand on one side, the first question goes from the candidate to the stand and the whole brief is in
    the candidate's profile language; first_question is only the question (the web adds "Ask <other>: ")."""
    ids = (a.person_id, b.person_id)
    try:
        sc = score_pair(conv, a, b)
    except LLMError:
        return build_verdict(*ids, conservative())  # reasons=[]: pipeline._fallback_verdict reads it as a failure
    fields = score_fields(sc)
    entries = [e for e in (vault.get(a.person_id), vault.get(b.person_id)) if e]
    names = pair_labels(a, b)
    by_id = (names, dict(zip(ids, names)))
    own = {a.person_id: card_public_text(a), b.person_id: card_public_text(b)}  # never scrub what a person made public
    stand = stand_of(a, b)
    lang = brief_language(conv, a, b, stand)
    fixed = lang if stand else ""  # only a candidate-stand brief tells the writer its language; others follow the transcript
    if sc.outcome == "no":
        fields["reasons"] = _no_reasons(conv, a, b, by_id, entries, own, stand, lang, fixed)
        return build_verdict(*ids, fields, rejected=True)
    fallback = default_question(conv, lang, to_stand=stand is not None)
    fields["first_question"] = fallback
    if not sc.has_public_topic:
        return build_verdict(*ids, fields)
    try:
        words = write_pair(conv, a, b, stand=stand, language=fixed)
    except LLMError:  # keep the score; no reasons, default question
        return build_verdict(*ids, fields)
    topic = scrub(_named([words.topic], by_id), entries, own)  # reasons[0] is the topic only if it survives
    fields["reasons"] = (topic + scrub(_named(words.reasons, by_id), entries, own))[:MAX_ITEMS]
    fields["evidence"] = scrub(quotes_in_transcript(words.evidence, conv), entries, own)[:MAX_ITEMS]
    question = [q for q in map(strip_ask_prefix, _named([words.first_question], by_id)) if q]
    fields["first_question"] = (scrub(question, entries, own) or [fallback])[0]
    return build_verdict(*ids, fields)


def _named(texts: list[str], by_id: tuple[tuple[str, str], dict[str, str]]) -> list[str]:
    """Non-empty texts with A/B labels (#203) and raw person ids (#267 F4) replaced by the names. `by_id` is
    ((name_a, name_b), {a_id: name_a, b_id: name_b})."""
    (name_a, name_b), names = by_id
    return [name_ids(name_labels(t, name_a, name_b), names) for t in texts if t and t.strip()]


def _no_reasons(conv: Conversation, a: AgentCard, b: AgentCard, by_id: tuple, entries: list,
                own: dict[str, str], stand: str | None = None, lang: str | None = None,
                fixed: str = "") -> list[str]:
    """A "no" always carries at least one reason (#203): public ones from the writer, after the leak filter, else a fixed
    neutral line in the brief's language (#287), else the conversation's. Haiku writes them. The writer still sees public data only; it learns the outcome, never the scorer's reasons."""
    try:
        words = write_pair(conv, a, b, outcome="no", stand=stand, language=fixed)
    except LLMError:
        return [neutral_no_reason(conv, lang)]
    return scrub(_named(words.reasons, by_id), entries, own)[:MAX_ITEMS] or [neutral_no_reason(conv, lang)]


def score_fields(sc: Score) -> dict:
    """Verdict fields from a scorer result, with no text yet."""
    return dict(value_for_a=sc.value_for_a, value_for_b=sc.value_for_b, dealbreaker_hit=sc.dealbreaker_hit,
                outcome=sc.outcome, evidence=[], first_question="", reasons=[])


def build_verdict(a_id: str, b_id: str, fields: dict, rejected: bool = False) -> Verdict:
    """The single place a Verdict is built (judge and the eval). `rejected` is the scorer's "no".

    `outcome` is always passed explicitly, so `decide` reads it as the scorer's opinion and not as the default."""
    fields = dict(fields)
    if rejected:
        fields["outcome"] = "no"
    fields.setdefault("outcome", "no")
    return Verdict(a_id=a_id, b_id=b_id, **fields)


def decide(v: Verdict, conversation_id: str) -> MatchResult:
    """Deterministic rule: a match if the scorer did not say "no", no dealbreaker was hit, each side gets at least
    MIN_SIDE_VALUE and (a + b) * 10 >= MATCH_THRESHOLD. Scorer v3 gives the giving side a 2 only when it explicitly
    offers that help, so a one-sided 4/2 pair is a real offer, not a polite maybe."""
    score = round((v.value_for_a + v.value_for_b) * 10)
    # An outcome left at its default is "no opinion" (fakes, older callers); only an explicit "no" rejects.
    rejected = "outcome" in v.model_fields_set and v.outcome == "no"
    is_match = (not rejected) and (not v.dealbreaker_hit) and min(v.value_for_a, v.value_for_b) >= MIN_SIDE_VALUE and score >= MATCH_THRESHOLD
    return MatchResult(a_id=v.a_id, b_id=v.b_id, is_match=is_match, score=score, verdict=v, conversation_id=conversation_id)


def top_matches(results: list[MatchResult], k: int = MAX_MATCHES_PER_RUN) -> list[MatchResult]:
    """The k best matches of one run: is_match only, by score, then by the larger side's value (a 5/2 pair, where one
    person gets exactly what they need, beats a 4/3 one). Stable: input order breaks full ties. A cap, never a quota:
    a run with no match returns []."""
    def key(r: MatchResult) -> tuple[int, int]:
        return r.score, max(r.verdict.value_for_a, r.verdict.value_for_b)

    return sorted((r for r in results if r.is_match), key=key, reverse=True)[:max(0, k)]
