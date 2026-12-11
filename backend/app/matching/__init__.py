"""Part 3. Matching. Replace the stubs, keep the signatures. decide() stays in plain code."""
from __future__ import annotations

from app.contracts import AgentCard, Conversation, MatchResult, Verdict
from app.matching.shortlisting import Pick, Picks, hard_excluded, heuristic_shortlist, shortlist  # noqa: F401

MATCH_THRESHOLD = 65


def judge(conv: Conversation, a: AgentCard, b: AgentCard) -> Verdict:
    """Read the conversation and score it. STUB: neutral verdict; the real one calls Claude."""
    return Verdict(a_id=a.person_id, b_id=b.person_id, value_for_a=3, value_for_b=3, dealbreaker_hit=False,
                   evidence=[t.text for t in conv.turns[:1]], first_question="What are you working on now?", reasons=["stub"])


def decide(v: Verdict, conversation_id: str) -> MatchResult:
    """Deterministic rule: match only if both sides get value and no dealbreaker was hit."""
    score = round((v.value_for_a + v.value_for_b) * 10)
    is_match = (not v.dealbreaker_hit) and min(v.value_for_a, v.value_for_b) >= 3 and score >= MATCH_THRESHOLD
    return MatchResult(a_id=v.a_id, b_id=v.b_id, is_match=is_match, score=score, verdict=v, conversation_id=conversation_id)
