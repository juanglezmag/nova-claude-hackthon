"""Part 4. Delete my profile: everything the platform keeps about one attendee (DELETE /profiles/{pid}).

Order: the tombstone first (from then on no run can write this person back, and no new run starts for them), then the
run of theirs in flight is cancelled, then the deletes. A run of someone else that has them as a candidate keeps going
without them. Removed: person, agent card, edit token (last, so a retry after a crash still works), own results,
conversations the person took part in and their beer highlights (and the other attendees' results that point at them), intros they sent or
received, their runs with events and stage timings, their name inside other people's runs (events and stage rows),
pair_cache rows that include them, and Part 3's private vault entry (app.matching.vault.delete, which holds the
secrets, ask items, do_not_tell and reveal choices that the interview confirm stores for live sign-ups).
Part 2's in-memory post-call debriefs of both sides of their conversations are dropped (app.agents.debrief.forget).
Part 3's in-memory interviews are Part 3's to forget: erase calls app.interview.routes.forget(pid) if it exists
(ask on the team board); until then those drafts stay in that process. The card_cache stays because it is keyed by a
hash of the content, not by person (it holds no conversation text).
"""
from __future__ import annotations

import importlib
import logging

from app.platform import auth
from app.platform import runs as runlog
from app.platform import tombstone
from app.platform.store import store

log = logging.getLogger("platform.erase")


def _part3(pid: str) -> None:
    """Calls into Part 3. If the vault cannot delete, raise: the token stays (erase_profile does not reach it) and the
    owner can retry. The interview forget is best effort."""
    try:
        forget = getattr(importlib.import_module("app.interview.routes"), "forget", None)
        if forget:
            forget(pid)
    except ImportError:
        pass                                                   # the interview router is not in this build
    except Exception:
        log.exception("erase %s: interview forget failed", pid)
    try:
        from app.matching import vault
        vault.delete(pid)
    except Exception:
        log.exception("erase %s: vault.delete failed", pid)
        raise


def _forget_debriefs(pid: str) -> None:
    """Part 2's in-memory debriefs of every conversation `pid` took part in, both sides. Best effort: a missing module
    or an error is logged and the delete goes on."""
    try:
        forget = getattr(importlib.import_module("app.agents.debrief"), "forget", None)
        if forget:
            forget(pid)
    except ImportError:
        pass                                                   # the debrief module is not in this build
    except Exception:
        log.exception("erase %s: debrief forget failed", pid)


def erase_profile(pid: str) -> dict:
    """Delete everything about `pid`. Returns what was removed, as counts. Safe to repeat."""
    tombstone.mark(pid)
    runlog.runs.forget(pid)                     # cancels the run in flight and drops its runs from memory
    _forget_debriefs(pid)                       # after the tombstone (debrief._remember refuses erased people), and
                                                # before the steps that can raise, so a retry never skips it
    convs = [cid for cid, c in store.conversations.items() if pid in (c.a_id, c.b_id)]
    for cid in convs:
        store.conversations.pop(cid, None)
        store.highlights.pop(cid, None)             # BEER1: they quote the erased person's card
    gone = set(convs)
    for owner, rows in store.results.items():           # other attendees' results that point at this person
        if owner == pid:
            continue
        keep = [r for r in rows if pid not in (r.a_id, r.b_id) and r.conversation_id not in gone]
        if len(keep) != len(rows):
            store.results[owner] = keep
    store.results.pop(pid, None)
    from app.platform import intros as intros_mod     # here: intros imports modules that import this one
    with intros_mod._lock:                           # #309 review: a booking in flight cannot re-add one after this
        intros = [i.id for i in store.intros.values() if pid in (i.from_id, i.to_id, i.a_id, i.b_id)]
        for iid in intros:
            store.intros.pop(iid, None)
        for oid, o in list(store.slot_offers.items()):       # meetings v2: freed places offered to them or from their stand
            if pid in (o.candidate_id, o.stand_id):
                store.slot_offers.pop(oid, None)
            elif pid in o.skipped:
                store.slot_offers[oid] = o.model_copy(update={"skipped": [x for x in o.skipped if x != pid]})
    db = store.db
    other_runs = runlog.runs.scrub(pid)                 # before run_stages goes: it finds runs by their events
    run_ids = [r["id"] for r in db.q("SELECT id FROM runs WHERE person_id=?", (pid,))]
    for rid in run_ids:
        db.x("DELETE FROM run_events WHERE run_id=?", (rid,))
        db.x("DELETE FROM run_stages WHERE run_id=?", (rid,))
    db.x("DELETE FROM runs WHERE person_id=?", (pid,))
    db.x("DELETE FROM run_stages WHERE with_id=?", (pid,))
    pairs = db.x("DELETE FROM pair_cache WHERE a_id=? OR b_id=?", (pid, pid))
    store.cards.pop(pid, None)
    store.people.pop(pid, None)
    from app.platform import recruiters         # here: recruiters pulls in modules that import this one
    recruiters.forget_indexes()
    _part3(pid)
    auth.drop_connector_tokens(pid)             # already dead through the tombstone; this frees the rows
    store.edit_tokens.pop(pid, None)
    store.event_of.pop(pid, None)
    return {"conversations": len(convs), "intros": len(intros), "runs": len(run_ids), "other_runs": other_runs,
            "pair_cache": pairs}
