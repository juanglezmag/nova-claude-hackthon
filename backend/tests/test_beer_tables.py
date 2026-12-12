"""BEER4 (#337): several tables at the bar in one slot. What BEER2 promised about beers still holds. No external services."""
from collections import Counter
from datetime import datetime, timedelta, timezone

import pytest

from app.contracts import Conversation, MatchResult, Person, Verdict
from app.platform import auth, events, intros
from app.platform.store import store

NOW = datetime(2026, 12, 13, 16, tzinfo=timezone.utc)
OPENING = datetime(2026, 12, 13, 19, tzinfo=timezone.utc)               # 20:00 in Madrid
SLOT = timedelta(minutes=15)


@pytest.fixture(autouse=True)
def setup(monkeypatch):
    monkeypatch.setenv("MOCK_LLM", "1")
    monkeypatch.setattr(intros, "_now", lambda: NOW)
    monkeypatch.setattr(events, "stand_ids", lambda rec: [])
    for name in ("people", "conversations", "results", "intros", "edit_tokens", "cards", "highlights", "event_of"):
        monkeypatch.setattr(store, name, {})


def talked(a, b):
    """Two people with a conversation the tab lists. Returns its result."""
    for pid in (a, b):
        if pid not in store.people:
            store.people[pid] = Person(id=pid, source="live", display_name=pid)
            auth.new_token(pid)
    cid = f"{a}-{b}"
    store.conversations[cid] = Conversation(id=cid, a_id=a, b_id=b, turns=[])
    v = Verdict(a_id=a, b_id=b, value_for_a=2, value_for_b=2, dealbreaker_hit=False, evidence=[], first_question="",
                reasons=[])
    r = MatchResult(a_id=a, b_id=b, conversation_id=cid, score=40, is_match=True, verdict=v)
    store.results[a] = [*store.results.get(a, []), r]
    return r


def beer(a, b):
    r = talked(a, b)
    return intros.accept(intros.cheers(r.conversation_id, a).id, b)


def fill(n, tag="x"):
    return [beer(f"{tag}a{k}", f"{tag}b{k}") for k in range(n)]


def test_a_slot_holds_all_its_tables_then_the_next_one_opens():
    assert intros.BAR_TABLES == 6
    got = [i.meeting.at for i in fill(intros.BAR_TABLES + 1)]
    assert got == [OPENING] * intros.BAR_TABLES + [OPENING + SLOT]
    assert {i.meeting.place for i in store.intros.values()} == {intros.BAR}


def test_the_bar_fills_up_between_20_and_22_and_then_says_so():
    got = Counter(i.meeting.at for i in fill(8 * intros.BAR_TABLES))
    assert got == {OPENING + n * SLOT: intros.BAR_TABLES for n in range(8)}
    r = talked("late", "later")
    pending = intros.cheers(r.conversation_id, "late")
    with pytest.raises(intros.IntroError, match="No free time"):
        intros.accept(pending.id, "later")
    assert store.intros[pending.id].status == "requested"


def test_a_free_table_never_breaks_the_personal_gap():
    first = beer("A", "B")
    assert first.meeting.at == OPENING
    assert beer("A", "C").meeting.at == OPENING + 2 * SLOT              # A is busy; five tables are free
    assert beer("B", "C").meeting.at == OPENING + 4 * SLOT              # 30 minutes from both of theirs
    assert beer("D", "E").meeting.at == OPENING


def test_one_beer_per_pair_and_a_cancelled_one_frees_its_table():
    booked = fill(intros.BAR_TABLES)
    intros.cancel_meeting(booked[0].id, booked[0].from_id)
    again = intros.cheers(booked[0].match_id, booked[0].to_id)
    assert again.id == booked[0].id and again.meeting.status == "cancelled"     # never reopened
    assert len(store.intros) == intros.BAR_TABLES
    assert beer("A", "B").meeting.at == OPENING
    assert beer("C", "D").meeting.at == OPENING + SLOT


def test_professional_meetings_win_and_the_moved_beer_needs_a_free_table():
    mine = beer("A", "B")
    fill(intros.BAR_TABLES - 1)                                         # 20:00 is full now
    fill(intros.BAR_TABLES, "y")                                        # and 20:15
    pro = intros.book(talked("A", "P"), "A")
    intros.propose_meeting(pro.id, "A", OPENING, "Stand 1")
    assert store.intros[pro.id].meeting.at == OPENING
    assert store.intros[mine.id].meeting.at == OPENING + 2 * SLOT       # 30 minutes later
    intros.propose_meeting(pro.id, "A", OPENING + 3 * SLOT, "Stand 1")
    assert store.intros[mine.id].meeting.at == OPENING                  # its old table is free again
    at = Counter(i.meeting.at for i in store.intros.values() if i.kind == "beer")
    assert max(at.values()) <= intros.BAR_TABLES


def test_professional_booking_never_counts_bar_tables():
    fill(intros.BAR_TABLES)
    pro = intros.book(talked("A", "P"), "A")
    assert pro.kind == "intro" and pro.meeting.at < OPENING and pro.meeting.place != intros.BAR
