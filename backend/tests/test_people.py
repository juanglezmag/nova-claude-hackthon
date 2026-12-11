"""Part 1: event seed from the dataset and CV parsing."""
import json

import pytest

from app.contracts import Person
from app.people import load_event_attendees, parse_cv
from app.people.seed import ATTENDEES, DATASET_DIR, build_attendees, dump_people, load_event_attendees as load_seed

needs_kit = pytest.mark.skipif(not (DATASET_DIR / "respuestas.json").exists(), reason="synthetic kit not available")


def make_pdf(content: bytes) -> bytes:
    """Minimal one-page PDF built by hand, with a correct xref table. `content` is the page stream."""
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R"
        b" /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n" % len(content) + content + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % i + body + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    out += b"".join(b"%010d 00000 n \n" % o for o in offsets)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref)
    return bytes(out)


def test_parse_cv_extracts_text():
    pdf = make_pdf(b"BT /F1 12 Tf 72 720 Td (Senior Product Manager in Madrid) Tj ET")
    assert "Senior Product Manager in Madrid" in parse_cv(pdf)


def test_parse_cv_without_text_returns_empty():
    assert parse_cv(make_pdf(b"0 0 m 100 100 l S")) == ""


def test_parse_cv_not_a_pdf_returns_empty():
    assert parse_cv(b"not a pdf at all") == ""


def test_seed_is_thirty_people_from_madrid():
    people = load_event_attendees("nova-claude-hackathon")
    dataset = [p for p in people if p.source == "dataset"]
    assert len(dataset) == 30
    assert len({p.id for p in dataset}) == 30
    assert all(p.id.startswith("R") for p in dataset)
    assert all(p.city == "Madrid" for p in dataset)
    assert all(p.cv_text.strip() for p in dataset)
    assert all(p.display_name and p.headline for p in dataset)


@needs_kit
def test_seed_is_niche_and_prioritises_event_goers():
    rows = {r["id"]: r for r in json.loads((DATASET_DIR / "respuestas.json").read_text(encoding="utf-8"))}
    people = build_attendees()
    assert all(rows[p.id]["edad_rango"] in ("25-34", "35-44") for p in people)
    event_goers = [r for r in rows.values() if r["ciudad"] == "Madrid" and r["edad_rango"] in ("25-34", "35-44")
                   and ("Eventos presenciales" in r["p05_canales"] or "Meetups" in r["p05_canales"])]
    assert {r["id"] for r in event_goers} <= {p.id for p in people}
    assert [p.id for p in people] == [p.id for p in build_attendees()]


@needs_kit
def test_seed_maps_fields_by_id():
    people = build_attendees()
    rows = {r["id"]: r for r in json.loads((DATASET_DIR / "respuestas.json").read_text(encoding="utf-8"))}
    for p in people:
        row = rows[p.id]
        assert p.display_name == row["nombre_ficticio"]
        assert row["trayectoria"].strip() in p.cv_text
        assert all(i.strip() and ";" not in i for i in p.interests + p.offers)
        assert {"p12_mayor_frustracion", "seniority", "sector", "area", "anos_experiencia_total"} <= p.extra.keys()


def test_nova_profiles_absent_are_ignored(tmp_path):
    people = load_seed("nova-claude-hackathon", nova_path=tmp_path / "nova_profiles.json")
    assert len(people) == 30
    assert all(p.source == "dataset" for p in people)


def test_nova_profiles_present_are_added(tmp_path):
    nova = Person(id="N001", source="nova", display_name="Nova person", headline="CTO, fintech", city="Madrid",
                  cv_text="Ten years building payments.")
    path = tmp_path / "nova_profiles.json"
    path.write_text(json.dumps([nova.model_dump()]), encoding="utf-8")
    people = load_seed("nova-claude-hackathon", nova_path=path)
    assert len(people) == 31
    assert people[-1] == nova


@needs_kit
def test_committed_attendees_match_the_build():
    assert ATTENDEES.read_text(encoding="utf-8") == dump_people(build_attendees())


def test_seed_reads_committed_json(tmp_path):
    people = load_seed("nova-claude-hackathon", nova_path=tmp_path / "nova_profiles.json")
    assert [p.id for p in people] == [p["id"] for p in json.loads(ATTENDEES.read_text(encoding="utf-8"))]


def test_seed_without_attendees_json_says_how_to_build(tmp_path):
    with pytest.raises(FileNotFoundError, match="build_attendees"):
        load_seed("nova-claude-hackathon", attendees_path=tmp_path / "attendees.json")
