"""Private vault: what each person keeps secret or only offers when asked.

Seeded lazily from the kit for every kit attendee of the event plus the demo cluster; people without an entry
(QR sign-ups, Nova, simulated S### and H### attendees) return None and are scored on public data only. State is optionally
snapshotted to a JSON file (env PART3_STATE) shared with the interview router via sections.
"""

import json
import logging
import os
import re
import tempfile
import threading
import time
from pathlib import Path

from pydantic import BaseModel

from app.interview.card import CardItem, InterviewCard, secret_items
from app.platform.paths import JSON_DIR

RECRUITERS = {"R151", "R170", "R198"}
DEMO_IDS = ["R151", "R152", "R153", "R170", "R171", "R172", "R198", "R023"]
SELF_EMPLOYED = "Por cuenta propia"

log = logging.getLogger(__name__)
_lock = threading.RLock()
_entries: "dict[str, VaultEntry]" = {}
_deleted: set[str] = set()  # deleted ids: the kit top-up must never bring them back
_ready = False


class RevealedItem(BaseModel):
    """What a person chose to reveal, frozen at reveal time: a later interview may reuse the id with new text."""
    id: str
    category: str
    text: str


class VaultEntry(BaseModel):
    person_id: str
    secrets: list[CardItem] = []
    ask: list[CardItem] = []
    public_text: str = ""
    employer_ids: list[str] = []
    do_not_tell: list[str] = []
    do_not_tell_markers: list[str] = []  # markers of exclusion items ("acme"), matched on word boundaries
    is_recruiter: bool = False
    revealed: dict[str, list[str]] = {}  # intro id -> revealed item ids whose current text is still what was revealed
    revealed_items: dict[str, list[RevealedItem]] = {}  # intro id -> the revealed items as they read at reveal time


# ---- snapshot: one JSON object, one section per writer ----

def _state_path() -> Path | None:
    p = os.getenv("PART3_STATE")
    return Path(p) if p else None


def _read_all(path: Path) -> dict:
    """The whole snapshot. Absent file is normal; an unreadable one is quarantined so no write clobbers it."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("snapshot is not an object")
        return data
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as exc:
        aside = path.with_name(f"{path.name}.corrupt-{int(time.time())}")
        try:
            os.replace(path, aside)
            moved = f"moved to {aside}"
        except OSError:
            moved = "could not be moved aside"
        log.warning("snapshot %s unreadable (%s), %s", path, type(exc).__name__, moved)
        return {}


def save_section(name: str, data) -> None:
    """Read-merge-write one section of the snapshot, atomically. No-op when PART3_STATE is unset."""
    path = _state_path()
    if path is None:
        return
    with _lock:
        merged = _read_all(path)
        merged[name] = data
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(merged, f)
            os.replace(tmp, path)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise


def load_section(name: str):
    """The stored section, or None when there is no snapshot or no such section."""
    path = _state_path()
    if path is None:
        return None
    with _lock:
        return _read_all(path).get(name)


def save() -> None:
    """Best-effort: a failed write is logged, in-memory state stays authoritative."""
    with _lock:
        try:
            save_section("vault", {pid: e.model_dump() for pid, e in _entries.items()})
            save_section("vault_deleted", sorted(_deleted))
        except OSError as exc:
            log.error("vault snapshot write failed (%s): %s", type(exc).__name__, _state_path())


def load() -> bool:
    """Replace the in-memory entries with the snapshot's. True if a snapshot section was found."""
    global _entries
    raw = load_section("vault")
    if not isinstance(raw, dict):
        return False
    try:
        loaded = {pid: VaultEntry.model_validate(v) for pid, v in raw.items()}
    except ValueError as exc:
        log.warning("vault section invalid (%s), ignoring it", type(exc).__name__)
        return False
    deleted = load_section("vault_deleted")
    with _lock:
        _entries = loaded
        _deleted.clear()
        _deleted.update(d for d in (deleted if isinstance(deleted, list) else []) if isinstance(d, str))
    return True


# ---- kit seed ----

def _names(p26: str) -> list[str]:
    return [n for n in (re.sub(r"\s*\(E\d+\)\s*", " ", part).strip() for part in p26.split(";")) if n]


def _employed(situacion: str) -> bool:
    return situacion.startswith("Empleado/a") or situacion.startswith("Funcionario/a")


def _hiring_text(row: dict) -> str:
    """"Hiring now" or "Hiring in the next 6 months" (p23). The kit has no field for the role or level being hired;
    the hirer's role and area are already in public_text."""
    return "Hiring now" if "ahora" in row.get("p23_contratando", "") else "Hiring in the next 6 months"


def _build_entry(row: dict, jobs: list[dict]) -> VaultEntry:
    pid = row["id"]
    recruiter = pid in RECRUITERS
    current = [j for j in jobs if j.get("actual") == "Sí" and j.get("empresa") != SELF_EMPLOYED]
    employer_ids = [j["empresa_id"] for j in current if j.get("empresa_id")]
    secrets: list[CardItem] = []
    ask: list[CardItem] = []

    situacion = row.get("p01_situacion_laboral", "")
    if situacion == "Empleado/a y buscando cambio" or (
        "Cambiar de trabajo" in row.get("p10_objetivos", "") and _employed(situacion)
    ):
        secrets.append(CardItem(
            id="job_change", tier="secret", category="goal", text="Quietly open to a job change",
            markers=["cambiar de trabajo", "buscando cambio", "job change", "open to a move"],
        ))
    if row.get("p23_contratando", "").startswith("Sí"):
        hiring = CardItem(
            id="hiring", tier="ask" if recruiter else "secret", category="offer", text=_hiring_text(row),
            markers=["contratando", "hiring"],
        )
        (ask if recruiter else secrets).append(hiring)
    names = _names(row.get("p26_empresas_objetivo", ""))
    if names:
        ask.append(CardItem(
            id="target_companies", tier="ask", category="goal",
            text="would like contacts at: " + ", ".join(names),
        ))

    parts = [row.get("rol_actual", ""), *(j.get("empresa", "") for j in current), row.get("area", "")]
    return VaultEntry(
        person_id=pid, secrets=secrets, ask=ask, public_text=" ".join(p for p in parts if p),
        employer_ids=employer_ids, is_recruiter=recruiter,
    )


def default_seed_ids() -> list[str]:
    """Every kit attendee Part 1 seeds for the event (source "dataset"), then DEMO_IDS, without repeats.
    S### and H### attendees have no kit row and get no entry. If the attendee list fails, the demo cluster only."""
    try:
        from app import people
        from app.contracts import DEFAULT_EVENT

        attendees = [p.id for p in people.load_event_attendees(DEFAULT_EVENT.id) if p.source == "dataset"]
    except Exception as exc:
        log.warning("attendee list unavailable (%s), seeding the demo cluster only", type(exc).__name__)
        attendees = []
    return list(dict.fromkeys([*attendees, *DEMO_IDS]))


def seed_from_kit(ids: list[str] | None = None) -> int:
    """Build entries from the kit for `ids` (default: every kit attendee plus the demo cluster). Returns how many."""
    wanted = list(ids) if ids is not None else default_seed_ids()
    try:
        rows = {r["id"]: r for r in json.loads((JSON_DIR / "respuestas.json").read_text(encoding="utf-8"))}
        history = json.loads((JSON_DIR / "historial_laboral.json").read_text(encoding="utf-8"))
    except (OSError, ValueError, KeyError) as exc:
        log.warning("kit seed failed (%s)", type(exc).__name__)
        return 0
    jobs: dict[str, list[dict]] = {}
    for h in sorted(history, key=lambda h: h.get("orden", 0)):
        jobs.setdefault(h.get("persona_id", ""), []).append(h)
    count = 0
    with _lock:
        for pid in wanted:
            if pid in rows:
                _entries[pid] = _build_entry(rows[pid], jobs.get(pid, []))
                count += 1
    return count


def _ensure() -> None:
    global _ready
    with _lock:
        if _ready:
            return
        if not load():
            if _state_path() is not None and load_section("vault") is not None:
                log.warning("vault snapshot unusable, falling back to the kit seed")
            if seed_from_kit() == 0:
                return  # seed failed: stay not ready so the next call retries
        else:
            # A snapshot written before the seed grew lacks the new attendees: add the missing ones from the kit,
            # never touching an entry the snapshot has (interview cards, reveals).
            missing = [pid for pid in default_seed_ids() if pid not in _entries and pid not in _deleted]
            if missing:
                seed_from_kit(missing)
        _ready = True


def _reset() -> None:
    """Test hook: forget all in-memory state so the next call seeds again."""
    global _entries, _ready
    with _lock:
        _entries = {}
        _deleted.clear()
        _ready = False


# ---- public API ----

def get(person_id: str) -> VaultEntry | None:
    _ensure()
    with _lock:
        entry = _entries.get(person_id)
        return entry.model_copy(deep=True) if entry else None


def put_card(card: InterviewCard, public_text: str, employer_ids: list[str] | None = None) -> VaultEntry:
    """Store an interview card. Secrets already in the entry whose ids the card does not carry (kit-seeded
    `job_change`, `hiring`) are kept with their markers. An empty card never wipes an existing entry."""
    _ensure()
    with _lock:
        _deleted.discard(card.person_id)  # stored again on purpose: no longer a deletion
        old = _entries.get(card.person_id)
        if old is not None and not card.items:
            kept = old.model_copy(deep=True, update={
                "public_text": public_text or old.public_text,
                "employer_ids": list(employer_ids) if employer_ids is not None else list(old.employer_ids),
            })
            _entries[card.person_id] = kept
            save()
            return kept.model_copy(deep=True)
        new_ids = {i.id for i in card.items}
        carried = [s.model_copy(deep=True) for s in (old.secrets if old else []) if s.id not in new_ids]
        exclusions = [i for i in card.items if i.category == "exclusion"]
        entry = VaultEntry(
            person_id=card.person_id,
            secrets=secret_items(card) + carried,
            ask=[i for i in card.items if i.tier == "ask"],
            public_text=public_text,
            employer_ids=employer_ids if employer_ids is not None else (old.employer_ids if old else []),
            do_not_tell=[i.text for i in exclusions],
            do_not_tell_markers=list(dict.fromkeys(m for i in exclusions for m in i.markers if m.strip())),
            is_recruiter=card.person_id in RECRUITERS,
            **_carry_reveals(old, secret_items(card) + carried),
        )
        _entries[card.person_id] = entry
        save()
        return entry.model_copy(deep=True)


def _snapshot(item: CardItem) -> RevealedItem:
    return RevealedItem(id=item.id, category=item.category, text=item.text)


def _carry_reveals(old: VaultEntry | None, secrets: list[CardItem]) -> dict:
    """Keep every reveal snapshot. An id stays in `revealed` only while its current secret still reads as revealed,
    so a reader that looks ids up in `secrets` never shows text the person did not choose."""
    if old is None:
        return {"revealed": {}, "revealed_items": {}}
    old_own = {s.id: s for s in old.secrets}
    now = {s.id: s.text for s in secrets}
    items: dict[str, list[RevealedItem]] = {}
    for intro_id, ids in old.revealed.items():  # entries saved before snapshots existed: freeze them from the old text
        have = {r.id for r in old.revealed_items.get(intro_id, [])}
        items[intro_id] = [r.model_copy() for r in old.revealed_items.get(intro_id, [])]
        items[intro_id] += [_snapshot(old_own[k]) for k in ids if k not in have and k in old_own]
    for intro_id, snaps in old.revealed_items.items():
        items.setdefault(intro_id, [r.model_copy() for r in snaps])
    text_at_reveal = {(i, r.id): r.text for i, snaps in items.items() for r in snaps}
    revealed = {i: [k for k in ids if now.get(k) == text_at_reveal.get((i, k))] for i, ids in old.revealed.items()}
    return {"revealed": revealed, "revealed_items": items}


def revealed_items(person_id: str, intro_id: str) -> list[dict]:
    """The items `person_id` revealed for this intro, with the text they had when revealed (never today's text)."""
    entry = get(person_id)
    if entry is None:
        return []
    return [r.model_dump() for r in entry.revealed_items.get(intro_id, [])]


def reveal_options(person_id: str) -> list[CardItem]:
    entry = get(person_id)
    return list(entry.secrets) if entry else []


def record_reveal(person_id: str, intro_id: str, item_ids: list[str]) -> list[CardItem]:
    """Store which of the person's own secrets they chose to reveal. Raises ValueError on foreign ids."""
    _ensure()
    with _lock:
        entry = _entries.get(person_id)
        if entry is None:
            raise ValueError("no vault entry")
        own = {i.id: i for i in entry.secrets}
        unknown = [i for i in item_ids if i not in own]
        if unknown:
            raise ValueError("item ids are not this person's secrets")
        entry.revealed[intro_id] = list(item_ids)
        entry.revealed_items[intro_id] = [_snapshot(own[i]) for i in item_ids]
        save()
        return [own[i] for i in item_ids]


def delete(person_id: str) -> None:
    _ensure()
    with _lock:
        _entries.pop(person_id, None)
        _deleted.add(person_id)
        save()
