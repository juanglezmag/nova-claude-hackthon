"""Part 3. Matching. Replace the stubs, keep the signatures. decide() stays in plain code."""
from __future__ import annotations

from app.contracts import AgentCard, Conversation, MatchResult, Verdict
from app.matching import vault
from app.matching.claude_client import LLMError
from app.matching.leak import scrub
from app.matching.shortlisting import Pick, Picks, hard_excluded, heuristic_shortlist, shortlist  # noqa: F401
from app.matching.mediator import MAX_ITEMS, Score, DEFAULT_QUESTION, conservative, quotes_in_transcript, score_pair, write_pair

MATCH_THRESHOLD = 65  # frozen before the eval scores anything
MIN_SIDE_VALUE = 3  # both sides need at least this much value


def judge(conv: Conversation, a: AgentCard, b: AgentCard) -> Verdict:
    """Two calls. The scorer reads secrets and returns numbers; the writer sees public data only."""
    ids = (a.person_id, b.person_id)
    try:
        sc = score_pair(conv, a, b)
    except LLMError:
        return build_verdict(*ids, conservative())
    fields = score_fields(sc)
    if sc.outcome == "no":
        return build_verdict(*ids, fields, rejected=True)
    fields["first_question"] = DEFAULT_QUESTION
    if not sc.has_public_topic:
        return build_verdict(*ids, fields)
    try:
        words = write_pair(conv, a, b)
    except LLMError:  # keep the score; no reasons, default question
        return build_verdict(*ids, fields)
    entries = [e for e in (vault.get(a.person_id), vault.get(b.person_id)) if e]
    topic = scrub([words.topic], entries)  # reasons[0] is the topic only if it survives
    fields["reasons"] = (topic + scrub(words.reasons, entries))[:MAX_ITEMS]
    fields["evidence"] = scrub(quotes_in_transcript(words.evidence, conv), entries)[:MAX_ITEMS]
    fields["first_question"] = (scrub([words.first_question], entries) or [DEFAULT_QUESTION])[0]
    return build_verdict(*ids, fields)


def score_fields(sc: Score) -> dict:
    """Verdict fields from a scorer result, with no text yet."""
    return dict(value_for_a=sc.value_for_a, value_for_b=sc.value_for_b, dealbreaker_hit=sc.dealbreaker_hit,
                outcome=sc.outcome, evidence=[], first_question="", reasons=[])


def build_verdict(a_id: str, b_id: str, fields: dict, rejected: bool = False) -> Verdict:
    """The single place a Verdict is built (judge and the eval). `rejected` is the scorer's "no"."""
    if "outcome" not in Verdict.model_fields:  # #48 not on main yet
        fields = {k: v for k, v in fields.items() if k != "outcome"}
        if rejected:
            # Without the field "no" would be lost and decide could match a pair the scorer rejected.
            # Cap both sides below decide's minimum side value (3). Remove once #48 lands.
            fields["value_for_a"] = min(fields["value_for_a"], 2)
            fields["value_for_b"] = min(fields["value_for_b"], 2)
    return Verdict(a_id=a_id, b_id=b_id, **fields)


def decide(v: Verdict, conversation_id: str) -> MatchResult:
    """Deterministic rule: match only if both sides get value, no dealbreaker was hit and the scorer did not say "no"."""
    score = round((v.value_for_a + v.value_for_b) * 10)
    rejected = getattr(v, "outcome", "yes") == "no"  # until #48 adds the field, judge caps the values instead
    is_match = (not rejected) and (not v.dealbreaker_hit) and min(v.value_for_a, v.value_for_b) >= MIN_SIDE_VALUE and score >= MATCH_THRESHOLD
    return MatchResult(a_id=v.a_id, b_id=v.b_id, is_match=is_match, score=score, verdict=v, conversation_id=conversation_id)
