"""Reserved shortlist slots for deterministic kit picks, and reachability of the hand-labelled gold pairs (#154)."""
import pytest

from app.contracts import AgentCard
from app.matching import claude_client, vault
from app.platform import parts
from tests.part3.test_shortlist import FakeAsk


@pytest.fixture
def shortlist(real_parts):
    return parts.real("shortlist", "shortlist")


def card(pid, summary="Engineer"):
    return AgentCard(person_id=pid, summary=summary, wants=[], offers=[])


# Gold positives (hand-labelled, #154) where both people are kit attendees of the event.
GOLD_ATTENDEE_POSITIVES = [("R151", "R153"), ("R151", "R152"), ("R081", "R082"), ("R036", "R038"), ("R037", "R038"),
                           ("R004", "R021"), ("R095", "R097"), ("R046", "R151"), ("R077", "R081"), ("R077", "R180"),
                           ("R028", "R037")]
# Reached by the reserved deterministic slots alone, with the model returning nothing.
REACHED_BY_RULES = {("R151", "R153"), ("R151", "R152"), ("R036", "R038"), ("R037", "R038"), ("R004", "R021"),
                    ("R095", "R097")}
# The value is only in the work history (a past job or role), which the three rules do not read: these depend on the
# Haiku pick. R028-R037 rests on R037's past employer E009, which the target rule ignores on purpose (gold negatives
# R082-R097 and R023-R171 are past-employer matches).
NEEDS_THE_MODEL = {("R081", "R082"), ("R046", "R151"), ("R077", "R081"), ("R077", "R180"), ("R028", "R037")}


def _event_pool():
    attendees = [p.id for p in parts.real("people", "load_event_attendees")("") if p.source == "dataset"]
    filler = [card(f"H{i:03d}", summary="Hackathon attendee") for i in range(52)]  # the real pool has 82 cards
    return attendees, [card(pid) for pid in attendees] + filler


def test_gold_attendee_positives_reach_the_judge(shortlist, monkeypatch):
    """A pair reaches the judge if either person's shortlist holds the other. The model is faked to pick nobody, so
    this measures the reserved slots alone; the model fills the other k - 2 slots in a real run."""
    assert REACHED_BY_RULES | NEEDS_THE_MODEL == set(GOLD_ATTENDEE_POSITIVES)
    attendees, pool = _event_pool()
    assert len(pool) > 50 and all(p in attendees for pair in GOLD_ATTENDEE_POSITIVES for p in pair)
    monkeypatch.setattr(claude_client, "ask", FakeAsk(picks=[]))
    lists = {pid: shortlist(card(pid), pool, k=5) for pid in attendees}
    # k grows to 8 for a pool over 50; the event's stands (vault.RECRUITERS by default) come on top, outside k
    assert all(len([c for c in v if c.person_id not in vault.RECRUITERS]) == 8 for v in lists.values())
    reached = {(a, b) for a, b in GOLD_ATTENDEE_POSITIVES
               if b in [c.person_id for c in lists[a]] or a in [c.person_id for c in lists[b]]}
    assert reached >= REACHED_BY_RULES


def test_reserved_slots_survive_a_model_that_fills_every_slot(shortlist, monkeypatch):
    attendees, pool = _event_pool()
    others = [p for p in attendees if p not in ("R038", "R037", "R036")]
    monkeypatch.setattr(claude_client, "ask", FakeAsk(picks=[(p, 0.9, "x") for p in others[:8]]))
    out = [c.person_id for c in shortlist(card("R038"), pool, k=5) if c.person_id not in vault.RECRUITERS]
    assert out[:2] == ["R037", "R036"] and len(out) == 8  # target company first, then the p11/p22 topic


def test_reserved_slots_also_used_when_the_model_fails(shortlist, monkeypatch):
    attendees, pool = _event_pool()
    monkeypatch.setattr(claude_client, "ask", FakeAsk(error=claude_client.LLMError("down")))
    assert [c.person_id for c in shortlist(card("R021"), pool, k=5) if c.person_id not in vault.RECRUITERS][0] == "R004"


def test_rule_score_is_symmetric_and_zero_outside_the_kit():
    from app.matching.shortlisting import rule_score

    assert rule_score("R038", "R037") == rule_score("R037", "R038") > 0
    assert rule_score("R151", "L1") == 0 and rule_score("H001", "R151") == 0


def test_hiring_rule_needs_the_same_level():
    """R114 (manager, hiring for stores) and R115 (intermediate, wants to leave stores): gold negative, level differs."""
    from app.matching.shortlisting import HIRING_POINTS, rule_score

    assert rule_score("R151", "R153") >= HIRING_POINTS  # both intermediate: recruiter hiring meets a quiet job change
    assert rule_score("R153", "R170") < HIRING_POINTS  # R170 senior hiring vs R153 intermediate: wrong level


def test_small_pool_keeps_k():
    from app.matching.shortlisting import slots

    assert slots(5, 50) == 5 and slots(5, 51) == 8 and slots(10, 80) == 10 and slots(0, 80) == 0
