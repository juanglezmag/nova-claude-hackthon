"""Read-only facts from the kit for the deterministic matching rules: current employers, target companies (p26),
hiring (p23), job change, level, area, p11 and the p22 mentoring topic. Loaded once, lazily, through JSON_DIR.

Only kit people (R###) have facts; anyone else gets None. Nothing here is sent to a model or shown to anyone.
"""
from __future__ import annotations

import json
import logging
import re
import threading
from dataclasses import dataclass

from app.platform.paths import JSON_DIR

log = logging.getLogger(__name__)

SELF_EMPLOYED = "Por cuenta propia"
_lock = threading.Lock()
_facts: "dict[str, Facts] | None" = None


@dataclass(frozen=True)
class Facts:
    person_id: str
    employer_ids: frozenset[str]  # current jobs only, self-employment excluded
    target_ids: frozenset[str]  # p26, as company ids
    hiring: bool  # p23 "Sí, ..."
    job_change: bool  # same rule as the vault's job_change secret
    seniority: str
    area: str
    wants_text: str  # p11
    mentoring_text: str  # p22_tema_mentoria


def is_job_change(row: dict) -> bool:
    situacion = row.get("p01_situacion_laboral", "")
    employed = situacion.startswith("Empleado/a") or situacion.startswith("Funcionario/a")
    return situacion == "Empleado/a y buscando cambio" or ("Cambiar de trabajo" in row.get("p10_objetivos", "") and employed)


def _build(row: dict, jobs: list[dict]) -> Facts:
    current = {j["empresa_id"] for j in jobs
               if j.get("actual") == "Sí" and j.get("empresa") != SELF_EMPLOYED and j.get("empresa_id")}
    return Facts(
        person_id=row["id"],
        employer_ids=frozenset(current),
        target_ids=frozenset(re.findall(r"\bE\d+\b", row.get("p26_empresas_objetivo", "") or "")),
        hiring=(row.get("p23_contratando") or "").startswith("Sí"),
        job_change=is_job_change(row),
        seniority=row.get("seniority", "") or "",
        area=row.get("area", "") or "",
        wants_text=row.get("p11_conexiones_que_buscas", "") or "",
        mentoring_text=row.get("p22_tema_mentoria", "") or "",
    )


def _load() -> dict[str, Facts]:
    global _facts
    with _lock:
        if _facts is None:
            try:
                rows = json.loads((JSON_DIR / "respuestas.json").read_text(encoding="utf-8"))
                history = json.loads((JSON_DIR / "historial_laboral.json").read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                log.warning("kit facts unavailable (%s)", type(exc).__name__)
                return {}  # not cached: the next call retries
            jobs: dict[str, list[dict]] = {}
            for h in history:
                jobs.setdefault(h.get("persona_id", ""), []).append(h)
            _facts = {r["id"]: _build(r, jobs.get(r["id"], [])) for r in rows if r.get("id")}
        return _facts


def facts(person_id: str) -> Facts | None:
    return _load().get(person_id)


def _reset() -> None:
    """Test hook."""
    global _facts
    with _lock:
        _facts = None
