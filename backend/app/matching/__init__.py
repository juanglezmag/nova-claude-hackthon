"""Part 3. Matching. Replace the stubs, keep the signatures. decide() stays in plain code."""
from __future__ import annotations

from app.contracts import AgentCard, Candidate, Conversation, MatchResult, Verdict

MATCH_THRESHOLD = 65


def shortlist(me: AgentCard, pool: list[AgentCard], k: int = 5) -> list[Candidate]:
    """Pick the k most promising counterparts. STUB: first k others."""
    return [Candidate(person_id=c.person_id, prefilter_score=0.5, why="stub") for c in pool if c.person_id != me.person_id][:k]


def judge(conv: Conversation, a: AgentCard, b: AgentCard) -> Verdict:
    """Read the conversation and score it. STUB: neutral verdict; the real one calls Claude."""
    return Verdict(a_id=a.person_id, b_id=b.person_id, value_for_a=3, value_for_b=3, dealbreaker_hit=False,
                   evidence=[t.text for t in conv.turns[:1]], first_question="What are you working on now?", reasons=["stub"], outcome="yes_if")


def decide(v: Verdict, conversation_id: str) -> MatchResult:
    """Deterministic rule: match only if both sides get value and no dealbreaker was hit."""
    score = round((v.value_for_a + v.value_for_b) * 10)
    is_match = (not v.dealbreaker_hit) and min(v.value_for_a, v.value_for_b) >= 3 and score >= MATCH_THRESHOLD
    return MatchResult(a_id=v.a_id, b_id=v.b_id, is_match=is_match, score=score, verdict=v, conversation_id=conversation_id)
