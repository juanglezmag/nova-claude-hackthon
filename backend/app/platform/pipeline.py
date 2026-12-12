"""Part 4. The pipeline that joins Parts 1 to 3. Owned by Part 4; it only calls public functions."""
from __future__ import annotations

import logging
import os
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, wait
from typing import Callable

from app import agents, matching, people
from app.contracts import DEFAULT_EVENT, AgentCard, MatchResult, Person, RunEvent
from app.people import highlights
from app.platform import auth, cache, company_route, events, intros, settings, tombstone, usage
from app.platform import runs as runlog
from app.platform.store import store

Emit = Callable[[RunEvent], None]

logger = logging.getLogger(__name__)


def _int_env(name: str, default: int) -> int:
    try:
        v = int(os.getenv(name, ""))
    except ValueError:
        return default
    return v if v > 0 else default


MAX_PARALLEL = _int_env("PIPELINE_MAX_PARALLEL", 5)


class PartTimeout(Exception):
    """A part did not answer within PART_TIMEOUT_S."""


class ConversationCancelled(Exception):
    """Raised inside on_turn once the run stopped waiting for that conversation, so a late one stops spending."""


def _ms(t0: float) -> int:
    return int((time.perf_counter() - t0) * 1000)


def _call_part(fn, timeout: float, *args, **kwargs):
    """Call a part in a helper daemon thread and wait at most `timeout` seconds. Returns (value, usage tally).
    Raises PartTimeout when it takes longer (the thread cannot be killed; its result is dropped); an exception
    of the part itself is re-raised here. The usage tally is opened in the helper thread, where the part runs."""
    box: dict = {}
    finished = threading.Event()

    def target() -> None:
        with usage.stage() as u:
            box["u"] = u
            try:
                box["v"] = fn(*args, **kwargs)
            except BaseException as e:           # handed to the caller's thread
                box["e"] = e
        finished.set()

    threading.Thread(target=target, daemon=True, name="part").start()
    if not finished.wait(timeout):
        raise PartTimeout(getattr(fn, "__name__", "part"))
    if "e" in box:
        raise box["e"]
    return box["v"], box["u"]


seed_state = {"status": "pending", "people": 0, "cards_built": 0, "cards_reused": 0, "errors": []}
_seed_lock = threading.Lock()


def card_for(p: Person) -> tuple[AgentCard, bool]:
    """Card for a person, reusing the saved one when the person's data has not changed. Returns (card, reused)."""
    hit = cache.cached_card(p)
    if hit:
        return hit, True
    card = agents.build_card(p)
    cache.save_card(p, card)
    return card, False


def seed() -> None:
    """Safe to repeat. A person whose data has not changed keeps the saved card and build_card is not called.
    A card that fails is recorded in seed_state["errors"] and skipped; the boot goes on.
    Cards are built in parallel but stored in the order Part 1 returned the people."""
    with _seed_lock:
        seed_state.update(status="running", errors=[], cards_built=0, cards_reused=0)
        try:
            attendees = people.load_event_attendees(DEFAULT_EVENT.id)
        except Exception as e:
            seed_state.update(status="error")
            seed_state["errors"].append(str(e)[:200])
            raise

        def build(p: Person):
            try:
                if p.source == "nova":             # build plan section 0: never an agent for a real Nova person
                    raise ValueError("real Nova profile in the event seed")
                return (p, *card_for(p))       # always the card cached for THIS data, never whatever store.cards holds
            except Exception as e:
                logger.exception("seed: build_card failed for %s", p.id)
                store.cards.pop(p.id, None)
                return p, None, f"{p.id}: {type(e).__name__}: {e}"[:200]

        with ThreadPoolExecutor(max_workers=max(1, MAX_PARALLEL), thread_name_prefix="seed") as ex:
            built = list(ex.map(build, attendees))
        for p, card, reused in built:                       # single thread, input order
            if card is None:
                seed_state["errors"].append(reused)
                continue
            store.people[p.id] = p
            store.cards[p.id] = card
            seed_state["cards_reused" if reused is True else "cards_built"] += 1
        seed_state.update(status="done", people=len(store.people))


VERDICT_PUBLIC = runlog.VERDICT_PUBLIC


def _is_live(card) -> bool:
    """A profile someone signed up with: its pair never comes back (its card is new), so its text is not kept."""
    person = store.people.get(card.person_id)
    return person is not None and person.source == "live"


def _public_verdict(v) -> dict:
    """What the live stream may carry of a verdict (Part 3 decision, #47 and PR #60). Never `evidence` (quotes) or
    `dealbreaker_hit`. `outcome` is included once the contract has it."""
    d = v.model_dump()
    return {k: d[k] for k in VERDICT_PUBLIC if k in d}


def _public_candidate(c) -> dict:
    """The shortlist event carries no `why`: Part 3 writes it with the model reading the candidate's vault secrets."""
    return {"person_id": c.person_id, "prefilter_score": c.prefilter_score}


def _fallback_verdict(conv, v) -> bool:
    """A conversation shorter than Part 2's own minimum or a judge that fell back after an error (0 and 0, no
    reasons) is not worth replaying. A normal early stop at 2 or 3 turns is a result and is cached."""
    return len(conv.turns) < MIN_CACHED_TURNS or (v.value_for_a == 0 and v.value_for_b == 0 and not v.reasons)


MIN_CACHED_TURNS = 2        # = agents.conversation.MIN_TURNS: below it converse already treats a cut as an error

def _env_int(name: str, default: int, low: int = 1) -> int:
    try:
        return max(low, int(os.getenv(name, str(default))))
    except ValueError:
        return default


# Nova warm-ups waiting at once; extra ones are skipped, never queued. This bounds the rate of new searches (a
# search keeps running in Part 1 after its wait ends), not Part 1's own concurrency.
WARM_MAX = _env_int("NOVA_WARM_MAX", 2)
WARM_TTL_S = _env_int("NOVA_WARM_TTL_S", 3600)     # after this a query may be warmed again (Part 1's cache expires)
WARM_KEEP = 500                                     # remembered queries at most (POST /profiles has no token)
_warm_slots = threading.BoundedSemaphore(WARM_MAX)
_warmed: dict[str, float] = {}
_warm_lock = threading.Lock()


def warm_nova(card: AgentCard) -> bool:
    """Warms Part 1's Nova cache with the same query a run would make, in a daemon thread. At most WARM_MAX at once
    (POST /profiles has no token, so this must not open unbounded searches); a query already warmed is skipped.
    Returns whether a warm-up started. Never raises."""
    query = " ".join(card.wants).strip()
    if not query:
        return False
    with _warm_lock:
        at = _warmed.get(query)
        if at is not None and time.monotonic() - at < WARM_TTL_S:
            return False
        if not _warm_slots.acquire(blocking=False):
            return False
        if len(_warmed) >= WARM_KEEP:
            _warmed.pop(next(iter(_warmed)))           # oldest first
        _warmed[query] = time.monotonic()

    def target() -> None:
        found = False
        try:
            found = bool(people.search_nova(query, limit=NOVA_OUTSIDE))
        except Exception:
            logger.exception("nova warm-up failed for %s", card.person_id)
        finally:
            if not found:                              # search_nova gives [] on failure or timeout: not warmed
                with _warm_lock:
                    _warmed.pop(query, None)
            _warm_slots.release()

    threading.Thread(target=target, daemon=True, name="nova-warm").start()
    return True


def _public_result(r) -> dict:
    return {"a_id": r.a_id, "b_id": r.b_id, "is_match": r.is_match, "score": r.score,
            "conversation_id": r.conversation_id, "verdict": _public_verdict(r.verdict)}


MAX_STANDS = 4                                   # stand people added to a candidate's shortlist, outside k (run time grows with each)


def _fair_record(person_id: str):
    """The runner's event record when it is a job fair (EventRecord.stands set by the organiser) and the runner is not a
    stand; else None. Events without stands run exactly as before."""
    try:
        rec = events.record(events.event_of(person_id))
    except Exception:
        logger.warning("could not read the event of %s; no stands", person_id, exc_info=True)
        return None
    if rec is None or rec.stands is None or person_id in rec.stands:
        return None
    return rec


def _event_stands(person_id: str, pool: list[AgentCard]) -> list[str]:
    """Job fair, company route (#214): one stand per company (company_route.fronts_with_card): its hiring agent, or its
    team agent when the hiring agent has no card, at most MAX_STANDS companies. Other team agents are not talked to: the
    hiring agent routes to them. The default list of seeded recruiters is not used here. A stand gets no stands."""
    rec = _fair_record(person_id)
    if rec is None:
        return []
    return company_route.fronts_with_card(rec, {c.person_id for c in pool})[:MAX_STANDS]


def _team_agents(person_id: str) -> set[str]:
    """The fair's team agents, left out of a candidate's pool so no shortlist picks them (company route, #214)."""
    rec = _fair_record(person_id)
    return company_route.team_ids(rec) if rec is not None else set()


ROUTE_REASON_MAX = 120


def _route_reason(r: MatchResult) -> str:
    """#309 review (Emilio 6): why the candidate is routed, short and clean: the judge's first public reason (the "why
    you fit" the candidate already sees), one line, at most ROUTE_REASON_MAX characters. Never text of the private
    conversation; only the candidate is shown it (main._row)."""
    from app.platform import mcp_server
    first = next((x for x in r.verdict.reasons if isinstance(x, str) and x.strip()), "")
    return mcp_server.public_line(first, ROUTE_REASON_MAX)


def _routes(person_id: str, matches: list[MatchResult]) -> dict[str, tuple[str, str]]:
    """Company route: for each match with a company's hiring agent, the team agent it named and why, by match id."""
    rec = _fair_record(person_id)
    if rec is None:
        return {}
    out = {}
    for r in matches:
        other = r.b_id if r.a_id == person_id else r.a_id
        try:
            if (team := company_route.route(rec, other, store.conversations.get(r.conversation_id))) is not None:
                out[r.conversation_id] = (team, _route_reason(r))
        except Exception:
            logger.exception("company route failed for a match of %s", person_id)
    return out


def _add_stands(cands: list, stands: list[str], person_id: str) -> list:
    """With the shortlist mocked: the stands go after the picks, the same way Part 3's shortlist_with_stands puts them."""
    if not stands:
        return cands
    from app.contracts import Candidate
    have = {c.person_id for c in cands}
    return cands + [Candidate(person_id=s, prefilter_score=0.5, why="A stand at this event")
                    for s in stands if s not in have and s != person_id]


NOVA_OUTSIDE = 3                                 # people from Nova shown outside the room, per run


def _has_agent(pid: str) -> bool:
    """Build plan section 0: real Nova profiles never get an agent. Cards saved for them by older versions are skipped."""
    p = store.people.get(pid)
    return not (p and p.source == "nova")


OUTSIDE_MAX_CHARS = 200


def _clip(v) -> str:
    return v.strip()[:OUTSIDE_MAX_CHARS] if isinstance(v, str) else ""


def _outside_item(p) -> dict:
    """Public fields only, shaped like contracts.OutsideItem (#63) so it moves to Brief.outside unchanged.
    Text from an outside service: plain strings, clipped; anything odd is dropped. The front shows it as text."""
    why = (p.extra or {}).get("why")
    why = [why] if isinstance(why, str) else why if isinstance(why, list) else []
    why = [w for w in (_clip(x) for x in why) if w][:3]
    return {"person_id": _clip(p.id), "display_name": _clip(p.display_name) or "Nova profile",
            "headline": _clip(p.headline), "why": why}


def _nova_outside(query: str) -> list[dict]:
    """Runs in a part thread. Builds its own list and returns it, so a late return can never change an emitted event."""
    items: list[dict] = []
    seen: set[str] = set()
    for p in people.search_nova(query, limit=NOVA_OUTSIDE):
        if getattr(p, "source", None) != "nova":
            logger.warning("search_nova returned a %r person (%s); skipped", getattr(p, "source", None), getattr(p, "id", "?"))
            continue
        if p.id in seen or p.id in store.people:            # duplicate, or someone already at the event
            continue
        try:
            items.append(_outside_item(p))
            seen.add(p.id)
        except Exception:
            logger.exception("skipping one Nova profile")
    return items


EMAIL_WAIT_S = 10


def _email_brief(person_id: str, results: list[MatchResult], outside: list[dict]) -> bool | None:
    """D9 (#55): Part 1 emails the brief to a live attendee who left an address: whether it went out, or None when there
    is nobody to email. Waits EMAIL_WAIT_S at most; never raises."""
    p = store.people.get(person_id)
    if p is None or p.source != "live" or not p.email or tombstone.is_erased(person_id):
        return None
    results = [r for r in results if not (tombstone.is_erased(r.a_id) or tombstone.is_erased(r.b_id))]
    try:
        brief = people.build_brief(person_id, results, store.people, outside)
        return bool(_call_part(people.send_brief, EMAIL_WAIT_S, p, brief)[0])
    except Exception as e:
        logger.warning("brief email failed for %s: %s", person_id, type(e).__name__)
        return False


def _prepare_highlights(person_id: str, results: list[MatchResult]) -> None:
    """BEER4 (#337): after `done`, the highlights of this run's conversations with people are made in the background, so
    the Beer tab opens with them. Only conversations the tab lists (intros.beer_results: no stands, no dealbreakers, a
    live participant). Its own thread and never raises: the run does not wait for it."""
    def target() -> None:
        try:
            listed = intros.beer_results(person_id)
            highlights.prepare([r.conversation_id for r in results if r.conversation_id in listed])
        except Exception:
            logger.exception("preparing the highlights failed for %s", person_id)

    try:
        if results and not highlights.use_mock():
            threading.Thread(target=target, daemon=True, name="highlights-run").start()
    except Exception:
        logger.exception("preparing the highlights failed for %s", person_id)


def run(person_id: str, emit: Emit = lambda e: None, k: int = 5, with_nova: bool = True,
        cancel: threading.Event | None = None, *, run_id: str | None = None) -> list[MatchResult]:
    """Joins the parts. One deadline (RUN_TIMEOUT_S from the start) covers everything: the Nova search, the shortlist and
    all candidates; every call to a part also has PART_TIMEOUT_S (or what is left of the deadline if less).
    Each candidate ends in exactly one `result` or one `error`. Whatever happens, `done` is the last event."""
    deadline = time.monotonic() + settings.run_timeout_s()
    lock = threading.RLock()
    run_id = run_id or "run_" + uuid.uuid4().hex[:12]
    db = store.db
    abandoned = threading.Event()                # the run stopped waiting: late conversations stop at their next turn
    outcome: dict[str, str] = {}                 # candidate id to "result" or "error": first one wins, under `lock`
    got: dict[str, MatchResult] = {}
    stage_of: dict[str, str] = {}                # candidate id to the stage it is in, for the timeout error
    closed = False
    outside: list[dict] = []                    # real Nova people: never an agent, a card or a conversation

    def remaining() -> float:
        return max(0.0, deadline - time.monotonic())

    def part_t() -> float:
        return min(settings.part_timeout_s(), remaining())

    def cancelled() -> bool:
        return cancel is not None and cancel.is_set()

    def safe_emit(ev: RunEvent) -> None:
        with lock:
            if closed or ev.data.get("with") in outcome:      # nothing after done or after a candidate settled
                return
            emit(ev)

    def settle(cid: str, kind: str, ev: RunEvent, r: MatchResult | None = None) -> bool:
        """The one event that closes a candidate. False if it already had one (or the run is over)."""
        with lock:
            if closed or cid in outcome:
                return False
            emit(ev)
            outcome[cid] = kind
            if r is not None:
                got[cid] = r
            return True

    def log(fn, *a, **kw) -> None:
        try:
            fn(db, run_id, *a, **kw)
        except Exception:
            logger.exception("run log write failed (run=%s)", run_id)

    def error(with_id: str | None, stage: str, e: Exception) -> None:
        logger.exception("pipeline %s failed (with=%s)", stage, with_id, exc_info=e)
        data = {"stage": stage, "message": f"{stage} timed out" if isinstance(e, PartTimeout) else f"{stage} failed"}
        if with_id is not None:
            data["with"] = with_id
        try:
            ev = RunEvent(type="error", data=data)
            if with_id is None:
                safe_emit(ev)
            else:
                settle(with_id, "error", ev)
        except Exception:
            logger.exception("emit of error event failed (stage=%s, with=%s)", stage, with_id)

    def finish(errors_base: int) -> list[MatchResult]:
        """Saves the results, writes the run row, and only then emits done (the last event)."""
        nonlocal closed
        with lock:
            results = sorted(got.values(), key=lambda r: (r.is_match, r.score), reverse=True)
            errors = errors_base + sum(1 for v in outcome.values() if v == "error")

            def save() -> None:
                nonlocal results
                results = [r for r in results if not (tombstone.is_erased(r.a_id) or tombstone.is_erased(r.b_id))]
                if results or not errors:
                    store.results[person_id] = results
                else:    # only errors: keep the last good results. Old results beat an empty demo screen; the stream
                         # still says matches 0, and /matches returns the earlier list.
                    store.results.setdefault(person_id, [])

            tombstone.write_unless_erased([person_id], save)      # a deleted profile gets no results back
            # C10 books only for a person someone owns: a seeded or simulated runner (scripts/warm.sh before the doors
            # open) books nobody, so it never fills the tables or the stands' timetable (#309 review, Zheng).
            # A company's agent never books from its own run: candidates book (one meeting per company holds) (#309 r2).
            if not tombstone.is_erased(person_id) and auth.has_owner(person_id) and not intros.is_stand(person_id):
                try:      # C10: the agents book every match's meeting before done, so the screen shows it at once
                    matched = [r for r in results if r.is_match]      # a company's hiring agent books its team (#214)
                    intros.book_matches(person_id, matched, _routes(person_id, matched))
                except Exception:
                    logger.exception("booking meetings failed (run=%s)", run_id)
            matches = sum(r.is_match for r in results)
            log(runlog.end, "done", conversations=len(results), errors=errors, matches=matches)
            if not closed:
                data = {"matches": matches, "errors": errors}
                if (emailed := _email_brief(person_id, results, outside)) is not None:     # only with an address
                    data["emailed"] = emailed
                emit(RunEvent(type="done", data=data))
                closed = True
        _prepare_highlights(person_id, results)
        return results

    log(runlog.begin, person_id, k, with_nova)
    errors = 0
    try:
        me = store.cards[person_id]
    except Exception as e:
        error(None, "shortlist", e)
        return finish(1)
    if with_nova and " ".join(me.wants).strip():
        try:   # Nova never eats the whole budget; only a finished search is used
            outside, _ = _call_part(_nova_outside, min(part_t(), remaining() * settings.nova_share()), " ".join(me.wants))
        except Exception as e:
            errors += 1
            error(None, "nova", e)
    t0 = time.perf_counter()
    try:
        pool = [c for pid, c in list(store.cards.items())          # only people from the runner's own event
                if pid != person_id and _has_agent(pid) and events.same_event(person_id, pid)]
        stands = _event_stands(person_id, pool)
        teams = _team_agents(person_id) - set(stands)              # a team fronting its company stays (no hiring card)
        pool = [c for c in pool if c.person_id not in teams]      # company route: the hiring agent routes to them
        if stands and "shortlist" not in settings.mock_parts():
            cands, u = _call_part(matching.shortlist_with_stands, part_t(), me, pool, k=k, stands=stands)
        else:
            cands, u = _call_part(matching.shortlist, part_t(), me, pool, k=k)
            cands = _add_stands(cands, stands, person_id)
        log(runlog.stage, "shortlist", _ms(t0), model=u.model, input_tokens=u.input_tokens, output_tokens=u.output_tokens)
    except Exception as e:
        log(runlog.stage, "shortlist", _ms(t0), ok=False, error=type(e).__name__)
        error(None, "shortlist", e)
        return finish(errors + 1)
    log(runlog.candidates, len(cands))
    safe_emit(RunEvent(type="shortlist", data={"candidates": [_public_candidate(c) for c in cands], "outside": outside}))

    def save_conv(conv) -> bool:
        """Store a conversation unless one of its two people was deleted meanwhile (checked atomically with the delete)."""
        return tombstone.write_unless_erased([conv.a_id, conv.b_id, person_id],
                                             lambda: store.conversations.__setitem__(conv.id, conv))

    def task(c) -> None:
        """Ends with one result or one error for the candidate, or with nothing if the run was cancelled or abandoned."""
        if cancelled() or abandoned.is_set():
            return
        cid = c.person_id
        stage = stage_of[cid] = "converse"
        stale = threading.Event()                # this conversation timed out: its turns stop
        t0 = time.perf_counter()

        def gone() -> bool:                      # either side was deleted while the conversation ran
            return tombstone.is_erased(person_id) or tombstone.is_erased(cid)

        def stop() -> bool:
            return cancelled() or abandoned.is_set() or stale.is_set() or cid in outcome or gone()

        try:
            other = store.cards[cid]

            def on_turn(t):
                if abandoned.is_set() or stale.is_set() or cancelled() or gone():
                    raise ConversationCancelled(cid)      # stop calling Claude, not only stop emitting (ask #109)
                safe_emit(RunEvent(type="turn", data={"with": cid, **t.model_dump()}))

            key, hit = None, None
            try:                                 # reading the cache never takes the candidate down: a miss goes live
                key = cache.pair_key(me, other, settings.max_turns())
                hit = cache.get_pair(key)
            except Exception:
                logger.exception("pair cache read failed (run=%s, with=%s)", run_id, cid)
            if hit:                              # pair cache: replay the saved turns, no call to converse or judge
                conv, v = hit
                conv = conv.model_copy(update={"id": "conv_" + uuid.uuid4().hex})   # own id: no clash between runs
                delay = settings.replay_turn_delay_s()
                for t in conv.turns:
                    if stop():
                        return
                    on_turn(t)
                    if delay:
                        abandoned.wait(delay)
                if stop():
                    return
                log(runlog.stage, "converse", _ms(t0), cid, model=runlog.CACHED)
                if not save_conv(conv):
                    return
                log(runlog.stage, "judge", 0, cid, model=runlog.CACHED)
            else:
                try:
                    conv, u = _call_part(agents.converse, part_t(), me, other, max_turns=settings.max_turns(), on_turn=on_turn)
                except PartTimeout:
                    stale.set()
                    raise
                if stop():
                    return
                log(runlog.stage, "converse", _ms(t0), cid, model=conv.model or u.model,
                    input_tokens=u.input_tokens or conv.input_tokens, output_tokens=u.output_tokens or conv.output_tokens)
                if not save_conv(conv):
                    return
                stage = stage_of[cid] = "judge"
                t0 = time.perf_counter()
                try:
                    v, u = _call_part(matching.judge, part_t(), conv, me, other)
                except PartTimeout:
                    stale.set()
                    raise
                if stop():
                    return
                log(runlog.stage, "judge", _ms(t0), cid, model=u.model, input_tokens=u.input_tokens, output_tokens=u.output_tokens)
                try:
                    if key is not None and not _is_live(me) and not _is_live(other) and not _fallback_verdict(conv, v):
                        tombstone.write_unless_erased(   # only a conversation that finished and was judged in time,
                            [person_id, cid], lambda: cache.put_pair(key, conv, v))     # and of two people still here
                except Exception:
                    logger.exception("pair cache write failed (run=%s)", run_id)
            safe_emit(RunEvent(type="verdict", data={**_public_verdict(v), "with": cid}))
            stage = stage_of[cid] = "decide"
            t0 = time.perf_counter()
            try:
                r, _ = _call_part(matching.decide, part_t(), v, conv.id)
            except PartTimeout:
                stale.set()
                raise
            if stop():
                return
            log(runlog.stage, "decide", _ms(t0), cid)
            settle(cid, "result", RunEvent(type="result", data={**_public_result(r), "with": cid}), r)
        except ConversationCancelled:
            return
        except Exception as e:
            if not abandoned.is_set():
                log(runlog.stage, stage, _ms(t0), cid, ok=False, error=type(e).__name__)
                error(cid, stage, e)

    ex = ThreadPoolExecutor(max_workers=max(1, min(len(cands), MAX_PARALLEL)), thread_name_prefix=run_id)
    futs = {ex.submit(task, c): c for c in cands}
    _, late = wait(futs, timeout=remaining())
    abandoned.set()                                           # late tasks stop at their next turn
    ex.shutdown(wait=False, cancel_futures=True)              # no `with`: its exit would wait for hung threads
    for f in late:
        cid = futs[f].person_id
        st = stage_of.get(cid, "converse")
        settle(cid, "error", RunEvent(type="error", data={"stage": st, "message": f"{st} timed out", "with": cid}))
    return finish(errors)
