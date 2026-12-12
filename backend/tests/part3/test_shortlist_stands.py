"""Job fair (#6): every stand of the event enters a candidate's shortlist, outside k and the recruiter cap. No model calls."""
import pytest

from app.contracts import AgentCard
from app.matching import claude_client, vault
from app.matching.shortlisting import MAX_RECRUITERS, STAND_WHY, shortlist, shortlist_with_stands
from tests.part3.test_shortlist import FakeAsk

STANDS = ["S1", "S2", "S3"]


def card(pid, summary="Engineer"):
    return AgentCard(person_id=pid, summary=summary, wants=["a new job"], offers=["python"])


def _pool(n=80):
    return [card(f"H{i:03d}") for i in range(n)] + [card(s, summary="Recruiter at a stand") for s in STANDS]


@pytest.fixture
def ask(monkeypatch):
    def use(picks):
        fake = FakeAsk(picks=picks)
        monkeypatch.setattr(claude_client, "ask", fake)
        return fake
    return use


def test_candidate_gets_every_stand_plus_k_others(ask):
    ask([(f"H{i:03d}", 0.9, "x") for i in range(20)])
    out = shortlist_with_stands(card("H900"), _pool(), k=5, stands=STANDS)
    ids = [c.person_id for c in out]
    assert ids[:3] == STANDS and all(c.why == STAND_WHY for c in out[:3])
    assert len(ids) == 3 + 8  # k grows to 8 for a pool over 50; the stands are outside it
    assert len(set(ids)) == len(ids)


def test_stands_are_not_offered_to_the_model(ask):
    fake = ask([])
    shortlist_with_stands(card("H900"), _pool(), k=5, stands=STANDS)
    assert not any(f"<card>{s} " in fake.prompts[0] for s in STANDS)


def test_recruiter_cap_applies_only_to_non_stands(ask, monkeypatch):
    recruiters = {"H000", "H001", "H002", "H003"}  # recruiters who are not stands of this event
    monkeypatch.setattr(vault, "RECRUITERS", recruiters)
    ask([(p, 0.9, "x") for p in sorted(recruiters)] + [(f"H{i:03d}", 0.5, "x") for i in range(10, 20)])
    out = [c.person_id for c in shortlist_with_stands(card("H900"), _pool(), k=5, stands=STANDS)]
    assert out[:3] == STANDS
    assert sum(p in recruiters for p in out) == MAX_RECRUITERS


def test_a_stand_never_gets_other_stands(ask):
    ask([(s, 0.9, "x") for s in STANDS] + [("H001", 0.8, "x")])
    out = [c.person_id for c in shortlist_with_stands(card("S1"), _pool(), k=5, stands=STANDS)]
    assert not set(out) & set(STANDS) and "H001" in out


def test_without_stands_nothing_changes(ask):
    picks = [(f"H{i:03d}", 0.9 - i / 100, "x") for i in range(12)] + [("S1", 0.95, "x")]
    ask(picks)
    with_none = [c.person_id for c in shortlist_with_stands(card("H900"), _pool(), k=5, stands=())]
    ask(picks)
    default = [c.person_id for c in shortlist(card("H900"), _pool(), k=5)]
    assert with_none == default and len(with_none) == 8 and with_none[0] == "S1"  # S1 is just another pick here


def test_hard_exclusions_still_apply_to_stands(ask, monkeypatch):
    from app.matching import shortlisting

    monkeypatch.setattr(shortlisting, "hard_excluded", lambda me, other: other == "S2")
    ask([])
    ids = [c.person_id for c in shortlist_with_stands(card("H900"), _pool(), k=5, stands=STANDS)]
    assert "S2" not in ids and ids[:2] == ["S1", "S3"]


def test_no_stands_by_default_and_kit_recruiters_stay_capped(ask):
    """Only the caller makes stands: shortlist() and shortlist_with_stands() without stands put nobody on top, and the
    kit recruiters are ordinary picks under MAX_RECRUITERS, as before #226."""
    recruiters = sorted(vault.RECRUITERS)
    pool = _pool() + [card(r) for r in recruiters]
    ask([(r, 0.99, "x") for r in recruiters] + [(f"H{i:03d}", 0.5, "x") for i in range(10)])
    plain = [c.person_id for c in shortlist(card("H900"), pool, k=5)]
    ask([(r, 0.99, "x") for r in recruiters] + [(f"H{i:03d}", 0.5, "x") for i in range(10)])
    assert plain == [c.person_id for c in shortlist_with_stands(card("H900"), pool, k=5)]
    assert len(plain) == 8 and sum(p in vault.RECRUITERS for p in plain) == MAX_RECRUITERS
