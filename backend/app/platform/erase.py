"""Part 4. Delete my profile: everything the platform keeps about one attendee (DELETE /profiles/{pid}).

Removed: person, agent card, edit token (last, so a retry after a crash still works), own results, conversations the
person took part in (and the other attendees' results that point at them), intros they sent or received, their runs
with events and stage timings, and pair_cache rows that include them. Not touched: Part 3's private vault
(app.matching.vault) holds entries only for the demo cluster, never for live sign-ups, and the card_cache stays
because it is keyed by a hash of the content, not by person (it holds no conversation text).
"""
from __future__ import annotations

from app.platform import runs as runlog
from app.platform.store import store


class RunInFlight(Exception):
    """A run of this profile is still going; erasing now would let it write the data back."""


def erase_profile(pid: str) -> dict:
    """Delete everything about `pid`. Returns what was removed, as counts. Raises RunInFlight and deletes nothing."""
    if not runlog.runs.forget(pid):
        raise RunInFlight(pid)
    convs = [cid for cid, c in store.conversations.items() if pid in (c.a_id, c.b_id)]
    for cid in convs:
        store.conversations.pop(cid, None)
    gone = set(convs)
    for owner, rows in store.results.items():           # other attendees' results that point at this person
        if owner == pid:
            continue
        keep = [r for r in rows if pid not in (r.a_id, r.b_id) and r.conversation_id not in gone]
        if len(keep) != len(rows):
            store.results[owner] = keep
    store.results.pop(pid, None)
    intros = [i.id for i in store.intros.values() if pid in (i.from_id, i.to_id, i.a_id, i.b_id)]
    for iid in intros:
        store.intros.pop(iid, None)
    db = store.db
    run_ids = [r["id"] for r in db.q("SELECT id FROM runs WHERE person_id=?", (pid,))]
    for rid in run_ids:
        db.x("DELETE FROM run_events WHERE run_id=?", (rid,))
        db.x("DELETE FROM run_stages WHERE run_id=?", (rid,))
    db.x("DELETE FROM runs WHERE person_id=?", (pid,))
    db.x("DELETE FROM run_stages WHERE with_id=?", (pid,))
    pairs = db.x("DELETE FROM pair_cache WHERE a_id=? OR b_id=?", (pid, pid))
    store.cards.pop(pid, None)
    store.people.pop(pid, None)
    store.edit_tokens.pop(pid, None)
    return {"conversations": len(convs), "intros": len(intros), "runs": len(run_ids), "pair_cache": pairs}
