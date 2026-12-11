import json

import pytest

from app.interview.card import CardItem, Evidence, InterviewCard
from app.matching import vault


@pytest.fixture(autouse=True)
def fresh_vault(monkeypatch):
    monkeypatch.delenv("PART3_STATE", raising=False)
    vault._reset()
    yield
    vault._reset()


def test_seed_employer_skips_self_employed():
    assert vault.get("R170").employer_ids == []


def test_seed_employer_uses_current_jobs():
    assert all(e.startswith("E") for e in vault.get("R153").employer_ids)


def test_seed_r153_has_job_change_secret_and_p26_as_ask():
    e = vault.get("R153")
    assert [s.id for s in e.secrets] == ["job_change"]
    assert "cambiar de trabajo" in e.secrets[0].markers
    (ask,) = [a for a in e.ask if a.id == "target_companies"]
    assert ask.text.startswith("would like contacts at: ")
    assert "(E" not in ask.text
    assert all(s.tier == "secret" for s in e.secrets)


def test_public_text_has_role_and_area():
    assert vault.get("R153").public_text.strip()


def test_recruiters_flagged():
    assert vault.get("R151").is_recruiter
    assert not vault.get("R153").is_recruiter


def test_unknown_person_returns_none():
    assert vault.get("L123") is None


def test_seed_from_kit_counts_and_ignores_unknown():
    assert vault.seed_from_kit(["R153", "R999"]) == 1


def _card(pid="R153"):
    return InterviewCard(person_id=pid, items=[
        CardItem(id="a", tier="secret", category="goal", text="x", markers=["m"], evidence=[Evidence(quote="q")]),
        CardItem(id="b", tier="ask", category="goal", text="y"),
        CardItem(id="c", tier="secret", category="exclusion", text="not them"),
    ])


def test_put_card_replaces_and_keeps_employers():
    seeded = vault.get("R153").employer_ids
    e = vault.put_card(_card(), "pub")
    assert [s.id for s in e.secrets] == ["a", "c"] and [a.id for a in e.ask] == ["b"]
    assert e.do_not_tell == ["not them"] and e.employer_ids == seeded and e.public_text == "pub"
    assert vault.put_card(_card(), "pub", ["E1"]).employer_ids == ["E1"]


def test_put_card_for_new_person_creates_entry():
    assert vault.get("L123") is None
    vault.put_card(_card("L123"), "pub")
    assert vault.get("L123") is not None


def test_reveal_options_are_own_secrets():
    assert [i.id for i in vault.reveal_options("R153")] == ["job_change"]
    assert vault.reveal_options("L123") == []


def test_record_reveal_stores_and_returns_items():
    items = vault.record_reveal("R153", "intro1", ["job_change"])
    assert [i.id for i in items] == ["job_change"]
    assert vault.get("R153").revealed == {"intro1": ["job_change"]}


def test_record_reveal_rejects_foreign_item():
    with pytest.raises(ValueError):
        vault.record_reveal("R153", "intro1", ["hiring"])
    assert vault.get("R153").revealed == {}


def test_delete_removes_entry_and_stays_deleted():
    vault.delete("R153")
    assert vault.get("R153") is None


def test_snapshot_roundtrip(tmp_path, monkeypatch):
    path = tmp_path / "state.json"
    monkeypatch.setenv("PART3_STATE", str(path))
    vault.put_card(_card(), "pub")
    vault.record_reveal("R153", "i1", ["a"])
    vault.delete("R152")
    vault._reset()
    e = vault.get("R153")
    assert e.public_text == "pub" and e.revealed == {"i1": ["a"]}
    assert vault.get("R152") is None  # a deletion survives a restart
    assert "vault" in json.loads(path.read_text())


def test_sections_merge_and_unset_is_noop(tmp_path, monkeypatch):
    assert vault.load_section("x") is None
    vault.save_section("x", {"a": 1})  # no env: no-op, no file
    path = tmp_path / "s.json"
    monkeypatch.setenv("PART3_STATE", str(path))
    vault.save_section("interviews", {"k": 1})
    vault.save_section("vault", {})
    assert vault.load_section("interviews") == {"k": 1}
    assert list(tmp_path.iterdir()) == [path]  # no temp files left


def test_corrupt_snapshot_falls_back_to_seed(tmp_path, monkeypatch):
    path = tmp_path / "s.json"
    path.write_text("{not json")
    monkeypatch.setenv("PART3_STATE", str(path))
    assert vault.get("R153") is not None
