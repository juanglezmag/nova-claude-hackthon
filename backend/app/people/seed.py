"""Event seed: attendees picked from the synthetic networking dataset (read only).

The kit is read through `app.platform.paths.JSON_DIR` (the Docker image ships it, see #14).

Records are joined by `id` / `persona_id`, never by name. Answers come as they are in the
dataset (some are empty, some in English or Catalan); nothing here translates or fails on them.
"""
from __future__ import annotations

import json
from pathlib import Path

from app.contracts import DEFAULT_EVENT, Person
from app.people.scrub import scrub_contact
from app.platform.paths import JSON_DIR

SEED_SIZE = 30
AGE_RANGES = ("25-34", "35-44")
EVENT_CHANNELS = ("Eventos presenciales del sector", "Meetups y quedadas", "Ferias y congresos")


def split_answer(value: str | None) -> list[str]:
    return [part.strip() for part in (value or "").split(";") if part.strip()]


def goes_to_events(row: dict) -> bool:
    return any(channel in split_answer(row.get("p05_canales")) for channel in EVENT_CHANNELS)


def pick_attendees(rows: list[dict], city: str, size: int = SEED_SIZE) -> list[dict]:
    """Niche (city, 25-44), event goers first, then the rest; each group ordered by id."""
    niche = sorted((r for r in rows if r.get("ciudad") == city and r.get("edad_rango") in AGE_RANGES),
                   key=lambda r: r["id"])
    return ([r for r in niche if goes_to_events(r)] + [r for r in niche if not goes_to_events(r)])[:size]


def job_line(job: dict) -> str:
    end = "actualidad" if job.get("actual") == "Sí" else (job.get("fin") or "")
    company = job.get("empresa", "")
    if job.get("descripcion"):
        company += f" ({job['descripcion']})"
    place = f", {job['ciudad']}" if job.get("ciudad") else ""
    return f"- {job.get('puesto', '')} en {company}{place}, {job.get('inicio', '')} a {end}".rstrip()


def build_cv_text(row: dict, jobs: list[dict]) -> str:
    parts = [(row.get("trayectoria") or "").strip()]
    if jobs:
        parts.append("Historial laboral:\n" + "\n".join(job_line(j) for j in sorted(jobs, key=lambda j: j.get("orden", 0))))
    return "\n\n".join(p for p in parts if p)


def to_person(row: dict, jobs: list[dict]) -> Person:
    headline = ", ".join(x for x in (row.get("rol_actual"), row.get("sector")) if x)
    extra = {
        "p09_reto_profesional": row.get("p09_reto_profesional", ""),
        "p12_mayor_frustracion": row.get("p12_mayor_frustracion", ""),
        "p16_horas_mes_networking": row.get("p16_horas_mes_networking"),
        "seniority": row.get("seniority", ""),
        "sector": row.get("sector", ""),
        "area": row.get("area", ""),
        "anos_experiencia_total": row.get("anos_experiencia_total"),
    }
    hours = row.get("p16_horas_mes_networking")
    if hours not in (None, ""):
        extra["ask"] = [f"Dedico unas {hours} horas al mes a networking."]
    if "p25_que_te_hace_contestar" in row:
        extra["p25_que_te_hace_contestar"] = row["p25_que_te_hace_contestar"]
    if row.get("p22_tema_mentoria"):
        extra["p22_tema_mentoria"] = row["p22_tema_mentoria"]
    return Person(
        id=row["id"],
        source="dataset",
        display_name=scrub_contact(row.get("nombre_ficticio", "")),
        headline=scrub_contact(headline),
        city=row.get("ciudad", ""),
        cv_text=scrub_contact(build_cv_text(row, jobs)),
        interests=split_answer(row.get("p10_objetivos")) + split_answer(row.get("p11_conexiones_que_buscas")),
        offers=split_answer(row.get("p22_puede_ayudar")),
        extra=extra,
    )


def load_event_attendees(event_id: str, dataset_dir: Path = JSON_DIR) -> list[Person]:
    """The event niche from the kit. v1 has a single event; its city defines the niche.

    Only dataset people attend. Nova profiles are never attendees (docs/build-plan.md, section 0).
    """
    rows = json.loads((dataset_dir / "respuestas.json").read_text(encoding="utf-8"))
    history = json.loads((dataset_dir / "historial_laboral.json").read_text(encoding="utf-8"))
    jobs_by_id: dict[str, list[dict]] = {}
    for job in history:
        jobs_by_id.setdefault(job["persona_id"], []).append(job)
    return [to_person(r, jobs_by_id.get(r["id"], [])) for r in pick_attendees(rows, DEFAULT_EVENT.city)]
