"""Part 4. SQLite store: same dict interface, survives reopening, safe under threads.
Also: unreadable rows are dropped on open, a SCHEMA_VERSION change empties cards and card cache,
and nested models (datetimes with zone, Conversation, MatchResult) come back equal after reopening."""
from __future__ import annotations

import sqlite3
import threading
from datetime import datetime, timedelta, timezone

import pytest

from app.contracts import AgentCard, Conversation, MatchResult, Person, Turn, Verdict
from app.platform import db as db_module
from app.platform import pipeline
from app.platform.models import Intro
from app.platform.store import Store


def _person(i: int) -> Person:
    return Person(id=f"p{i}", source="dataset", display_name=f"P{i}", interests=["ai"])


def _card(i: int) -> AgentCard:
    return AgentCard(person_id=f"p{i}", summary=f"s{i}", wants=["a"], offers=["b"])


def _intro(i: str = "i1") -> Intro:
    return Intro(id=i, match_id="m", a_id="p1", b_id="p2", score=50, first_question="hola", from_id="p1", to_id="p2",
                 status="accepted", created_at=datetime(2026, 12, 12, 10, 0, tzinfo=timezone.utc),
                 decided_at=datetime(2026, 12, 12, 11, 30, tzinfo=timezone(timedelta(hours=1))))


def _conv() -> Conversation:
    return Conversation(id="c1", a_id="p1", b_id="p2", turns=[Turn(speaker="p1", text="hola")],
                        model="m", input_tokens=10, output_tokens=5)


def _result() -> MatchResult:
    v = Verdict(a_id="p1", b_id="p2", value_for_a=4, value_for_b=3, dealbreaker_hit=False,
                evidence=["hola"], first_question="que haces?", reasons=["encaje"])
    return MatchResult(a_id="p1", b_id="p2", is_match=True, score=80, verdict=v, conversation_id="c1")


# One valid value per table, written under the key "ok1" next to the bad row.
GOOD = {
    "people": _person,
    "cards": _card,
    "conversations": lambda i: _conv(),
    "results": lambda i: [_result()],
    "intros": _intro,
    "edit_tokens": lambda i: "secret",
    "connector_tokens": lambda i: "L12345678",
}


def _ids_on_disk(path: str, table: str) -> list[str]:
    conn = sqlite3.connect(path)
    try:
        return [r[0] for r in conn.execute(f"SELECT id FROM {table} ORDER BY id")]
    finally:
        conn.close()


def test_everything_survives_reopening(tmp_path):
    path = str(tmp_path / "sub" / "app.db")          # the folder does not exist yet
    s = Store(path)
    s.people["p1"] = _person(1)
    s.cards["p1"] = _card(1)
    s.edit_tokens["p1"] = "secret"
    s.results["p1"] = []
    s.intros["i1"] = Intro(id="i1", match_id="m", a_id="p1", b_id="p2", score=50, first_question="hola", from_id="p1", to_id="p2",
                           status="requested", created_at="2026-12-12T10:00:00Z")
    s.db.close()
    t = Store(path)
    assert t.people["p1"] == _person(1)
    assert t.cards.get("p1") == _card(1)
    assert t.edit_tokens["p1"] == "secret"
    assert "p1" in t.results and t.results["p1"] == []
    assert t.intros["i1"].status == "requested"
    assert [k for k, _ in t.people.items()] == ["p1"]


def test_delete_persists(tmp_path):
    path = str(tmp_path / "app.db")
    s = Store(path)
    s.people["p1"] = _person(1)
    s.people["p2"] = _person(2)
    del s.people["p1"]
    s.db.close()
    t = Store(path)
    assert "p1" not in t.people and "p2" in t.people


def test_overwrite_keeps_last_value(tmp_path):
    path = str(tmp_path / "app.db")
    s = Store(path)
    s.cards["p1"] = _card(1)
    s.cards["p1"] = _card(1).model_copy(update={"summary": "new"})
    s.db.close()
    assert Store(path).cards["p1"].summary == "new"


def test_iterating_while_another_thread_writes(tmp_path):
    s = Store(str(tmp_path / "app.db"))
    stop = threading.Event()
    errors: list[Exception] = []

    def writer():
        i = 0
        while not stop.is_set():
            s.cards[f"w{i}"] = _card(i)
            i += 1

    def reader():
        try:
            for _ in range(200):
                for _k, _v in s.cards.items():
                    pass
                list(s.cards.values())
                for _k in s.cards:
                    pass
        except Exception as e:
            errors.append(e)

    ws = [threading.Thread(target=writer) for _ in range(3)]
    for w in ws:
        w.start()
    reader()
    stop.set()
    for w in ws:
        w.join()
    assert errors == []
    assert len(s.cards) > 0


@pytest.mark.parametrize("table", ["people", "cards", "conversations", "results", "intros", "edit_tokens", "connector_tokens"])
def test_unreadable_row_is_skipped_and_deleted_on_open(tmp_path, table):
    """A row whose JSON cannot be read must not stop the boot: it is dropped, the good rows stay."""
    path = str(tmp_path / "app.db")
    s = Store(path)
    getattr(s, table)["ok1"] = GOOD[table]("ok1")
    s.db.x(f"INSERT INTO {table}(id, json, updated_at) VALUES(?,?,?)", ("bad1", "{basura", "2026-12-12T10:00:00+00:00"))
    s.db.close()
    t = Store(path)                                   # must not raise
    assert "ok1" in getattr(t, table)
    assert "bad1" not in getattr(t, table)
    assert _ids_on_disk(path, table) == ["ok1"]      # and it is gone from the file too


def test_schema_version_change_empties_cards_and_card_cache(tmp_path, monkeypatch):
    path = str(tmp_path / "app.db")
    s = Store(path)
    s.people["p1"] = _person(1)
    s.cards["p1"] = _card(1)
    s.db.x("INSERT INTO card_cache(person_hash, json, created_at) VALUES(?,?,?)",
           ("h1", _card(1).model_dump_json(), "2026-12-12T10:00:00+00:00"))
    s.db.close()

    monkeypatch.setattr(db_module, "SCHEMA_VERSION", "2")
    t = Store(path)
    assert len(t.cards) == 0
    assert _ids_on_disk(path, "cards") == []
    conn = sqlite3.connect(path)
    try:
        assert conn.execute("SELECT COUNT(*) FROM card_cache").fetchone()[0] == 0
    finally:
        conn.close()
    assert "p1" in t.people                           # people are not card data: they stay
    t.cards["p1"] = _card(1)
    t.db.close()

    again = Store(path)                               # same version again: nothing is emptied
    assert "p1" in again.cards


def test_datetimes_with_zone_and_nested_models_survive_reopening(tmp_path):
    path = str(tmp_path / "app.db")
    s = Store(path)
    intro = _intro("i1")
    s.intros["i1"] = intro
    s.conversations["c1"] = _conv()
    s.results["p1"] = [_result()]
    s.db.close()

    t = Store(path)
    back = t.intros["i1"]
    assert back == intro
    assert back.created_at.tzinfo is not None and back.created_at.utcoffset() == timedelta(0)
    assert back.decided_at.utcoffset() == timedelta(hours=1)          # zone kept, not turned into UTC
    assert back.decided_at == intro.decided_at
    assert t.conversations["c1"] == _conv()
    assert t.results["p1"] == [_result()]
    assert t.results["p1"][0].verdict.evidence == ["hola"]


def test_results_written_by_parallel_run_are_all_there_after_reopening(tmp_path, monkeypatch):
    """pipeline.run with 5 workers writes one MatchResult per candidate; after reopening the file all are present."""
    path = str(tmp_path / "app.db")
    s = Store(path)
    monkeypatch.setattr(pipeline, "store", s)
    monkeypatch.setattr(pipeline, "MAX_PARALLEL", 5)
    s.cards["me"] = AgentCard(person_id="me", summary="me", wants=["ai"], offers=["pm"])
    for i in range(6):
        s.cards[f"c{i}"] = AgentCard(person_id=f"c{i}", summary=f"c{i}", wants=["x"], offers=["y"])

    out = pipeline.run("me", k=5, with_nova=False)
    assert len(out) == 5
    s.db.close()

    t = Store(path)
    reopened = t.results["me"]
    assert [r.conversation_id for r in reopened] == [r.conversation_id for r in out]
    assert len(reopened) == 5
    for r in reopened:
        assert r.conversation_id in t.conversations


def test_corrupt_database_file_is_moved_aside_and_a_new_one_opens(tmp_path):
    path = tmp_path / "app.db"
    path.write_bytes(b"this is not a sqlite database" * 100)
    s = Store(str(path))
    s.people["p1"] = _person(1)
    assert list(s.people) == ["p1"]
    assert len(list(tmp_path.glob("app.db.corrupt-*"))) == 1


def test_old_database_without_connector_tokens_opens_and_works(tmp_path):
    """A file created before E1 (no connector_tokens table) must open with DB and Store and accept connector tokens."""
    from app.platform import db as dbmod
    path = str(tmp_path / "old.db")
    old = "\n".join(ln for ln in dbmod.SCHEMA.splitlines() if "connector_tokens" not in ln)
    conn = sqlite3.connect(path)
    conn.executescript(old)
    conn.execute("INSERT INTO edit_tokens(id, json, updated_at) VALUES('p1', '\"h\"', '2026-12-12T10:00:00+00:00')")
    conn.commit()
    assert not conn.execute("SELECT 1 FROM sqlite_master WHERE name='connector_tokens'").fetchall()
    conn.close()
    s = Store(path)
    assert s.edit_tokens["p1"] == "h"                    # old data survives
    assert dict(s.connector_tokens) == {}
    s.connector_tokens["hash1"] = "p1"
    s.db.close()
    assert Store(path).connector_tokens["hash1"] == "p1"


def test_connector_tokens_survive_reopen_and_removal(tmp_path):
    path = str(tmp_path / "app.db")
    s = Store(path)
    s.connector_tokens["h1"] = "pA"
    s.connector_tokens["h2"] = "pB"
    s.connector_tokens.pop("h1")
    s.db.close()
    t = Store(path)
    assert dict(t.connector_tokens) == {"h2": "pB"}
