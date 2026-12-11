import logging

from app.interview.card import CardItem
from app.matching.leak import find_leaks, scrub
from app.matching.vault import VaultEntry


def secret(id, markers):
    return CardItem(id=id, tier="secret", category="goal", text="t", markers=markers)


def entry(pid, secrets=(), public_text=""):
    return VaultEntry(person_id=pid, secrets=list(secrets), public_text=public_text)


def test_marker_match_ignores_accents_and_case():
    e = entry("R153", [secret("s1", ["cambiar de trabajo"])])
    assert find_leaks("R153 quiere CAMBIAR de trabajó", [e]) == ["R153:s1"]


def test_marker_public_for_either_person_is_not_a_leak():
    a = entry("R151", [secret("s1", ["Bransera"])])
    b = entry("R152", public_text="Account executive en Bransera")
    assert find_leaks("Both know Bransera", [a, b]) == []


def test_no_marker_no_leak_and_one_id_per_item():
    e = entry("R1", [secret("s1", ["foo", "bar"])])
    assert find_leaks("nothing here", [e]) == []
    assert find_leaks("foo and bar", [e]) == ["R1:s1"]


def test_scrub_drops_only_leaking_texts(caplog):
    e = entry("R153", [secret("s1", ["buscando cambio"])])
    with caplog.at_level(logging.WARNING):
        out = scrub(["hello", "está buscando cambio", "bye"], [e])
    assert out == ["hello", "bye"]
    assert "buscando cambio" not in caplog.text and "1 of 3" in caplog.text
