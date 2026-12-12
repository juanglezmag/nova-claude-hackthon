import json
import logging

import pytest

from app.interview.card import CardItem, Evidence, InterviewCard
from app.matching import vault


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
    assert [s.id for s in e.secrets] == ["a", "c", "job_change"] and [a.id for a in e.ask] == ["b"]  # seeded secret kept
    assert e.do_not_tell == ["not them"] and e.employer_ids == seeded and e.public_text == "pub"
    assert vault.put_card(_card(), "pub", ["E1"]).employer_ids == ["E1"]


def test_put_card_keeps_seeded_secrets_and_their_markers():
    seeded = {s.id: s for s in vault.get("R153").secrets}
    assert "job_change" in seeded
    card = InterviewCard(person_id="R153", items=[
        CardItem(id="new", tier="secret", category="goal", text="n", markers=["nm"], evidence=[Evidence(quote="q")])])
    e = vault.put_card(card, "pub")
    by_id = {s.id: s for s in e.secrets}
    assert set(by_id) == {"new", *seeded} and by_id["job_change"].markers == seeded["job_change"].markers
    same_id = InterviewCard(person_id="R153", items=[
        CardItem(id="job_change", tier="secret", category="goal", text="replaced", markers=["rep"])])
    e = vault.put_card(same_id, "pub")
    assert [s.text for s in e.secrets if s.id == "job_change"] == ["replaced"]  # same id: the card wins


def test_empty_card_never_wipes_the_entry():
    before = vault.get("R153")
    e = vault.put_card(InterviewCard(person_id="R153", items=[]), "")
    assert e.secrets == before.secrets and e.ask == before.ask and e.public_text == before.public_text
    assert vault.get("R153").secrets == before.secrets


def test_put_card_keeps_exclusion_markers():
    card = InterviewCard(person_id="L9", items=[
        CardItem(id="x", tier="secret", category="exclusion", text="nobody from Acme", markers=["acme", " ", "acme"])])
    e = vault.put_card(card, "pub")
    assert e.do_not_tell == ["nobody from Acme"] and e.do_not_tell_markers == ["acme"]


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


def test_corrupt_snapshot_is_quarantined_and_logged(tmp_path, monkeypatch, caplog):
    path = tmp_path / "s.json"
    path.write_text("{not json")
    monkeypatch.setenv("PART3_STATE", str(path))
    with caplog.at_level(logging.WARNING):
        assert vault.get("R153") is not None
    assert "unreadable" in caplog.text and "not json" not in caplog.text
    assert [p.name for p in tmp_path.glob("s.json.corrupt-*")] == [p.name for p in tmp_path.iterdir()]
    vault.save_section("interviews", {"k": 1})  # a later write does not lose the bad file
    assert len(list(tmp_path.glob("s.json.corrupt-*"))) == 1
    assert json.loads(path.read_text()) == {"interviews": {"k": 1}}


def test_invalid_vault_section_logs_and_seeds(tmp_path, monkeypatch, caplog):
    path = tmp_path / "s.json"
    path.write_text(json.dumps({"vault": {"R1": {"nope": 1}}, "interviews": {"k": 1}}))
    monkeypatch.setenv("PART3_STATE", str(path))
    with caplog.at_level(logging.WARNING):
        assert vault.get("R153") is not None
    assert "falling back" in caplog.text
    assert vault.load_section("interviews") == {"k": 1}


def test_failed_write_is_logged_not_raised(tmp_path, monkeypatch, caplog):
    blocker = tmp_path / "file"
    blocker.write_text("x")
    monkeypatch.setenv("PART3_STATE", str(blocker / "state.json"))
    with caplog.at_level(logging.ERROR):
        vault.put_card(_card(), "pub")
    assert "write failed" in caplog.text
    assert vault.get("R153").public_text == "pub"


def test_get_returns_a_copy():
    vault.get("R153").revealed["x"] = ["y"]
    assert vault.get("R153").revealed == {}


def test_failed_seed_does_not_mark_ready(monkeypatch, tmp_path):
    monkeypatch.setattr(vault, "JSON_DIR", tmp_path)
    assert vault.get("R153") is None
    monkeypatch.undo()
    vault._reset()
    assert vault.get("R153") is not None


def _kit(tmp_path, monkeypatch, rows, jobs):
    (tmp_path / "respuestas.json").write_text(json.dumps(rows))
    (tmp_path / "historial_laboral.json").write_text(json.dumps(jobs))
    monkeypatch.setattr(vault, "JSON_DIR", tmp_path)


def _row(pid, situacion, p10="", p23="No"):
    return {"id": pid, "p01_situacion_laboral": situacion, "p10_objetivos": p10, "p23_contratando": p23,
            "rol_actual": "Role", "area": "Area", "p26_empresas_objetivo": ""}


def _job(pid, n, eid, name, actual):
    return {"persona_id": pid, "orden": n, "empresa_id": eid, "empresa": name, "actual": actual}


def test_two_current_jobs_and_past_excluded(tmp_path, monkeypatch):
    _kit(tmp_path, monkeypatch, [_row("P1", "Empleado/a por cuenta ajena")], [
        _job("P1", 1, "E1", "A", "Sí"), _job("P1", 2, "E2", "B", "Sí"), _job("P1", 3, "E3", "C", "No"),
        _job("P1", 4, "", "Por cuenta propia", "Sí"),
    ])
    assert vault.seed_from_kit(["P1"]) == 1
    e = vault.get("P1")
    assert e.employer_ids == ["E1", "E2"] and "A" in e.public_text and "C" not in e.public_text.split()


def test_p10_job_change_needs_employment(tmp_path, monkeypatch):
    _kit(tmp_path, monkeypatch, [
        _row("P1", "Empleado/a por cuenta ajena", "Cambiar de trabajo; Ganar visibilidad"),
        _row("P2", "Autónomo/a o freelance", "Cambiar de trabajo; Ganar visibilidad"),
    ], [])
    vault.seed_from_kit(["P1", "P2"])
    assert [s.id for s in vault.get("P1").secrets] == ["job_change"]
    assert vault.get("P2").secrets == []


def _secret_card(text, pid="R153"):
    return InterviewCard(person_id=pid, items=[
        CardItem(id="a", tier="secret", category="goal", text=text, markers=["m"], evidence=[Evidence(quote="q")])])


def test_reveal_keeps_the_text_chosen_at_reveal_time():
    vault.put_card(_secret_card("Looking for a new job"), "pub")
    vault.record_reveal("R153", "i1", ["a"])
    vault.put_card(_secret_card("Planning to raise a seed round"), "pub")  # a repeated interview reuses the id
    assert vault.revealed_items("R153", "i1") == [{"id": "a", "category": "goal", "text": "Looking for a new job"}]
    assert vault.get("R153").revealed == {"i1": []}  # an id reader never shows the new, unchosen text
    assert vault.revealed_items("R153", "other") == [] and vault.revealed_items("nobody", "i1") == []


def test_reveal_kept_when_the_text_does_not_change():
    vault.put_card(_secret_card("Looking for a new job"), "pub")
    vault.record_reveal("R153", "i1", ["a"])
    vault.put_card(_secret_card("Looking for a new job"), "pub2")
    assert vault.get("R153").revealed == {"i1": ["a"]}
    assert [r["text"] for r in vault.revealed_items("R153", "i1")] == ["Looking for a new job"]


def test_reveal_snapshot_survives_a_restart(tmp_path, monkeypatch):
    monkeypatch.setenv("PART3_STATE", str(tmp_path / "state.json"))
    vault.put_card(_secret_card("Looking for a new job"), "pub")
    vault.record_reveal("R153", "i1", ["a"])
    vault._reset()
    assert [r["text"] for r in vault.revealed_items("R153", "i1")] == ["Looking for a new job"]


def test_reveal_saved_before_snapshots_is_frozen_from_the_old_text():
    vault.put_card(_secret_card("Looking for a new job"), "pub")
    with vault._lock:
        vault._entries["R153"].revealed = {"i1": ["a"]}  # an entry written before revealed_items existed
    vault.put_card(_secret_card("Planning to raise a seed round"), "pub")
    assert [r["text"] for r in vault.revealed_items("R153", "i1")] == ["Looking for a new job"]
    assert vault.get("R153").revealed == {"i1": []}


def test_main_reveal_reader_never_shows_unchosen_text():
    from app.main import _revealed  # Part 4's reader, still id-based until it switches to vault.revealed_items
    vault.put_card(_secret_card("Looking for a new job"), "pub")
    vault.record_reveal("R153", "i1", ["a"])
    vault.put_card(_secret_card("Planning to raise a seed round"), "pub")
    assert all(r["text"] != "Planning to raise a seed round" for r in _revealed("R153", "i1"))



@pytest.fixture
def real_attendees(monkeypatch):
    """Tests run with MOCK_PARTS=all, which swaps Part 1's loader for the fake one: use the real one here."""
    from app import people
    from app.platform import parts

    monkeypatch.setattr(people, "load_event_attendees", parts.real("people", "load_event_attendees"))
    vault._reset()
    return [p.id for p in people.load_event_attendees("") if p.source == "dataset"]


def test_default_seed_is_every_kit_attendee_plus_demo_ids(real_attendees):
    ids = vault.default_seed_ids()
    assert len(real_attendees) == 30 and ids[:30] == real_attendees
    assert set(vault.DEMO_IDS) <= set(ids) and len(ids) == len(set(ids))
    assert all(vault.get(pid) is not None for pid in real_attendees)  # the lazy seed uses the default list
    assert vault.get("R170") is not None  # demo cluster, outside the 25-44 filter


def test_simulated_attendees_get_no_entry(real_attendees):
    from app import people

    simulated = [p.id for p in people.load_event_attendees("") if p.source != "dataset"]
    assert simulated and all(pid[0] in "SH" for pid in simulated)
    assert all(vault.get(pid) is None for pid in simulated)
    assert not [pid for pid in vault.default_seed_ids() if pid[0] in "SH"]


def test_attendee_seed_uses_same_rules(real_attendees):
    """R095 founder hiring in 6 months: secret hiring item with the right timing; p26 as ask; R097 job change."""
    e = vault.get("R095")
    (hiring,) = [s for s in e.secrets if s.id == "hiring"]
    assert hiring.text == "Hiring in the next 6 months" and hiring.tier == "secret"
    assert any(a.id == "target_companies" for a in e.ask)
    assert [s.id for s in vault.get("R097").secrets] == ["job_change"]
    assert vault.get("R151").ask[0].text == "Hiring now"  # recruiters keep the ask wording Part 2 reads


def test_attendee_list_failure_falls_back_to_demo_ids(monkeypatch):
    from app import people

    def boom(event_id):
        raise OSError("kit missing")

    monkeypatch.setattr(people, "load_event_attendees", boom)
    assert vault.default_seed_ids() == vault.DEMO_IDS


def test_old_snapshot_gets_missing_attendees_without_losing_its_entries(real_attendees, monkeypatch, tmp_path):
    """A snapshot from before this change has the demo cluster only: the new attendees are added, its own entries win."""
    monkeypatch.setenv("PART3_STATE", str(tmp_path / "s.json"))
    vault.seed_from_kit(vault.DEMO_IDS)
    vault.put_card(_card("R153"), "interview text")
    vault.save()
    vault._reset()
    assert vault.get("R153").public_text == "interview text"  # snapshot entry kept, not reseeded
    assert vault.get("R004") is not None  # attendee missing from the old snapshot, seeded from the kit


def test_deleted_attendee_is_not_reseeded_after_restart(real_attendees, monkeypatch, tmp_path):
    monkeypatch.setenv("PART3_STATE", str(tmp_path / "s.json"))
    assert vault.get("R004") is not None
    vault.delete("R004")
    vault._reset()
    assert vault.get("R004") is None  # the kit top-up skips deleted ids
    assert vault.get("R005") is not None
