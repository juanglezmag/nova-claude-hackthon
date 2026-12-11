"""Part 1: event seed from the dataset and CV parsing."""
import json

from app import people as people_part
from app.people.seed import goes_to_events, load_event_attendees  # the dataset part; simulated ones: test_simulate
from app.platform.paths import JSON_DIR

EVENT = "nova-claude-hackathon"


def kit_rows() -> dict[str, dict]:
    return {r["id"]: r for r in json.loads((JSON_DIR / "respuestas.json").read_text(encoding="utf-8"))}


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


def test_parse_cv_extracts_text(real_parts):
    pdf = make_pdf(b"BT /F1 12 Tf 72 720 Td (Senior Product Manager in Madrid) Tj ET")
    assert "Senior Product Manager in Madrid" in people_part.parse_cv(pdf)


def test_parse_cv_without_text_returns_empty(real_parts):
    assert people_part.parse_cv(make_pdf(b"0 0 m 100 100 l S")) == ""


def test_parse_cv_not_a_pdf_returns_empty(real_parts):
    assert people_part.parse_cv(b"not a pdf at all") == ""


def test_seed_is_thirty_people_from_madrid():
    people = load_event_attendees(EVENT)
    assert len(people) == 30
    assert all(p.source == "dataset" for p in people)
    assert len({p.id for p in people}) == 30
    assert all(p.id.startswith("R") for p in people)
    assert all(p.city == "Madrid" for p in people)
    assert all(p.cv_text.strip() for p in people)
    assert all(p.display_name and p.headline for p in people)


def test_seed_is_niche_with_event_goers_first():
    rows = kit_rows()
    people = load_event_attendees(EVENT)
    assert all(rows[p.id]["edad_rango"] in ("25-34", "35-44") for p in people)
    niche_goers = {r["id"] for r in rows.values()
                   if r["ciudad"] == "Madrid" and r["edad_rango"] in ("25-34", "35-44") and goes_to_events(r)}
    assert len(niche_goers) == 23
    assert {p.id for p in people[:23]} == niche_goers
    assert [p.id for p in people] == [p.id for p in load_event_attendees(EVENT)]


def test_seed_maps_fields_by_id_and_keeps_private_info_in_extra():
    rows = kit_rows()
    for p in load_event_attendees(EVENT):
        row = rows[p.id]
        assert p.display_name == row["nombre_ficticio"]
        assert row["trayectoria"].strip() in p.cv_text
        assert all(i.strip() and ";" not in i for i in p.interests + p.offers)
        assert {"p12_mayor_frustracion", "seniority", "sector", "area", "anos_experiencia_total"} <= p.extra.keys()
        assert not row["p12_mayor_frustracion"] or row["p12_mayor_frustracion"] not in p.cv_text


def test_seed_keeps_goal_and_networking_hours_for_the_agent_card():
    rows = kit_rows()
    people = load_event_attendees(EVENT)
    for p in people:
        assert p.extra["p09_reto_profesional"] == rows[p.id].get("p09_reto_profesional", "")
        assert p.extra["p16_horas_mes_networking"] == rows[p.id].get("p16_horas_mes_networking")
        assert not p.extra["p09_reto_profesional"] or p.extra["p09_reto_profesional"] not in p.cv_text
    assert any(p.extra["p09_reto_profesional"] for p in people)


def test_seed_never_includes_nova_profiles():
    assert all(p.source == "dataset" for p in load_event_attendees(EVENT))
