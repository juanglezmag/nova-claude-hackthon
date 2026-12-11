"""The dataset kit must be reachable from the backend, locally, in CI and in the Docker image."""
from app.platform.paths import CSV_DIR, JSON_DIR, KIT_DIR


def test_kit_is_reachable():
    assert KIT_DIR.is_dir(), f"dataset kit not found at {KIT_DIR}"
    for table in ("respuestas", "historial_laboral", "empresas", "relaciones", "cuestionario"):
        assert (CSV_DIR / f"{table}.csv").is_file()
        assert (JSON_DIR / f"{table}.json").is_file()
