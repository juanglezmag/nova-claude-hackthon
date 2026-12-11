# Part 4 (Platform): implementation plan

Written Friday 11 Dec 2026, 22:25; section 0 and section 7 re-checked against GitHub at 23:10. Owner: @emiliomolinaroman. Scope: `backend/app/main.py`, `backend/app/platform/`, CI, Docker, deploy and their tests. Nothing in `people/`, `agents/`, `matching/`, `interview/` or `contracts.py` is edited by this plan.

**How to read it.** Sections 1 to 3 say what to do and when. Section 4 holds the designs. Section 5 is the API the front builds on. Sections 6 to 8 are deploy, CI and the Saturday runbook. Section 11 is the checklist. Appendix A is reference code.

**What is verified and what is not.** Every claim below is marked one of three ways:

- **[verified]** I ran it. Most of it on a scratch copy of the skeleton at commit `3edb552`: a full prototype of this design (parallel run, SQLite store, run registry with replay, caches, run log, double yes) passed 49 tests, three runs in a row, plus three mutation checks (sequential pool, no cap, no cancel: each made tests fail). It was also run under `uvicorn` with a file database and read with `curl -N`: turns arrived interleaved in real time, `: ping` lines in between, and after a restart on the same file the seed built 0 cards and the old run replayed.
- **[ported, not run]** Code adapted from that prototype to the repo as it is tonight (PR #13 event shapes, intros module). The port was cut short, so run the tests before trusting it.
- **[not verified]** Read in documentation or assumed. Railway facts come from Railway's docs as read on 11 Dec; pricing and exact dashboard steps were not tried.

## 0. State of the repo at 23:10 (read this first)

The repo moved several times while this plan was being written. This is what `git fetch` and `gh pr list` showed at 23:10:

| Item | State | What it means for this plan |
|---|---|---|
| #3 skeleton, #11 `backend/pytest.ini` | merged to `main` | Bare `pytest -q` works (it failed with `ModuleNotFoundError: No module named 'app'` before #11) [verified] |
| #13 `part4/parallel-pipeline`: thread pool, per-candidate `error`, `done` always last, `cancel`, `: ping` heartbeat | **merged to `main`** (21:0x UTC) | It is the base of section 4.1, which lists what it still lacks |
| #43 `part4/ci`: `backend-ci.yml` (ruff, pytest) | **merged to `main`** | Section 7 |
| #14 `d4-repo-setup`: Dockerfile built from the **repo root** with the kit inside, pinned requirements, `railway.toml`, `app/platform/paths.py`, `CLAUDE.md`, `ci.yml` reduced to the Docker job | **merged to `main`** (`b19e6b4`) | It settles deploy: Railway **Root Directory empty**, not `backend/` |
| #50 `part4/intros`: `intros.py`, `models.py`, `store.intros`, routes, tests | open, committed (`138e2c2`) | Section 4.6 reviews it |
| #51 `b1-web-skeleton`: minimal front over SSE | open | Check which paths and events it calls (see 0.1) |
| **#48 `chore/contract-pivot` and #49 `feat/people-seed`** | **merged into `jgm/develop`, not into `main`** | See 0.1. This is the most important open point |
| Deploy, SQLite, run registry with replay, caches, run log, mock switch, readiness | not started on `main` | Sections 3 and 4 |

Before 22:20 I assembled `main` + #14 + #13 + the intros work in a scratch folder: after fixing one import conflict in `main.py`, **63 tests passed** [verified then; not re-run on today's `main`].

### 0.1 Two lines of work have diverged: `main` and `jgm/develop`

`origin/jgm/develop` (`c27a168`) holds a second version of Part 4's own files, written on top of the skeleton **before** #13 and #14, together with a change to `contracts.py`. Read with `git show origin/jgm/develop:<path>` [verified by reading; nothing was run]:

| | `main` (`b19e6b4`) plus #50 | `jgm/develop` (`c27a168`) |
|---|---|---|
| `contracts.py` | unchanged from the skeleton | `MatchResult` gains `id` and `status` (`proposed`, `requested`, `accepted`, `declined`); `Verdict.outcome` (`yes`, `yes_if`, `no`); `Person.email` and `consent_at`; new `Brief`, `BriefItem`, `OutsideItem`; `RunEvent.type` gains `brief` |
| Paths | `/event`, `/profiles`, `GET /profiles/{pid}/run` | `/events/{slug}`, `/events/{slug}/profiles`, `POST /profiles/{pid}/runs`, `GET /runs/{run_id}/stream`, `GET /profiles/{pid}/brief`, `PATCH /profiles/{pid}/agent`, `DELETE /profiles/{pid}` (the build plan's API) |
| Pipeline | parallel (#13), `done` data `{"matches", "errors"}` | sequential (no thread pool), emits `brief`, `done` data `{"matches", "brief"}`; Nova people become `outside` items with no conversation |
| Runs | one run per GET, cancelled on disconnect | `platform/runs.py`: `Run` with an in-memory event list, `start(person_id, work)`, `follow()` replays from the start. No heartbeat, no `Last-Event-ID`, no single flight, error text is `str(e)` |
| Double yes | `intros.py` (#50): separate `Intro`, `/intros/{iid}/accept` | on the match itself: `store.matches`, `MatchResult.status`, `/matches/{mid}/request`, `/accept`, `/decline`, `pending_requests_for`, `MAX_PENDING_REQUESTS = 4` |
| Mock | none | `MOCK_LLM`, default `"1"` |
| Files only on `main` | `paths.py`, `ruff.toml`, pins, `test_pipeline_parallel.py`, `railway.toml`, CI | not there (it branched earlier) |

**Consequences.**

1. The team must choose the base **tonight** (decision 0 in section 10). Merging `jgm/develop` into `main` as it is would undo #13 and #14 in `pipeline.py`, `main.py` and the requirements, and would conflict with #50.
2. Sections 4.1 to 4.5 and 4.8 (threads and timeout, run registry, SQLite, caches, run log, mock switch) are designs that hold on either base. Section 5 (paths and event shapes), section 4.6 (double yes) and the reference code in Appendix A are written for `main` plus #50. If `jgm/develop` wins, keep the designs and change the names:

| This plan | On `jgm/develop` |
|---|---|
| `runs.py` `RunState`, `RunManager` (Appendix A.8) | extend its `Run` and `start`: add the `id:` line and `Last-Event-ID`, the heartbeat, single flight per profile, persistence of events, generic error text |
| `GET /profiles/{pid}/run` attach or replay | the same rule inside `POST /profiles/{pid}/runs`: return the run in flight, or the last finished one when the card has not changed |
| `store.intros` table | `store.matches` and `store.briefs` tables. `delete_person` rebuilds `self.matches` and edits `brief.items` in place: with the write-through `Table` it must assign whole values instead |
| `intros.py` cap and crossed request | `pending_requests_for` and the three `/matches/{mid}/...` routes; check and write must run under one lock |
| fakes and `MOCK_PARTS` | keep `MOCK_LLM` as the alias for all groups; note its default is `"1"` there, so production must set `MOCK_LLM=0` |
| `done` data `{"matches", "errors"}` | one shape must win; the front in #51 depends on it |
| parallel `run` of #13 | port #13 onto its `run` (it is sequential today) and emit `brief` before `done` |

3. A contract change needs two approvals per the rules merged in #14; #48 went into `jgm/develop`, so `main` has not seen it.

## 1. Goal, definition of done, and what Part 4 does not do

**Goal.** The deployed backend runs the whole product for a new person, live, on Sunday at 15:30: sign up, watch 5 agent conversations stream at once, get match or no match with at least one Nova Recruiter candidate, and complete a double yes between two phones.

**Done (README, Part 4):** "the deployed URL runs a full live run for a new profile and streams every event". Concretely, all of these hold against the Railway URL:

1. `scripts/smoke.sh https://<url>` exits 0 with every part real (`"mock_parts": []` in `/health`): it creates a profile, reads `shortlist`, `turn`, `verdict`, `result`, `done` from the stream, and finds results.
2. The run takes under 90 s (build plan, "Done means" point 2). The number comes from `GET /runs/{id}`.
3. A restart does not lose people, cards, conversations, results or intros, and builds no cards again (`/ready` shows `cards_built: 0`).
4. A dropped connection does not start a second paid run: the client reconnects and gets the rest of the same run.
5. The fifth pending request to one person is refused, and an intro appears only after both said yes.
6. CI is green on `main` and nobody deploys after the Sunday freeze.

**Part 4 does not:**

- Edit `people/`, `agents/`, `matching/`, `interview/` or `contracts.py`. If a fix belongs there, open an issue for its owner.
- Write prompts, the judge, the shortlist or the eval.
- Expose any endpoint that sends a message or launches a campaign through Nova. Requests and intros live only in our own store. Nothing in this plan calls a Nova tool other than through Part 1's `search_nova`.
- Build the front. It only keeps section 5 true.

## 2. Problems in what exists today (the team should know)

1. **A dropped connection costs a second run, and can lose the first.** On `main` (from #13), `gen()` ends with `cancel.set()`, so a Wi-Fi blip cancels the candidates not yet started, and the browser's `EventSource` reconnects by itself, which calls `GET /profiles/{pid}/run` again and starts a new run from zero. #13 tells the front to close on `done`, but that does not cover a drop mid-run. Fix: section 4.2.
2. **No time limit on a run.** #13 uses `with ThreadPoolExecutor(...)` and `pool_ex.map`, and the `with` exit waits for every thread. One hung call hangs the run and the stream. The installed SDK (`anthropic` 2.20.0) has a read timeout of 600 s and 2 retries by default [verified by reading its constants], so one stuck request can take up to 30 minutes. Fix: section 4.1 and a request to Parts 2 and 3 (section 10).
3. **`create_profile` and `add_intro` are `async def` and call sync functions** (`people.parse_cv`, `agents.build_card`, `interview.intro_from_media`). Once those call Claude, each sign-up freezes the event loop: every open stream and `/health` stall for those seconds. Fix: make both plain `def` and read with `cv.file.read()` (FastAPI then runs them in a worker thread).
4. **`pipeline.seed()` runs at import and rebuilds every card on every boot.** With the real `build_card` that is about 30 Claude calls per restart, per test session and per CI job, and CI has no key. The tests in #13 wrap `converse`, `judge` and `decide` but still rely on the stub `shortlist` and `build_card`, so they will fail in CI the day Parts 2 and 3 merge real code. Fix: sections 4.3 and 4.8.
5. **`GET /profiles/{pid}/card` returns `private_goal` and `dealbreakers` for any id**, and seeded ids (`R001`...) are listed by `/event/attendees`. Fix: full card only for `source == "live"`, public fields for the rest.
6. **`search_nova` runs inside every run** with no time limit, and its people stay in the pool for ever (#13 added the `try`, not the limit). Fix: section 4.1, and seed Nova people once at boot (section 4.3).
7. **The stub judge can never produce a match**: it returns 3 and 3, `decide` computes 60, and `MATCH_THRESHOLD` is 65. In stub mode `done` always says `matches: 0` and `POST /matches/{id}/request` always answers `not_a_match`, so the double yes cannot be tried by hand or by the front until Part 3 is real. Fix: the platform fake judge returns 4 and 4 (Appendix A, `fakes.py`).
8. **Two API descriptions disagree.** `docs/build-plan.md` section 4 lists `/events/{slug}/profiles`, `/profiles/{id}/runs`, `/runs/{run_id}/stream`, events `score` and `brief`. The code has `/profiles`, `GET /profiles/{pid}/run`, events `verdict` and `result`. The front must build on the code (section 5); the build plan should say so.
9. **The intros work uses other paths than the README**: `POST /intros/{iid}/accept|decline` instead of `/matches/{id}/accept|decline`, with body `{"by": ...}`. It is a sound design (section 4.6), but issue #44 and the front need the real paths. It also keeps intros only in memory.
10. **Contract gaps, with no contract change needed:** `MatchResult` has no id and no status (the intros work uses `conversation_id` as the match id, which is right); only `Conversation` carries tokens, so `build_card`, `shortlist` and `judge` are invisible to cost logging unless they report it (section 4.5).
11. **Two diverging lines, `main` and `jgm/develop`, both rewriting `main.py`, `pipeline.py` and `store.py`, one with a contract change** (section 0.1).
12. **Deploy brief and repo disagree.** The README on `main` still says "root `backend/`". #14 changes it to the repo root, because the Docker build needs `kit_hackathon_networking/`, which is outside `backend/`. Follow #14.

## 3. Ordered steps

Branch names follow the build-plan task ids (`CLAUDE.md` in #14). One PR per step, reviewed by someone from another part. Before each PR: `cd backend && pytest -q && ruff check .`.

### Tonight, until 23:00

| # | Time box | Step | Files | Proof it is done |
|---|---|---|---|---|
| T1 | 10 min | **Agree the base with @juanglezmag** (section 0.1): `main` with #13, #14 and #50, or `jgm/develop`. Write the answer in issue #7. Everything below assumes `main`; section 0.1 has the name mapping otherwise. | none | The decision is written in the issue |
| T2 | 25 min | **Deploy the skeleton to Railway** (section 6): service from the repo, Root Directory empty, one variable tonight: `ALLOWED_ORIGINS=*` (the stubs need no key; `MOCK_PARTS` only exists after S1). Generate the domain. Post the URL in the group and in issue #39. | Railway only | `curl -fsS https://<url>/health` returns `"ok": true`; `curl -N https://<url>/profiles/<id>/run` prints events |
| T3 | 15 min | Get #50 (intros) reviewed and merged, or parked if the double yes will live on `MatchResult.status` (section 0.1). Closes #44 either way. | as in the PR | `gh pr checks 50` green; `pytest -q` on the branch |
| T4 | if time | Tell the team the five requests in section 10 (they change what Parts 2 and 3 write tomorrow morning). | group chat | Message sent |

**Cut line:** T2 is the only step that must not slip. T3 can move to Saturday 9:00.

### Saturday 9:00 to 10:30

| # | Time box | Step and PR | Files | Tests to add | Proof |
|---|---|---|---|---|---|
| S1 | 20 min | **PR `d3-mock-switch`** (issue #40). Offline fakes and the flag that installs them; tests stop depending on the other parts' stubs; sync endpoints. Section 4.8. | new `platform/settings.py`, `platform/fakes.py`, `platform/parts.py`, `tests/conftest.py`; `main.py` (call `parts.apply_mocks()` before the seed, the two `async def` become `def`, `/health` gains `mock_parts`) | `test_mocks.py`: with `MOCK_PARTS=all` a monkeypatched `agents.build_card` that raises is never reached; `apply_mocks("")` restores the real functions; `/health` lists the groups | `pytest -q`; `MOCK_PARTS=all FAKE_TURN_DELAY_MS=700 uvicorn app.main:app` then `scripts/smoke.sh` |
| S2 | 25 min | **PR `d5-sqlite-store`** (issue #42). Same `Store` attributes, written through to SQLite; seed that reuses cards; `/ready`. Sections 4.3 and 4.4. | new `platform/db.py`, `platform/cache.py`; `platform/store.py`, `platform/pipeline.py` (`seed`, `card_for`), `main.py` (`/ready`, `bootstrap()`), root `railway.toml` unchanged | `test_store.py`: everything survives `Store(path)` reopened, folder created if missing, delete persists, iterate while writing. `test_seed.py`: second seed builds 0 cards; a changed person rebuilds only that card; a removed dataset person leaves the pool; one bad card or Nova down does not stop the boot; pool order equals Part 1's order | `pytest -q`; locally `DB_PATH=./data/app.db uvicorn ...`, stop, start, `curl -s localhost:8000/ready` shows `"cards_built": 0` |
| S3 | 10 min | **Railway volume** (section 6.3): add the volume at `/data`, set `DB_PATH=/data/app.db`, `SEED_MODE=background`. | Railway only | `curl -s https://<url>/ready` shows `"db": "/data/app.db"`; create a profile, redeploy, `GET /profiles/<id>/card` still answers |
| S4 | 30 min | **PR `a5-run-registry`** (issues #19, #20). Run registry (single flight, replay, `Last-Event-ID`), run timeout, pair cache, run log, `/runs/{id}`, `/metrics`. Sections 4.1, 4.2, 4.4, 4.5. | new `platform/runs.py`, `platform/usage.py`; `platform/pipeline.py`, `main.py` | `test_runs.py`: second GET replays and calls `converse` zero times; `fresh=1` starts a new run and the pair cache makes it free; a card change makes the next GET a new run; `Last-Event-ID: 2` resumes at 3; id past the end gives 204; two readers get the same events; `POST /runs` twice returns one `run_id`; a hung conversation ends in `error` `converse timed out` and `done`; turns are streamed even if `converse` ignores `on_turn`; `usage.record` lands in the stage row; run limit gives 429 | `pytest -q` including the tests of #13 unchanged (`tests/test_pipeline_parallel.py`; its two `cancel` tests call `pipeline.run` directly and keep passing because `cancel` stays); `scripts/smoke.sh` |

**Cut line for 10:30:** S1 and S2 must be merged, because integration needs the flag and the store. If S4 is not merged by 10:30, integration starts without it and S4 lands at 12:00; nothing in the runbook depends on it except the timings read from `/runs/{id}` (use the smoke script's stopwatch meanwhile).

### Saturday 10:30 to 12:00: integration

Section 8. One variable change per step, smoke test after each.

### Saturday afternoon: hardening (13:00 to 21:00)

| # | Step | Proof |
|---|---|---|
| H1 | Intros persisted and the request list ready for the front (section 4.6). `DELETE /profiles/{pid}` for live profiles (issue #45). | Restart keeps a pending request; delete removes person, card, results, conversations and intros |
| H2 | Two live profiles at once: run two smoke scripts in parallel. Read `/metrics`. If there are 429s from Claude in the server log, lower `PIPELINE_MAX_PARALLEL` to 3; if the run p95 is over 90 s, ask Part 2 for shorter turns or lower effort (section 10). | Both pass; `GET /metrics` shows `run_duration_ms.p95` under 90000 |
| H3 | Warm the cache for the seeded people shown in the demo: `scripts/warm.sh` loops `curl -sN https://<url>/profiles/R0xx/run > /dev/null` over the chosen ids, one at a time. No admin endpoint. | The second `GET` of each returns in under 1 s; `pair_cache_entries` grew |
| H4 | CORS for the Vercel domain and its preview links: `ALLOWED_ORIGINS=https://<prod-domain>` and `ALLOWED_ORIGIN_REGEX=https://.*\.vercel\.app`. | The front on Vercel completes a run from a phone |
| H5 | Rehearsal at 21:00 with the timer. Write the fix list. | Fix list in the group |

### Sunday morning: freeze

| When | Step |
|---|---|
| 9:00 to 11:00 | Fixes from the list only, one PR each. No new endpoints. |
| 11:00 | Clean the pool: delete every test profile (`scripts/purge_live.sh`: list `/event/attendees`, `DELETE` each `source == "live"`). Warm the cache again. |
| 11:30 | Back up the database from the service shell (`railway ssh`): `python -c "import sqlite3; sqlite3.connect('/data/app.db').execute(\"VACUUM INTO '/data/backup-sun.db'\")"`. |
| 12:00 | **Freeze.** Turn off deploy on merge for the Railway service (a merge to `main` during the demo would restart the backend; with a volume every deploy has a short outage). Note the deployed commit from `/health` `version`. |
| 14:30 | Two full rehearsals, venue Wi-Fi and phone hotspot. `scripts/smoke.sh` once before each. |
| On stage | If a live run stalls: the stream still ends with `done` at `RUN_TIMEOUT_SECONDS`. If Claude is down: open the two profiles prepared in rehearsal; their runs replay from the database without any call. Last resort: the video. |

## 4. Designs

### 4.1 Concurrency in `pipeline.run` (on top of #13)

**Threads, not asyncio.** The parts are sync functions that call the sync SDK; blocking HTTP releases the GIL, and asyncio would need the same thread pool underneath or async signatures, which the contract forbids. #13 already does this with `ThreadPoolExecutor` and one task per candidate, which keeps each candidate's events in order for free (`turn`..., `verdict`, `result`), under one emit lock that gives a total order. Keep it.

Changes to make in `run`, all backwards compatible (`cancel` stays; new keyword-only `run_id` and `include`):

```python
def run(person_id: str, emit: Emit = lambda e: None, k: int = 5, with_nova: bool = True,
        cancel: threading.Event | None = None, *, run_id: str | None = None,
        include: list[str] | None = None) -> list[MatchResult]:
```

1. **Run timeout.** Replace the `with ThreadPoolExecutor` and `map` by submit, wait, and a shutdown that does not wait:

   ```python
   ex = ThreadPoolExecutor(max_workers=max(1, min(len(cands), MAX_PARALLEL)), thread_name_prefix=run_id)
   futs = {ex.submit(task, c): c for c in cands}
   done, late = wait(futs, timeout=settings.run_timeout_s())      # RUN_TIMEOUT_SECONDS, default 150
   abandoned.set()                                                # late tasks stop at their next turn
   ex.shutdown(wait=False, cancel_futures=True)                   # no `with`: its exit waits for hung threads
   for f in late:
       dead.add(futs[f].person_id)
       errors += 1
       safe_emit(RunEvent(type="error", data={"stage": "converse", "with": futs[f].person_id, "message": "converse timed out"}))
   outcomes = [f.result() for f in futs if f in done]             # shortlist order, not completion order
   ```

   `safe_emit` drops any event whose `with` is in `dead`, and everything after `done`. A thread cannot be killed, so `on_turn` raises a private `ConversationCancelled` when `abandoned` is set: the next turn of a late conversation stops it and stops its cost. This only works if `converse` lets exceptions from `on_turn` pass (request 3 in section 10) [verified in the prototype: the timeout test fails when the cancel line is removed].
2. **Nova search with a limit.** Run `people.search_nova` in a helper thread, `join(settings.nova_timeout_s())` (default 20 s). On timeout or exception: `error` with `stage: "nova"`, count it, go on. TODO: no reference code for this helper in Appendix A (`settings.nova_timeout_s()` exists; the thread and `join` are about ten lines). Store its people with the card cache (4.3) so a repeated person costs nothing.
3. **Clean what `shortlist` returns** before using it: drop ids without a card, the person itself and duplicates, cut to `k`. Then two event rules, both using Part 3's own function:
   - `include`: ids the caller wants among the candidates (the demo needs person B in person A's run, and Part 3's shortlist may not pick B). A forced candidate replaces the last one that was not forced.
   - `ENSURE_NOVA=1`: if Nova people exist in the pool and none was picked, call `matching.shortlist(me, nova_cards, k=1)` and put that one in. This guarantees the brief's "at least one candidate from Nova Recruiter". Tell Part 3 (decision 4 in section 10).
4. **Stream turns even if the part forgets `on_turn`**: after `converse` returns, emit `conv.turns[sent:]`.
5. **Pair cache and run log** around the calls (4.4, 4.5).
6. **Global gate**: a `threading.BoundedSemaphore(settings.global_max())` (default 10) around `converse`, acquired with the run timeout, so two people running at once on stage cannot open more than 10 conversations against the API key.

What stays exactly as #13 defined it, because its tests and the front rely on it: `error` data is `{"stage", "message", "with"?}` with the generic message `"<stage> failed"`; `done` is always the last event and its data is exactly `{"matches": n, "errors": n}`; `verdict` and `result` carry `with`.

### 4.2 Run registry: the run does not belong to the connection

File `platform/runs.py` (Appendix A) [ported, not run; the prototype version is verified].

- `RunState`: `id`, `person_id`, `status` (`running`, `done`, `error`), `events: list[RunEvent]`, a `threading.Condition`. `emit(ev)` appends, writes the row to `run_events` and wakes the readers. `stream(after)` is a plain generator: it yields `retry: 3000`, replays the events after position `after`, then waits on the condition with the heartbeat as timeout and yields `: ping` when nothing came.
- `RunManager.start(person_id, k, with_nova, include)`: **single flight**. While a run is in flight for a profile every caller gets that run. Otherwise it creates `run_<12 hex>`, inserts the `runs` row (`begin`, an `INSERT OR IGNORE`, so the second `runlog.begin` that `pipeline.run` makes for the same id is harmless and direct calls to `pipeline.run` in tests still get a row) and starts one daemon thread that calls `pipeline.run(..., emit=state.emit, run_id=state.id)`. If `pipeline.run` raises, it emits `error` `{"stage": "run", "message": "run failed"}` and `done` `{"matches": 0, "errors": 1}`, as #13 does today.
- `RunManager.attach_or_start(person_id, fresh)` for the existing `GET /profiles/{pid}/run`: join the run in flight; else, if the last finished run was made with the same agent card (`card_hash`) and `fresh` is not set, **replay it for free**; else start one. So a reload, a reconnect or the same phone opened twice never pays twice, and adding a video intro (which changes the card) gives a new run.
- SSE format: `event: <type>\ndata: <json>\nid: <n>\n\n`. `event` stays first because #13's tests check `blocks[-1].startswith("event: done")`. `id` is the position in the log, so the browser sends `Last-Event-ID` on reconnect and gets only the rest. A reconnect after the end gets **204**, which tells `EventSource` to stop reconnecting.
- Headers: keep `Cache-Control: no-cache` exactly (a test in #13 compares it) and `X-Accel-Buffering: no`; add `X-Run-Id`. No GZip middleware, ever: it buffers the stream.
- Heartbeat: `: ping` every `SSE_HEARTBEAT_SECONDS` (15). Railway closes a request after 5 minutes without data and caps it at 15 minutes [not verified, from Railway's docs], so 15 s is far inside the limit and a run can never reach the cap with a 150 s timeout.
- Each open stream holds one worker thread while it waits. Starlette's default pool is 40 threads; fine for one room. If more is needed: `anyio.to_thread.current_default_thread_limiter().total_tokens = 100` at startup.
- On boot `runs.recover()` closes runs that were in flight when the process died: it appends `error` (`stage: "run"`, `"interrupted by a restart"`) and `done`, so no reader waits for ever.
- `MAX_RUNS_PER_PROFILE` (default 10) caps paid runs per profile: 429 `run_limit`. Replays do not count.
- One process only: `uvicorn` with a single worker and Railway with one replica. The registry and the SQLite connection live in that process.

### 4.3 SQLite store, same interface

Files `platform/db.py` and `platform/store.py` (Appendix A) [ported, not run; the prototype version is verified, including a restart on a file].

- **Interface unchanged.** `store.people`, `store.cards`, `store.conversations`, `store.results` and `store.intros` stay dict-like: `store.x[k] = v`, `k in store.x`, `.get`, `.items()`, `.values()`, `len()`, `del`. Each is a `Table(MutableMapping)`: reads come from an in-memory dict loaded at start, every assignment is also an upsert. `items()`, `values()` and iteration return snapshots, so another thread can write meanwhile.
- **One rule for callers:** assign whole values. `store.results[pid] = new_list` persists; `store.results[pid].append(x)` does not. The code on `main`, #13 and the intros module already assign whole values. The intros tests use `setdefault(...).append` only on a dict they monkeypatch in, which is fine.
- **One code path.** `DB_PATH` empty means `:memory:` (tests, local). On Railway `DB_PATH=/data/app.db` on the volume. No second in-memory implementation to keep in step.
- **Tests keep working**: they `monkeypatch.setattr(store, "cards", {...})` with plain dicts, which simply bypasses the table.
- **Schema, created on start, no migrations** (`CREATE TABLE IF NOT EXISTS`):

  ```sql
  meta(key PK, value)                                   -- schema_version
  people | cards | conversations | results | intros     -- each: (id TEXT PK, json TEXT, updated_at TEXT); json is the Pydantic model
  card_cache(person_hash PK, json, created_at)
  pair_cache(key PK, a_id, b_id, conversation, verdict, created_at)
  runs(id PK, person_id, status, started_at, finished_at, duration_ms, k, with_nova, card_hash,
       conversations, errors, matches, cache_hits, input_tokens, output_tokens, error)
  run_events(run_id, seq, type, data, at, PRIMARY KEY (run_id, seq))
  run_stages(id PK AUTOINCREMENT, run_id, stage, with_id, duration_ms, model, input_tokens, output_tokens, cached, ok, error)
  ```

  JSON columns hold `model_dump_json()`; `results` holds a JSON array of `MatchResult` through `TypeAdapter(list[MatchResult])`. If a contract field is added with a default, old rows still load. If the schema itself must change during the weekend: rename the file on the volume and let the boot create a new one (people come back from the seed; live sign-ups are lost, so do it before the rehearsal, not after).
- **Connection:** one `sqlite3.connect(path, check_same_thread=False, isolation_level=None)` behind an `RLock`; `PRAGMA journal_mode=WAL`, `synchronous=NORMAL`, `busy_timeout=5000`. `db.tx()` gives a `BEGIN IMMEDIATE` transaction for check-then-write rules. If WAL misbehaves on the volume, `SQLITE_JOURNAL=DELETE`.
- **Backups** must use `VACUUM INTO` (or copy `app.db`, `app.db-wal` and `app.db-shm` together): with WAL the main file alone is not the whole database [verified: after a run the `-wal` file held almost all the data].

**Seed that is safe to repeat** (`pipeline.seed`, Appendix A):

- For each person from `people.load_event_attendees`: if the stored person is equal and a card exists, skip. Otherwise look in `card_cache` by `person_hash` (the person's canonical JSON without `id`, plus a fingerprint of the files in `app/agents/`); only on a miss call `agents.build_card`. A restart with the same people makes **zero** Claude calls [verified].
- Cards are built 5 at a time but stored in Part 1's order, in one thread. The first prototype stored from the worker threads and the pool order changed between boots, which made a test flaky; order matters to any shortlist that breaks ties by position.
- A card that fails is recorded in `seed_state["errors"]` and skipped; the boot goes on.
- Dataset people that are no longer in the seed are removed (Part 1 may change the selection between deploys). Live and Nova people are kept.
- `NOVA_SEED_QUERIES="q1;q2"` (and `NOVA_SEED_LIMIT`, default 5): the seed also calls `people.search_nova` for each query and stores those people. This is the reliable way to have Nova Recruiter people in every run: fetched through the MCP once, kept in the database, still there if the MCP is down on Sunday. Nova being down at boot is logged, not fatal.
- `SEED_MODE`: `sync` (default; tests and local), `background` (Railway: the port opens at once and `/ready` says when the seed finished), `off`.

### 4.4 Caches

`platform/cache.py` (Appendix A) [verified in the prototype, file unchanged].

| Cache | Key | Value | Invalidated when |
|---|---|---|---|
| Card | `sha256(canonical JSON of Person without id, fingerprint of app/agents/, mock mode)` | `AgentCard` (its `person_id` is rewritten on a hit) | the person's data changes; any `.py`, `.md`, `.txt` or `.json` under `app/agents/` changes |
| Pair | `sha256(card A, card B, max_turns, fingerprint of app/agents/ and app/matching/, mock mode)`; ordered, A speaks first | `Conversation` and `Verdict` | either card changes; the turn limit changes; any prompt or code file of Parts 2 or 3 changes |
| Run | `runs` and `run_events` | the whole event log | the person's card changes (`card_hash`), or `fresh=1` |

- "Canonical JSON" is `json.dumps(model.model_dump(mode="json"), sort_keys=True)`, so two equal objects hash the same even if a dict inside was built in another key order.
- The fingerprint is computed once per process from the files in the image. Prompts live in `prompts/*.md` inside each part's folder (README rule), so **a prompt change invalidates the cache by itself on the next deploy**. Nobody has to remember a version number.
- Mock mode is part of the key, so fake conversations never answer for real ones.
- `decide` is never cached: it is plain code and runs on the cached `Verdict`, so a new `MATCH_THRESHOLD` applies at once to old conversations.
- On a pair hit the pipeline replays the stored turns through the same `on_turn` (optional pacing `REPLAY_TURN_DELAY_MS`, default 0), then emits `verdict` and `result`. The front sees the same events.
- What the cache can and cannot do for the demo: a **new** sign-up has a new card, so its 5 conversations are always live. The cache makes instant: any rerun of the same profile, a seeded person's own run (after `scripts/warm.sh`), and the two profiles prepared in rehearsal as the stage fallback.
- `PAIR_CACHE=0` turns the pair cache off.

### 4.5 Run log: tokens, time per stage, model

- The pipeline wraps every call in a stage: `nova`, `shortlist`, `converse` and `judge` per candidate. Each stage writes one row in `run_stages` (duration, model, tokens, cached, ok, error) and one JSON line to stdout, which is what Railway's log view shows. No CV text, no conversation text and no key is ever logged: ids, counts and durations only.
- **Tokens.** `Conversation` carries `model`, `input_tokens`, `output_tokens`; nothing else in the contract does. Without a contract change, `platform/usage.py` offers one line for the parts to call after each Claude response:

  ```python
  from app.platform import usage
  usage.record(msg.model, msg.usage.input_tokens, msg.usage.output_tokens)
  ```

  It writes into a `contextvars` tally that the pipeline opens around each stage in the same thread; outside a stage it does nothing, and it never raises. For `converse`, the stage uses what was recorded, or else the fields of `Conversation`. Stages where the part recorded nothing show time and zero tokens. `app/platform/usage.py` imports nothing from the parts, so there is no import cycle.
- `GET /runs/{run_id}`: the run row plus its stages (example in section 5). `GET /metrics`: counts by status, p50 and p95 of run time, tokens in and out, and per stage: count, errors, cache hits, p50 and p95, models seen.
- **Cost** is tokens times price. Prices on 3 Nov 2026 per the API reference bundled with Claude Code [not verified against the pricing page]: `claude-sonnet-5-5` 2 USD in and 10 USD out per million tokens, `claude-haiku-5-5` 0.10 and 0.50. Do not quote a cost per run in the pitch before reading it from `/metrics` after real runs.

### 4.6 Double yes and the cap (review of the intros work)

The design in `platform/intros.py` is right and this plan keeps it: match id is `MatchResult.conversation_id` (the front already has it in every `result` event); `POST /matches/{mid}/request` with `{"by": "<profile id>"}`; `POST /intros/{iid}/accept|decline` with the same body; the cap counts pending requests **received** by one person (`MAX_PENDING = 4`); a crossed request (the other side already asked) is the second yes and ignores the cap; a decline is final; check and write happen under one lock; `accept` and `decline` use the intro id and survive a rerun. An intro is "made" only when its status is `accepted`, and only then does the list show the match id, headline, score and first question to the other side.

Edge cases, and where each stands:

| Case | Behaviour | State |
|---|---|---|
| Fifth pending request to the same person | 409 `cap_reached` with the person's name | tested in the branch |
| Twelve requests at the same instant | exactly 4 pass | tested in the branch |
| A declines or accepts: the slot frees | next request passes | tested |
| Requester tries to accept their own request | 403 `wrong_side` | tested |
| Same person asks twice | 409 `already_requested` | tested. The front must treat this code as "already sent", not as a failure |
| Pair is not a match (`is_match` false) | 409 `not_a_match` | tested |
| Restart | **intros are lost today.** Fix: `store.intros` becomes a `Table` (Appendix A, `store.py` and `db.py` already include it). No change in `intros.py`, it only assigns whole values | H1 |
| Target is a seeded or Nova person | They can never answer, so the request stays pending for ever and fills that person's 4 slots. Decide (section 10, decision 3). Until then the front hides the request button unless the other person's `source` is `live` | open |
| Profile deleted | `DELETE /profiles/{pid}` must also drop intros where `from_id` or `to_id` is that person, or their slots stay taken | H1 |
| `find_match` after a rerun | A rerun replaces `store.results[pid]` with new conversation ids, so a request with an old id answers 404 `not_found`. The front must refresh `/profiles/{pid}/matches` after `done` | tell the front |
| Who is acting | There is no login: `by` is a plain profile id (build plan: "a plain id is enough"). Anyone who knows an id can act for it, and ids are listed by `/event/attendees`. Acceptable for the demo; say it if a judge asks | accepted risk |

**The demo depends on one thing the platform must provide:** two live people, A and B, and B among A's candidates. `matching.shortlist` decides that, not us. Hence `include` (4.1): the front, or the presenter with `curl`, starts A's run with `POST /profiles/{A}/runs {"include": ["<B>"]}`.

### 4.7 CORS, health, readiness

- CORS today: `allow_origins=os.getenv("ALLOWED_ORIGINS", "*").split(",")`, all methods and headers, no credentials. Keep `*` until the front has a domain. Then set the domain, strip spaces around each origin, and add `allow_origin_regex=os.getenv("ALLOWED_ORIGIN_REGEX") or None` for Vercel preview links. Add `expose_headers=["X-Run-Id"]`. `EventSource` cannot send custom headers, so nothing in the stream may require one.
- `GET /health`: liveness. Answers at once, never touches Claude or waits for the seed. Body: `ok`, `event`, `people`, `seed` status, `mock_parts`, `version` (first 7 characters of `RAILWAY_GIT_COMMIT_SHA`). This is Railway's healthcheck path (`railway.toml` in #14). Railway calls it only at deploy time [not verified, from its docs].
- `GET /ready`: 200 only when the seed finished, the database accepts a write, and `ANTHROPIC_API_KEY` exists if any part is real. Otherwise 503 with `problems: [...]`. The smoke script and the runbook read it; Railway does not.

### 4.8 Mock switch (what makes "keep its stub" possible)

`platform/fakes.py` and `platform/parts.py` (Appendix A) [ported, not run].

- `fakes.py` is a frozen copy of tonight's stubs, taken before the parts replace them, with three differences: `converse` plays 4 scripted turns with an optional delay (`FAKE_TURN_DELAY_MS`) and reports token counts; `judge` returns 4 and 4 so matches exist; `search_nova` returns nothing unless `FAKE_NOVA=1`, which adds one person clearly named "Nova placeholder (fake)".
- `parts.apply_mocks()` reads `MOCK_PARTS` and, for each listed group, puts the fake over the real function in memory (`setattr(agents, "converse", fakes.converse)`); groups not listed get their real function back. The pipeline and the API keep calling `agents.converse`, `matching.judge` and so on, so #13's code and its tests (which wrap those same attributes) need no change. No file of another part is edited.
- Groups: `people` (`parse_cv`, `person_from_upload`, `load_event_attendees`), `nova` (`search_nova`), `cards` (`build_card`), `converse`, `shortlist`, `judge`, `interview`. `decide` is never mocked. `MOCK_LLM=1` (the name in the build plan) equals `MOCK_PARTS=all`.
- `main.py` calls `parts.apply_mocks()` before the seed. `/health` shows `mock_parts`, so nobody can mistake a mocked demo for a real one.
- `tests/conftest.py` sets the environment before `app.main` is imported and installs all mocks, so **tests never call Claude or Nova, whatever the parts contain** (the rule in #14's `CLAUDE.md`):

  ```python
  import os
  os.environ["MOCK_PARTS"] = "all"
  os.environ.setdefault("SEED_MODE", "sync")
  os.environ.setdefault("DB_PATH", ":memory:")
  os.environ.setdefault("PAIR_CACHE", "0")      # tests that run `me` twice must reach converse both times; cache tests switch it on
  os.environ.setdefault("ANTHROPIC_API_KEY", "")
  from app.platform import parts
  parts.apply_mocks("all")

  import pytest

  @pytest.fixture(autouse=True)
  def clean_platform_state():
      """Tests share one process and one in-memory database: runs and caches must not leak from one test to the next."""
      from app.platform.runs import runs
      from app.platform.store import store
      for t in ("runs", "run_events", "run_stages", "pair_cache", "card_cache"):
          store.db.x(f"DELETE FROM {t}")
      runs._runs.clear(); runs._active.clear()
      yield
  ```

  Without that fixture the tests of #13 would break once the registry exists: they all use the profile id `me` with the same card, so the second test would replay the first test's run [reasoned from the code, not run].
- Checks of the **real** parts live outside `tests/`, in `backend/integration/test_parts_live.py` (Appendix A), run by hand with a key during integration. `pytest.ini` has `testpaths = tests`, so CI never collects them.

## 5. API contract (what the front builds on)

All paths are the ones in the code. Bodies are JSON unless marked. Examples are real output of the prototype with the fakes, adjusted to #13's event shapes.

| Method and path | Request | Response |
|---|---|---|
| `GET /health` | | `{"ok": true, "event": "nova-claude-hackathon", "people": 31, "seed": "done", "mock_parts": [], "version": "a1b2c3d"}` |
| `GET /ready` | | 200 or 503: `{"ready": true, "problems": [], "seed": {"status": "done", "people": 31, "cards_built": 0, "cards_reused": 31, "errors": []}, "people": 31, "cards": 31, "db": "/data/app.db", "mock_parts": []}` |
| `GET /event` | | the `Event` |
| `GET /event/attendees` | | `[{"id": "R001", "name": "Ana", "headline": "...", "city": "Madrid", "source": "dataset"}]` |
| `POST /profiles` | multipart form: `name` (required), `interests` and `offers` (comma separated), `cv_text`, or file `cv` (PDF, 5 MB at most) | `{"profile_id": "L83bb2b28", "card": {AgentCard}}`. 400 `cv_unreadable`, 413 `cv_too_large` |
| `POST /profiles/{pid}/intro` | multipart file `media` | `{"intro": {IntroResult}, "card": {AgentCard}}` |
| `GET /profiles/{pid}/card` | | full `AgentCard` for a live profile; without `private_goal` and `dealbreakers` for seeded and Nova people |
| `GET /profiles/{pid}/run` | query `fresh=1` optional; header `Last-Event-ID` sent by the browser | SSE stream, see below. 204 when there is nothing left to send. 429 `run_limit` |
| `POST /profiles/{pid}/runs` | `{"k": 5, "with_nova": true, "include": ["L2341616a"]}`, all optional | `{"run_id": "run_1f486cb1f8bf", "status": "running", "stream": "/runs/run_1f486cb1f8bf/stream"}`. Same answer while that run is in flight |
| `GET /runs/{run_id}/stream` | `Last-Event-ID` or `?after=n` | the same SSE stream |
| `GET /runs/{run_id}` | | run row and stages, see below |
| `GET /profiles/{pid}/matches` | | `[{MatchResult}]`, matches first, then by score |
| `GET /conversations/{cid}` | | the `Conversation` |
| `POST /matches/{mid}/request` | `{"by": "L83bb2b28"}`; `mid` is the `conversation_id` of a result | the `Intro`. 404 `not_found`, 403 `not_party`, 409 `not_a_match`, `already_requested`, `cap_reached` |
| `POST /intros/{iid}/accept` and `/decline` | `{"by": "L2341616a"}` | the `Intro`. 404 `not_found`, 403 `wrong_side`, 409 `not_pending` |
| `GET /profiles/{pid}/intros` | | `[{"id", "other_id", "other_name", "direction": "sent" or "received", "status", "created_at", "decided_at", ...}]` |
| `DELETE /profiles/{pid}` (H1) | | `{"deleted": "L83bb2b28"}`. 403 `seeded_profile` |
| `GET /metrics` | | aggregates, section 4.5 |

Errors use `{"detail": {"code": "...", "message": "..."}}`.

**The stream.**

```
retry: 3000

event: shortlist
data: {"candidates": [{"person_id": "R001", "prefilter_score": 0.5, "why": "..."}, {"person_id": "L2341616a", "prefilter_score": 0.5, "why": "requested by the user"}]}
id: 1

event: turn
data: {"with": "R001", "speaker": "L83bb2b28", "text": "Hi, I am looking for: find a cofounder."}
id: 2

: ping

event: verdict
data: {"a_id": "L83bb2b28", "b_id": "R001", "value_for_a": 4, "value_for_b": 4, "dealbreaker_hit": false, "evidence": ["..."], "first_question": "...", "reasons": ["..."], "with": "R001"}
id: 14

event: result
data: {"a_id": "L83bb2b28", "b_id": "R001", "is_match": true, "score": 80, "verdict": {...}, "conversation_id": "2b660cca-...", "with": "R001"}
id: 15

event: error
data: {"stage": "converse", "with": "R003", "message": "converse failed"}
id: 16

event: done
data: {"matches": 2, "errors": 1}
id: 20
```

Rules for the front:

1. Group events by `with`. Conversations interleave; inside one `with` the order is `turn`..., `verdict`, `result`.
2. `error` is never the end. `stage` says what failed: `nova`, `shortlist`, `converse`, `judge`, `decide` or `run`. With a `with`, only that candidate failed. **`done` is always the last event**; close the `EventSource` there.
3. Lines starting with `:` are heartbeats; `EventSource` ignores them.
4. If the connection drops, do nothing special: the browser reconnects, sends `Last-Event-ID`, and receives the rest of the same run.
5. `GET /profiles/{pid}/run` on a finished run replays it. To run again on purpose, add `?fresh=1`.

**`GET /runs/{run_id}`** [prototype output, key `errors` as ported]:

```json
{"run_id": "run_1f486cb1f8bf", "person_id": "L83bb2b28", "status": "done", "started_at": "2026-12-12T10:02:11+00:00",
 "finished_at": "2026-12-12T10:02:52+00:00", "duration_ms": 41230, "k": 5, "with_nova": true, "card_hash": "bcd2b7fa...",
 "conversations": 5, "errors": 0, "matches": 2, "cache_hits": 0, "input_tokens": 61234, "output_tokens": 5120, "error": null,
 "stages": [{"stage": "shortlist", "with_id": null, "duration_ms": 1830, "model": "claude-haiku-5-5", "input_tokens": 4100, "output_tokens": 310, "cached": false, "ok": true, "error": null},
            {"stage": "converse", "with_id": "R001", "duration_ms": 29400, "model": "claude-sonnet-5-5", "input_tokens": 11200, "output_tokens": 890, "cached": false, "ok": true, "error": null},
            {"stage": "judge", "with_id": "R001", "duration_ms": 6100, "model": "claude-sonnet-5-5", "input_tokens": 2900, "output_tokens": 420, "cached": false, "ok": true, "error": null}]}
```

The numbers in this example are illustrative, not measured.

## 6. Deploy

### 6.1 What #14 put in the repo (merged)

`railway.toml` at the repo root:

```toml
[build]
builder = "DOCKERFILE"
dockerfilePath = "backend/Dockerfile"

[deploy]
healthcheckPath = "/health"
restartPolicyType = "ON_FAILURE"
```

The Dockerfile builds **from the repo root** and copies `backend/app`, the kit's `csv/` and `json/` and `prompt_entrevista.txt`. CI builds that image and calls `/health` (green on #14 before the merge). I could not build it locally: Docker was not running on this machine [not verified here].

Two additions for PR `d5-sqlite-store`, both in files Part 4 owns:

```dockerfile
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*' --timeout-graceful-shutdown 10"]
```

(`--timeout-graceful-shutdown` stops a redeploy from waiting on open streams; the three flags exist in `uvicorn` 0.56.0 [verified with `--help`]. Never add `--workers`.) And in `railway.toml`, `healthcheckTimeout = 120`.

### 6.2 Tonight: the service

Dashboard steps [not verified: written from Railway's docs, the labels may differ]:

1. New project, "Deploy from GitHub repo", choose `juanglezmag/nova-claude-hackthon`. The Railway GitHub app needs access to that repo, and the repo belongs to @juanglezmag: either he installs it, or deploy from the CLI (below). Decide this first; it is the likeliest blocker tonight.
2. Service settings: **Root Directory empty**. Branch `main`. Railway reads `railway.toml` at the root.
3. Variables: `ALLOWED_ORIGINS=*`. After S1 also `MOCK_PARTS=all` and `FAKE_TURN_DELAY_MS=700`, so the front sees a stream that behaves like a real one.
4. Networking: generate a domain. Railway injects `PORT`; the Dockerfile already listens on it.
5. One replica. Do not add a second.

CLI alternative, from the repo root, with no GitHub app [not verified]:

```bash
brew install railway && railway login
railway init            # or: railway link, if the project exists
railway up              # uploads the repo and builds backend/Dockerfile per railway.toml
railway domain          # prints the public URL
railway logs
```

Check:

```bash
U=https://<service>.up.railway.app
curl -fsS $U/health
P=$(curl -fsS -X POST $U/profiles -F name=Test -F interests="find a cofounder" -F cv_text="PM" | python3 -c "import sys,json;print(json.load(sys.stdin)['profile_id'])")
curl -N $U/profiles/$P/run          # events must appear one by one, not all at the end
```

If the events arrive all together, something buffers: check there is no GZip middleware and that `X-Accel-Buffering: no` is in the response (`curl -sN -D - ... -o /dev/null`).

### 6.3 Saturday: volume and environment

Facts from Railway's docs [not verified by use]: one volume per service; no replicas with a volume; **every redeploy of a service with a volume has a short outage**, even with a healthcheck; the volume is mounted when the container starts, not during the build or the pre-deploy command; images that run as root (ours does) have no permission problem; the trial plan gives 0.5 GB and Hobby 5 GB, far more than this needs; the healthcheck waits 300 s by default.

1. Add a volume to the service with mount path `/data` (dashboard, or `railway volume add --mount-path /data`).
2. Variables:

| Variable | Value | Why |
|---|---|---|
| `ANTHROPIC_API_KEY` | the key | Only here and in a local `.env`. Never in the repo, a PR, a log or this file |
| `NOVA_MCP_URL`, `NOVA_MCP_TOKEN` | from Part 1 | as in `.env.example` |
| `DB_PATH` | `/data/app.db` | the volume |
| `SEED_MODE` | `background` | the port opens at once; `/ready` reports the seed |
| `MOCK_PARTS` | see section 8 | the integration switch |
| `ALLOWED_ORIGINS`, `ALLOWED_ORIGIN_REGEX` | the Vercel domain; `https://.*\.vercel\.app` | CORS |
| `PIPELINE_MAX_PARALLEL` | `5` | from #13 |
| `RUN_TIMEOUT_SECONDS` | `150` | section 4.1 |
| `NOVA_LIVE` | `1`, or `0` after the measurement at 11:30 | live Nova search in each run |
| `NOVA_SEED_QUERIES` | two or three queries agreed with Part 1 | Nova people stored at boot |
| `MAX_RUNS_PER_PROFILE` | `10` | cost guard |

3. Add the new variable names to `backend/.env.example` in the same PR that introduces each one (names only).
4. Check: `curl -s $U/ready`. Then the persistence proof in step S3.

### 6.4 If Railway is blocked

In this order [none verified]:

1. **Fly.io.** From the repo root: `fly launch --no-deploy --dockerfile backend/Dockerfile`, `fly volumes create data --size 1 --region mad`, in `fly.toml` add `[mounts] source = "data"` and `destination = "/data"`, `internal_port = 8000`, `auto_stop_machines = "off"`, `min_machines_running = 1`; `fly secrets set ANTHROPIC_API_KEY=... DB_PATH=/data/app.db SEED_MODE=background`; `fly deploy`.
2. **Any Linux machine with Docker**: `docker build -f backend/Dockerfile -t api .` and `docker run -d --restart unless-stopped -p 8000:8000 -v api-data:/data --env-file backend/.env -e DB_PATH=/data/app.db api`, behind Caddy for HTTPS (`reverse_proxy localhost:8000` with `flush_interval -1` so the stream is not buffered).
3. **Emergency on the day**: the same `docker run` on a laptop plus a tunnel (`cloudflared tunnel --url http://localhost:8000` or `ngrok http 8000`). Test the stream through the tunnel with `curl -N` before relying on it.

The front only needs `NEXT_PUBLIC_API_URL` changed, and the backend the new origin in `ALLOWED_ORIGINS`.

## 7. CI

Done: two workflows are on `main` since tonight. These are the files as they are at `b19e6b4`.

`.github/workflows/backend-ci.yml` (from #43): ruff and pytest on pull requests that touch `backend/`.

```yaml
name: backend

on:
  pull_request:
    paths: ["backend/**", ".python-version", ".github/workflows/backend-ci.yml"]
  push:
    branches: [main]
    paths: ["backend/**", ".python-version", ".github/workflows/backend-ci.yml"]

concurrency:
  group: backend-${{ github.ref }}
  cancel-in-progress: ${{ github.event_name == 'pull_request' }}

permissions:
  contents: read

jobs:
  test:
    name: backend (ruff + pytest)
    runs-on: ubuntu-latest
    timeout-minutes: 10
    defaults:
      run:
        working-directory: backend
    steps:
      - uses: actions/checkout@v4
        with:
          persist-credentials: false
      - uses: actions/setup-python@v5
        with:
          python-version-file: .python-version
          cache: pip
          cache-dependency-path: |
            backend/requirements.txt
            backend/requirements-dev.txt
      - run: pip install -r requirements-dev.txt   # pinned runtime deps + pytest and ruff
      - name: ruff (real errors only, not style)
        run: ruff check --select E4,E7,E9,F --ignore E731 .
      - name: pytest (stubs only, no API key set)
        run: pytest -q
```

`.github/workflows/ci.yml` (from #14): builds the image the way Railway does and calls `/health`.

```yaml
# Backend ruff + pytest live in backend-ci.yml (Part 4). This one checks the image Railway builds.
name: docker

on:
  pull_request:
  push:
    branches: [main]

concurrency:
  group: ci-${{ github.ref }}
  cancel-in-progress: true

jobs:
  docker:
    name: Docker image builds and serves /health
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Build from the repo root, as Railway does
        run: docker build -f backend/Dockerfile -t api .
      - name: Start the container and call /health
        run: |
          docker run -d --name api -p 8000:8000 -e PORT=8000 api
          for i in $(seq 1 30); do
            curl -fsS http://localhost:8000/health && exit 0
            sleep 1
          done
          docker logs api
          exit 1
```

Changes to make, in PR `d3-mock-switch`:

- `backend-ci.yml`, `pytest` step: add `env:` with `ANTHROPIC_API_KEY: ""` and `MOCK_PARTS: all`. `conftest.py` sets the second too; this makes the intent visible and keeps a key from ever reaching the tests.
- `ci.yml`, `docker run` line: add `-e MOCK_PARTS=all`. From Saturday the image contains real parts, and without the flag the container would try to build cards with no key and `/health` would never answer (or, with `SEED_MODE=sync`, the import would fail).
- `backend-ci.yml` has a `paths` filter. If its check is ever made required in branch protection, pull requests that do not touch `backend/` would wait for ever: either do not make it required, or remove the filter (the PR description of #43 says the same).
- The ruff step passes `--select E4,E7,E9,F --ignore E731` on the command line and `backend/ruff.toml` (from #14) holds its own selection. Keep one of the two, or local `ruff check .` and CI will disagree.

## 8. Integration runbook, Saturday 10:30 to 12:00

**Before 10:30:** S1 and S2 merged and deployed with `MOCK_PARTS=all`; `scripts/smoke.sh $U` passes; the key is in Railway and `/ready` is 200.

**Method.** The parts merge to `main` whenever they are ready; merging does not switch them on. A part goes live when its group leaves `MOCK_PARTS` in Railway. Each step is: (1) the owner says their PR is merged; (2) run the part's checks locally with a key: `cd backend && pytest integration/test_parts_live.py -k <group>`; (3) change `MOCK_PARTS` in Railway, which redeploys; (4) wait for `/ready`; (5) `scripts/smoke.sh $U`; (6) post the result in the group. If step 2 or 5 fails, put the group back in `MOCK_PARTS`, tell the owner what failed with the log line, and go to the next step. Never wait on a part.

| Time | Switch on | `MOCK_PARTS` after the step | Local check (`-k`) | What to look at after the smoke test |
|---|---|---|---|---|
| 10:30 | Part 1 seed | `nova,cards,converse,shortlist,judge,interview` | `people` | `/ready`: about 30 people, `errors: []`. `/event/attendees` shows real names from the kit |
| 10:40 | Part 2 cards | `nova,converse,shortlist,judge,interview` | `cards` | `/ready`: `cards_built` about 30 on this boot, and **0 on the next** (restart once to prove it). Read 3 cards |
| 11:00 | Part 2 `converse` | `nova,shortlist,judge,interview` | `converse` | Turns arrive one by one, 5 conversations at once. `GET /runs/{id}`: `converse` stages under 30 s each (Part 2's own target) |
| 11:10 | Part 3 `judge` and `shortlist` | `nova,interview` | `judge`, then `shortlist` | `result` events with different scores, at least one `is_match: false`. Run under 90 s |
| 11:30 | Part 1 `search_nova` | `interview` | `nova` | A candidate with `source: "nova"` in the shortlist. `nova` stage time in `GET /runs/{id}`: if over 5 s, set `NOVA_LIVE=0` and keep Nova people from `NOVA_SEED_QUERIES` |
| 11:45 | Interview, if ready | empty | none (costs money per call: try once by hand) | `POST /profiles/{id}/intro` changes the card, and the next `GET .../run` is a new run |
| 12:00 | Done check | | | Section 1, points 1 to 5. Post the URL and the smoke output in the group. Then the front connects |

**What the local checks assert** (`integration/test_parts_live.py`, Appendix A): unique ids and the same people on every call (or every restart rebuilds all cards); `build_card(p).person_id == p.id`; `converse` calls `on_turn` once per turn in order, respects `max_turns`, sets `a_id`, `b_id` and `model`, and lets an exception from `on_turn` pass; `shortlist` returns at most `k` ids from the pool with a reason; `judge` returns the right `a_id` and `b_id`; `search_nova` returns `source == "nova"`, ids that do not collide with dataset ids and are the same on a second call (or the pool grows on every run).

**If a part is late at 12:00:** it stays in `MOCK_PARTS`. The deployed URL still runs end to end, `/health` says what is mocked, and the front is not blocked. Say in the group which groups are still fake. Switch each on later with the same five steps; it needs no code change and no PR from Part 4.

**If a real part breaks later** (rehearsal, Sunday): put its group back in `MOCK_PARTS`. That is a variable change and a restart of about a minute, not a revert.

## 9. Risks and mitigations

| Risk | Mitigation |
|---|---|
| A hung or slow Claude call stalls a run on stage | Run timeout with `error` and `done` (4.1); request 1 to Parts 2 and 3; rehearsed fallback profiles that replay from the database |
| Venue Wi-Fi drops mid-run | Run registry: reconnect resumes the same run (4.2). Rehearse on the hotspot |
| A deploy during the demo | Deploy on merge off at the Sunday freeze; with a volume every deploy has an outage |
| Rate limits with two people running at once | `GLOBAL_MAX_CONVERSATIONS`, `PIPELINE_MAX_PARALLEL`; measure in H2. The SDK already retries 429 twice |
| The key runs out of credit or is revoked | A second key redeemed and ready to paste into Railway; `MAX_RUNS_PER_PROFILE`; watch `/metrics` tokens on Saturday night |
| Test profiles pollute the pool and get shortlisted on stage | The smoke script deletes its profile; `scripts/purge_live.sh` before the demo; needs `DELETE /profiles/{pid}` (H1) |
| Nova MCP down or slow on Sunday | Nova people stored at boot (`NOVA_SEED_QUERIES`) and kept in the database; `NOVA_LIVE=0`; `ENSURE_NOVA=1` still puts one in every run |
| Parts 2 and 3 change prompts after the cache is warm | The cache key includes their files; warm again after the last prompt PR (Sunday 11:00) |
| SQLite file damaged or schema changed | `VACUUM INTO` backup at 11:30 Sunday; the seed rebuilds people and cards (card cache makes it cheap if the file survives) |
| Secrets in logs or PRs | Logs carry ids, counts and durations only; `.env` is ignored by #14's `.gitignore`; never paste a URL with a token |
| Private card fields leak | `/profiles/{pid}/card` filtered for non-live profiles; `/event/attendees` and the intro list never include them |
| Two sessions edit the same clone at once, and two branches rewrite the same files (both happened tonight) | One branch per task in its own `git worktree`; stage files by name |

## 10. Requests to the other parts, and decisions for the team

**Requests (they change what Parts 2 and 3 write on Saturday morning; send tonight):**

1. **Parts 2 and 3: build the client with a short timeout**: `anthropic.Anthropic(timeout=30.0, max_retries=2)`. The default is 600 s per attempt. The platform's run timeout protects the stream but cannot free a thread stuck in a request.
2. **Parts 2 and 3: one line after each Claude call**: `usage.record(msg.model, msg.usage.input_tokens, msg.usage.output_tokens)` (4.5). Otherwise the cost of cards, shortlist and judge is invisible.
3. **Part 2: let exceptions raised by `on_turn` pass through `converse`** (no `try/except` around the callback). That is how a late conversation is stopped.
4. **Part 1: `load_event_attendees` and `search_nova` return the same ids and the same data on every call.** A changed person rebuilds its card; a changed Nova id grows the pool.
5. **Everyone: tests in `backend/tests/` run with the fakes and no key.** Anything that calls Claude or Nova goes in `backend/integration/`.

Notes on the models, from the API reference bundled with Claude Code (cached 3 Nov 2026) [not verified by a call]; they affect run time, which Part 4 answers for: on `claude-sonnet-5-5` and `claude-haiku-5-5` a non-default `temperature`, `top_p` or `top_k` returns 400; `thinking: {"type": "disabled"}` returns 400 on Sonnet 5.5; forced `tool_choice` (`any` or a named tool) returns 400 on Sonnet 5.5, so structured output goes through `client.messages.parse()`; Sonnet 5.5 defaults to effort `high`, and the reference suggests `low` for chat-like turns. With 8 turns in sequence per conversation, effort is the main lever on the 90 s budget. A response can also end with `stop_reason == "refusal"`; check it before reading the content.

**Decisions needed:**

0. **Which line is the base: `main` or `jgm/develop`** (section 0.1), and with it the contract change of #48, the paths, the `done` and `brief` event shapes and where the double yes lives. Needed tonight; every Saturday PR depends on it. Recommendation: `main` stays the base (it has CI, the Docker build, the pins and the parallel pipeline); bring the contract change and the `brief` in as their own PRs with the two approvals the rules ask for, and then choose one double-yes model.
1. **Which API the front builds on.** Recommendation: the code (section 5). Update `docs/build-plan.md` section 4 to point to it.
2. **Intros paths.** Keep the branch's `/intros/{iid}/accept|decline` and fix the README and issue #44, or rename to the README's `/matches/{id}/accept|decline`. Recommendation: keep the branch's; it is tested.
3. **Requests to seeded and Nova people**, who can never answer. Options: (a) the front only offers the button for `source == "live"`; (b) the backend refuses them with 409; (c) a seeded person's agent answers for them (accept when `value_for_b >= 3`). Recommendation: (a) now, and (b) for `source == "nova"` so nothing that looks like contacting a Nova profile exists. Note that the intros tests create their people with `source="nova"`, so (b) needs those fixtures changed.
4. **Forcing a Nova candidate into every run** (`ENSURE_NOVA`), which overrides Part 3's last pick. Recommendation: yes; it is the judging criterion "real use of Nova's API" made visible in every brief.
5. **`include` for the demo** (B forced into A's run). Recommendation: yes, and the front exposes it as "check a specific person".
6. **Who owns the Railway project and the GitHub app permission** on @juanglezmag's repo. Needed tonight.
7. **The cap is on requests received** (4 pending per recipient), with no limit on requests sent. Confirm that is the product rule.

## 11. Checklist

Tonight
- [x] #13, #14 and #43 merged to `main`
- [ ] Base agreed: `main` or `jgm/develop` (section 0.1), written in issue #7
- [ ] Railway service up from the repo root; `curl $U/health` ok; `curl -N` stream shows events one by one
- [ ] URL posted in the group and in #39
- [ ] Five requests of section 10 sent to the team
- [ ] #50 (intros) merged or parked, per the base decision

Saturday 9:00 to 10:30
- [ ] S1 `d3-mock-switch` merged: fakes, flag, `conftest.py`, sync endpoints, CI with `MOCK_PARTS=all`
- [ ] S2 `d5-sqlite-store` merged: tables, seed that reuses cards, `/ready`
- [ ] S3 volume at `/data`, `DB_PATH`, `SEED_MODE=background`; a profile survives a redeploy
- [ ] S4 `a5-run-registry` merged: replay, single flight, timeout, pair cache, run log, `/runs/{id}`, `/metrics`
- [ ] `scripts/smoke.sh $U` passes with `MOCK_PARTS=all`

Saturday 10:30 to 12:00
- [ ] Seed real, cards real (and 0 cards built on the second boot)
- [ ] Conversations real, judge and shortlist real, run under 90 s
- [ ] Nova candidate in a run; `NOVA_LIVE` decided from the measured time
- [ ] `mock_parts` empty, or the list of what is still fake posted in the group
- [ ] Smoke output posted; the front connects

Saturday afternoon
- [ ] Intros persisted; delete profile; double yes done between two phones
- [ ] Two runs at once pass; p95 read from `/metrics`
- [ ] Cache warmed for the demo people; CORS set to the Vercel domain
- [ ] Rehearsal at 21:00; fix list written

Sunday
- [ ] Fixes only; test profiles purged; cache warmed after the last prompt change
- [ ] Database backed up with `VACUUM INTO`
- [ ] 12:00 deploy on merge off; deployed commit noted
- [ ] Two rehearsals, Wi-Fi and hotspot; fallback profiles replay; second key at hand

## Appendix A. Reference code
Status of each file. **Run `pytest -q` after pasting each one; do not trust a label over a test.**

| File | Status |
|---|---|
| `platform/usage.py`, `platform/cache.py` | [verified] in the prototype, unchanged here |
| `platform/db.py`, `platform/store.py` | [verified] design; this version adds the `intros` table and renames a column. With these two files in place of today's `store.py`, the 63 tests of `main` + #14 + #13 + intros still pass |
| `platform/settings.py`, `platform/fakes.py`, `platform/parts.py` | [ported, not run] beyond an import check and a check that `apply_mocks` installs and restores the functions |
| `platform/runs.py` | [ported, not run]. The prototype version passed its 11 stream tests; this one changes the event shapes to #13's and puts `id:` after `data:` |
| pipeline and `main.py` pieces | [ported, not run]. They are the prototype's code with names changed to today's modules |
| `scripts/smoke.sh` | [verified] against the prototype under `uvicorn` |
| `integration/test_parts_live.py` | [verified] against tonight's stubs: 5 pass, the Nova check fails because the stub returns nothing, as it should |

The prototype also held about 50 tests written for its own event shapes. They are not pasted here because they would not pass against #13 unchanged; the "Tests to add" column in section 3 lists what each must assert. TODO: write them against the final shapes.

### A.1 `backend/app/platform/settings.py`

```python
"""Part 4. Runtime knobs, read from env at call time so tests and Railway can flip them without a deploy of new code.
(pipeline.MAX_PARALLEL / PIPELINE_MAX_PARALLEL and SSE_HEARTBEAT_SECONDS keep living where PR #13 put them.)"""
from __future__ import annotations

import math
import os

PART_GROUPS = ("people", "nova", "cards", "converse", "shortlist", "judge", "interview")


def _num(name: str, default: float) -> float:
    try:
        v = float(os.getenv(name, ""))
    except ValueError:
        return default
    return v if v > 0 and math.isfinite(v) else default


def mock_parts() -> set[str]:
    """MOCK_PARTS=all or a comma list of PART_GROUPS. MOCK_LLM=1 is an alias for all (the name used in docs/build-plan.md)."""
    if os.getenv("MOCK_LLM", "") == "1":
        return set(PART_GROUPS)
    raw = {x.strip() for x in os.getenv("MOCK_PARTS", "").split(",") if x.strip()}
    return set(PART_GROUPS) if "all" in raw else raw & set(PART_GROUPS)


def db_path() -> str: return os.getenv("DB_PATH", "") or ":memory:"
def seed_mode() -> str: return os.getenv("SEED_MODE", "sync")                 # sync | background | off
def heartbeat_s() -> float: return _num("SSE_HEARTBEAT_SECONDS", 15)
def max_turns() -> int: return int(_num("MAX_TURNS", 8))
def run_timeout_s() -> float: return _num("RUN_TIMEOUT_SECONDS", 150)         # wall clock for all conversations of one run
def nova_timeout_s() -> float: return _num("NOVA_TIMEOUT_SECONDS", 20)
def nova_live() -> bool: return os.getenv("NOVA_LIVE", "1") == "1"            # live Nova search inside every run
def ensure_nova() -> bool: return os.getenv("ENSURE_NOVA", "1") == "1"        # at least one Nova person among the candidates
def global_max() -> int: return int(_num("GLOBAL_MAX_CONVERSATIONS", 10))     # across all runs of this process
def max_runs_per_profile() -> int: return int(_num("MAX_RUNS_PER_PROFILE", 10))
def pair_cache_on() -> bool: return os.getenv("PAIR_CACHE", "1") == "1"


def replay_turn_delay_s() -> float:                                           # pacing when a cached conversation is replayed
    try:
        return max(0.0, float(os.getenv("REPLAY_TURN_DELAY_MS", "0") or 0)) / 1000
    except ValueError:
        return 0.0
```

### A.2 `backend/app/platform/fakes.py`

```python
"""Part 4. Offline stand-ins for Parts 1 to 3, frozen from the skeleton stubs (commit 3edb552) before the parts replace them.
Installed over the real functions by app.platform.parts.apply_mocks for every group listed in MOCK_PARTS: in tests and CI
(no API key), for the front's mock mode, and as the fallback when a real part is late or broken. No network, no LLM.
Differences from the stubs: converse plays 4 scripted turns (optional delay FAKE_TURN_DELAY_MS) and reports token counts,
judge returns 4 and 4 (a match under the current rule) so the double yes can be exercised."""
from __future__ import annotations

import os
import time
import uuid

from app.contracts import AgentCard, Candidate, Conversation, IntroResult, OnTurn, Person, Turn, Verdict


def parse_cv(pdf_bytes: bytes) -> str:
    from io import BytesIO
    from pypdf import PdfReader
    return "\n".join((p.extract_text() or "") for p in PdfReader(BytesIO(pdf_bytes)).pages).strip()


def person_from_upload(person_id: str, name: str, cv_text: str, interests: list[str], offers: list[str]) -> Person:
    return Person(id=person_id, source="live", display_name=name, cv_text=cv_text, interests=interests, offers=offers)


def load_event_attendees(event_id: str) -> list[Person]:
    return [
        Person(id="R001", source="dataset", display_name="Ana", headline="Product manager, fintech", city="Madrid",
               cv_text="8 years in product at fintech startups.", interests=["Find a cofounder"], offers=["Mentoring in product"]),
        Person(id="R002", source="dataset", display_name="Luis", headline="Backend engineer", city="Madrid",
               cv_text="Python and data platforms.", interests=["Join an early startup"], offers=["Technical due diligence"]),
        Person(id="R003", source="dataset", display_name="Marta", headline="Recruiter, AI startups", city="Barcelona",
               cv_text="Hiring for AI teams.", interests=["Meet senior engineers"], offers=["Intros to hiring managers"]),
    ]


def search_nova(query: str, limit: int = 5) -> list[Person]:
    """Like the stub: nothing. FAKE_NOVA=1 adds one placeholder so the front can build the "outside the room" card.
    Never present the placeholder as a real Nova profile."""
    if os.getenv("FAKE_NOVA", "") != "1":
        return []
    return [Person(id="N001", source="nova", display_name="Nova placeholder (fake)", headline="Senior product, fintech", city="Madrid",
                   cv_text="Placeholder, not a Nova Recruiter profile.", interests=["Advisory roles"], offers=["Fintech product experience"],
                   extra={"fake": True})][:limit]


def build_card(person: Person) -> AgentCard:
    return AgentCard(person_id=person.id, summary=f"{person.display_name}, {person.headline}".strip(", "),
                     wants=person.interests, offers=person.offers, style=person.intro_style)


def converse(a: AgentCard, b: AgentCard, max_turns: int = 8, on_turn: OnTurn | None = None) -> Conversation:
    delay = float(os.getenv("FAKE_TURN_DELAY_MS", "0") or 0) / 1000
    script = [(a, f"Hi, I am looking for: {', '.join(a.wants) or 'new people'}."),
              (b, f"I can help with: {', '.join(b.offers) or 'not much yet'}. What are you building?"),
              (a, f"I offer: {', '.join(a.offers) or 'curiosity'}. Would a 15 minute coffee make sense?"),
              (b, "Yes, find me after the opening talk.")]
    turns = []
    for who, text in script[:max_turns]:
        if delay:
            time.sleep(delay)
        t = Turn(speaker=who.person_id, text=text)
        turns.append(t)
        if on_turn:
            on_turn(t)
    return Conversation(id=str(uuid.uuid4()), a_id=a.person_id, b_id=b.person_id, turns=turns, model="fake",
                        input_tokens=40 * len(turns), output_tokens=15 * len(turns))


def shortlist(me: AgentCard, pool: list[AgentCard], k: int = 5) -> list[Candidate]:
    return [Candidate(person_id=c.person_id, prefilter_score=0.5, why="fake") for c in pool if c.person_id != me.person_id][:k]


def judge(conv: Conversation, a: AgentCard, b: AgentCard) -> Verdict:
    return Verdict(a_id=a.person_id, b_id=b.person_id, value_for_a=4, value_for_b=4, dealbreaker_hit=False,
                   evidence=[t.text for t in conv.turns[:1]], first_question="What are you working on now?", reasons=["fake"])


def intro_from_media(media: bytes, mime: str) -> IntroResult:
    return IntroResult(transcript="", style="")
```

### A.3 `backend/app/platform/parts.py`

```python
"""Part 4. Feature flag for the other parts. apply_mocks() replaces, in memory, the public functions of every group listed in
MOCK_PARTS with the offline fakes. The pipeline and the API keep calling people.*, agents.*, matching.* and interview.*
as always, so nothing else changes. Their files are never edited. /health reports what is mocked.

  MOCK_PARTS=all                              everything offline (tests, CI, front development; MOCK_LLM=1 is an alias)
  MOCK_PARTS=nova,converse,shortlist,judge    real seed and real cards, the rest offline (integration, step by step)
  MOCK_PARTS=                                 everything real
"""
from __future__ import annotations

from app import agents, interview, matching, people
from app.platform import fakes, settings

GROUPS = {
    "people": (people, ("parse_cv", "person_from_upload", "load_event_attendees")),
    "nova": (people, ("search_nova",)),
    "cards": (agents, ("build_card",)),
    "converse": (agents, ("converse",)),
    "shortlist": (matching, ("shortlist",)),
    "judge": (matching, ("judge",)),               # decide is plain code and is never mocked
    "interview": (interview, ("intro_from_media",)),
}
_real: dict[tuple[str, str], object] = {}


def apply_mocks(groups: set[str] | str | None = None) -> set[str]:
    """Idempotent. Call it before the seed. Groups not listed get their real function back."""
    if groups is None:
        groups = settings.mock_parts()
    elif isinstance(groups, str):
        groups = set(settings.PART_GROUPS) if groups == "all" else {g.strip() for g in groups.split(",") if g.strip()}
    for group, (module, names) in GROUPS.items():
        for name in names:
            _real.setdefault((group, name), getattr(module, name))
            setattr(module, name, getattr(fakes, name) if group in groups else _real[(group, name)])
    return set(groups) & set(GROUPS)
```

### A.4 `backend/app/platform/db.py`

```python
"""Part 4. One SQLite connection for the whole process, guarded by a lock. DB_PATH=:memory: (default) or a file on the volume."""
from __future__ import annotations

import os
import sqlite3
import threading
from contextlib import contextmanager

SCHEMA_VERSION = "1"

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS people        (id TEXT PRIMARY KEY, json TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS cards         (id TEXT PRIMARY KEY, json TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS conversations (id TEXT PRIMARY KEY, json TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS results       (id TEXT PRIMARY KEY, json TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS intros        (id TEXT PRIMARY KEY, json TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS card_cache (person_hash TEXT PRIMARY KEY, json TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS pair_cache (key TEXT PRIMARY KEY, a_id TEXT NOT NULL, b_id TEXT NOT NULL,
  conversation TEXT NOT NULL, verdict TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS runs (
  id TEXT PRIMARY KEY, person_id TEXT NOT NULL, status TEXT NOT NULL, started_at TEXT NOT NULL, finished_at TEXT,
  duration_ms INTEGER, k INTEGER, with_nova INTEGER, card_hash TEXT, conversations INTEGER DEFAULT 0, errors INTEGER DEFAULT 0,
  matches INTEGER DEFAULT 0, cache_hits INTEGER DEFAULT 0, input_tokens INTEGER DEFAULT 0, output_tokens INTEGER DEFAULT 0, error TEXT);
CREATE INDEX IF NOT EXISTS ix_runs_person ON runs(person_id, started_at);
CREATE TABLE IF NOT EXISTS run_events (run_id TEXT NOT NULL, seq INTEGER NOT NULL, type TEXT NOT NULL, data TEXT NOT NULL,
  at TEXT NOT NULL, PRIMARY KEY (run_id, seq));
CREATE TABLE IF NOT EXISTS run_stages (
  id INTEGER PRIMARY KEY AUTOINCREMENT, run_id TEXT NOT NULL, stage TEXT NOT NULL, with_id TEXT, duration_ms INTEGER NOT NULL,
  model TEXT, input_tokens INTEGER DEFAULT 0, output_tokens INTEGER DEFAULT 0, cached INTEGER DEFAULT 0, ok INTEGER DEFAULT 1, error TEXT);
CREATE INDEX IF NOT EXISTS ix_stages_run ON run_stages(run_id);
"""


class DB:
    def __init__(self, path: str) -> None:
        self.path = path
        if path != ":memory:":
            os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(path, check_same_thread=False, isolation_level=None)  # autocommit; tx() opens transactions
        self._conn.row_factory = sqlite3.Row
        if path != ":memory:":
            self._conn.execute(f"PRAGMA journal_mode={os.getenv('SQLITE_JOURNAL', 'WAL')}")
            self._conn.execute("PRAGMA synchronous=NORMAL")
        self._conn.execute("PRAGMA busy_timeout=5000")
        self._conn.executescript(SCHEMA)
        self._conn.execute("INSERT OR IGNORE INTO meta(key, value) VALUES('schema_version', ?)", (SCHEMA_VERSION,))

    def q(self, sql: str, args: tuple = ()) -> list[sqlite3.Row]:
        with self._lock:
            return self._conn.execute(sql, args).fetchall()

    def x(self, sql: str, args: tuple = ()) -> int:
        with self._lock:
            return self._conn.execute(sql, args).rowcount

    @contextmanager
    def tx(self):
        """Serialised write transaction for check-then-write rules that live in SQL."""
        with self._lock:
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                yield self._conn
                self._conn.execute("COMMIT")
            except BaseException:
                self._conn.execute("ROLLBACK")
                raise
```

### A.5 `backend/app/platform/store.py`

```python
"""Part 4. Store. Same interface as before (dict-like attributes), now written through to SQLite.
Reads come from memory; every assignment is also an upsert. Always assign whole values:
store.results[pid] = new_list (never store.results[pid].append(x), that would not be persisted)."""
from __future__ import annotations

import threading
from collections.abc import MutableMapping
from typing import Any

from pydantic import TypeAdapter

from app.contracts import AgentCard, Conversation, MatchResult, Person, now
from app.platform import settings
from app.platform.db import DB
from app.platform.models import Intro


class Table(MutableMapping):
    def __init__(self, db: DB, name: str, type_: Any) -> None:
        self._db, self._name, self._ta = db, name, TypeAdapter(type_)
        self._lock = threading.RLock()
        self._mem: dict[str, Any] = {r["id"]: self._ta.validate_json(r["json"]) for r in db.q(f"SELECT id, json FROM {name} ORDER BY rowid")}

    def __getitem__(self, key: str): return self._mem[key]
    def __contains__(self, key: object) -> bool: return key in self._mem
    def __len__(self) -> int: return len(self._mem)
    def __iter__(self): return iter(list(self._mem))            # snapshot: safe while another thread writes
    def keys(self): return list(self._mem)
    def values(self): return list(self._mem.values())
    def items(self): return list(self._mem.items())
    def get(self, key, default=None): return self._mem.get(key, default)

    def __setitem__(self, key: str, value) -> None:
        with self._lock:
            self._db.x(f"INSERT INTO {self._name}(id, json, updated_at) VALUES(?,?,?) "
                       "ON CONFLICT(id) DO UPDATE SET json=excluded.json, updated_at=excluded.updated_at",
                       (key, self._ta.dump_json(value).decode(), now().isoformat()))
            self._mem[key] = value

    def __delitem__(self, key: str) -> None:
        with self._lock:
            self._db.x(f"DELETE FROM {self._name} WHERE id=?", (key,))
            del self._mem[key]


class Store:
    def __init__(self, path: str | None = None) -> None:
        self.db = DB(path or settings.db_path())
        self.people: MutableMapping[str, Person] = Table(self.db, "people", Person)
        self.cards: MutableMapping[str, AgentCard] = Table(self.db, "cards", AgentCard)
        self.conversations: MutableMapping[str, Conversation] = Table(self.db, "conversations", Conversation)
        self.results: MutableMapping[str, list[MatchResult]] = Table(self.db, "results", list[MatchResult])
        self.intros: MutableMapping[str, Intro] = Table(self.db, "intros", Intro)  # key: intro.id


store = Store()
```

### A.6 `backend/app/platform/usage.py`

```python
"""Part 4. Token accounting without touching the contract. Parts 2 and 3 may call usage.record(...) right after each
Claude call (one line). The pipeline opens a stage around every part call and reads what was recorded in that thread."""
from __future__ import annotations

import contextvars
from contextlib import contextmanager
from dataclasses import dataclass


@dataclass
class Tally:
    model: str = ""
    input_tokens: int = 0
    output_tokens: int = 0
    calls: int = 0


_current: contextvars.ContextVar[Tally | None] = contextvars.ContextVar("usage_tally", default=None)


def record(model: str, input_tokens: int, output_tokens: int) -> None:
    """Safe to call anywhere, any time: does nothing outside a pipeline stage and never raises."""
    try:
        t = _current.get()
        if t is not None:
            t.model, t.calls = model or t.model, t.calls + 1
            t.input_tokens += int(input_tokens or 0)
            t.output_tokens += int(output_tokens or 0)
    except Exception:
        pass


@contextmanager
def stage():
    t = Tally()
    token = _current.set(t)
    try:
        yield t
    finally:
        _current.reset(token)
```

### A.7 `backend/app/platform/cache.py`

```python
"""Part 4. Caches that survive restarts: agent cards by person content, conversations plus verdicts by pair of cards."""
from __future__ import annotations

import hashlib
import json
from functools import lru_cache
from pathlib import Path

from app.contracts import AgentCard, Conversation, Person, Verdict, now
from app.platform import settings
from app.platform.store import store

APP_DIR = Path(__file__).resolve().parent.parent


def _sha(*chunks: str) -> str:
    h = hashlib.sha256()
    for c in chunks:
        h.update(c.encode()); h.update(b"\x00")
    return h.hexdigest()[:32]


@lru_cache(maxsize=None)
def code_fingerprint(*folders: str) -> str:
    """Hash of every .py and .md file in the given part folders. A prompt or code change there invalidates the cache."""
    h = hashlib.sha256()
    for folder in folders:
        for f in sorted((APP_DIR / folder).rglob("*")):
            if f.is_file() and f.suffix in (".py", ".md", ".txt", ".json"):
                h.update(str(f.relative_to(APP_DIR)).encode()); h.update(f.read_bytes())
    return h.hexdigest()[:16]


def _canon(model, exclude: set[str] | None = None) -> str:
    """Canonical JSON: equal objects hash the same even if a dict inside was built in another key order."""
    return json.dumps(model.model_dump(mode="json", exclude=exclude), sort_keys=True, ensure_ascii=False)


def _mode(*groups: str) -> str:
    return ",".join(sorted(g for g in groups if g in settings.mock_parts())) or "real"


def person_hash(p: Person) -> str:
    return _sha(_canon(p, {"id"}), code_fingerprint("agents"), _mode("cards"))


def card_hash(c: AgentCard) -> str:
    return _sha(_canon(c))


def cached_card(p: Person) -> AgentCard | None:
    rows = store.db.q("SELECT json FROM card_cache WHERE person_hash=?", (person_hash(p),))
    return AgentCard.model_validate_json(rows[0]["json"]).model_copy(update={"person_id": p.id}) if rows else None


def save_card(p: Person, card: AgentCard) -> None:
    store.db.x("INSERT OR REPLACE INTO card_cache(person_hash, json, created_at) VALUES(?,?,?)",
               (person_hash(p), card.model_dump_json(), now().isoformat()))


def pair_key(a: AgentCard, b: AgentCard, max_turns: int) -> str:
    """Ordered (a speaks first). Changes when either card, the turn limit, the mock mode or the code of Parts 2 and 3 changes."""
    return _sha(_canon(a), _canon(b), str(max_turns), code_fingerprint("agents", "matching"), _mode("converse", "judge"))


def get_pair(key: str) -> tuple[Conversation, Verdict] | None:
    if not settings.pair_cache_on():
        return None
    rows = store.db.q("SELECT conversation, verdict FROM pair_cache WHERE key=?", (key,))
    return (Conversation.model_validate_json(rows[0]["conversation"]), Verdict.model_validate_json(rows[0]["verdict"])) if rows else None


def put_pair(key: str, conv: Conversation, verdict: Verdict) -> None:
    store.db.x("INSERT OR REPLACE INTO pair_cache(key, a_id, b_id, conversation, verdict, created_at) VALUES(?,?,?,?,?,?)",
               (key, conv.a_id, conv.b_id, conv.model_dump_json(), verdict.model_dump_json(), now().isoformat()))
```

### A.8 `backend/app/platform/runs.py`

```python
"""Part 4. Run registry: one background thread per run, an append-only event log per run (memory plus SQLite),
any number of SSE readers that replay from any position, and the tables behind /runs/{id} and /metrics."""
from __future__ import annotations

import json
import logging
import threading
import uuid
from datetime import datetime
from typing import Iterator

from app.contracts import RunEvent, now
from app.platform import cache, settings
from app.platform.store import store

log = logging.getLogger("platform.runs")


def sse(seq: int, ev: RunEvent) -> str:
    """event first, as before; the id line lets EventSource resume with Last-Event-ID."""
    return f"event: {ev.type}\ndata: {json.dumps(ev.data, default=str)}\nid: {seq}\n\n"


class RunState:
    def __init__(self, run_id: str, person_id: str, status: str = "running", events: list[RunEvent] | None = None) -> None:
        self.id, self.person_id, self.status = run_id, person_id, status
        self.events: list[RunEvent] = events or []
        self.cond = threading.Condition()

    def emit(self, ev: RunEvent) -> None:
        with self.cond:
            self.events.append(ev)
            store.db.x("INSERT OR REPLACE INTO run_events(run_id, seq, type, data, at) VALUES(?,?,?,?,?)",
                       (self.id, len(self.events), ev.type, json.dumps(ev.data, default=str), ev.at.isoformat()))
            self.cond.notify_all()

    def finish(self, status: str) -> None:
        with self.cond:
            self.status = status
            self.cond.notify_all()

    def stream(self, after: int = 0, heartbeat: float | None = None) -> Iterator[str]:
        """SSE text chunks. Replays events after position `after`, then follows the run live. Comment lines keep proxies open."""
        hb = heartbeat or settings.heartbeat_s()
        i = max(0, after)
        yield "retry: 3000\n\n"
        while True:
            with self.cond:
                if i >= len(self.events) and self.status == "running":
                    self.cond.wait(timeout=hb)
                batch, running = self.events[i:], self.status == "running"
            if batch:
                for ev in batch:
                    i += 1
                    yield sse(i, ev)
            elif running:
                yield ": ping\n\n"
            else:
                return


class RunLimit(Exception):
    pass


class RunManager:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._runs: dict[str, RunState] = {}
        self._active: dict[str, str] = {}          # person_id -> run_id of the run in flight

    def start(self, person_id: str, k: int = 5, with_nova: bool | None = None, include: list[str] | None = None) -> RunState:
        """Single flight: while a run is in flight for a profile, every caller gets that same run."""
        with self._lock:
            rid = self._active.get(person_id)
            if rid and self._runs[rid].status == "running":
                return self._runs[rid]
            n = store.db.q("SELECT COUNT(*) AS n FROM runs WHERE person_id=?", (person_id,))[0]["n"]
            if n >= settings.max_runs_per_profile():
                raise RunLimit(f"run limit reached for {person_id} ({n})")
            state = RunState("run_" + uuid.uuid4().hex[:12], person_id)
            self._runs[state.id] = state
            self._active[person_id] = state.id
            begin(state.id, person_id, k, bool(settings.nova_live() if with_nova is None else with_nova))
        threading.Thread(target=self._work, args=(state, k, with_nova, include), daemon=True, name=state.id).start()
        return state

    def _work(self, state: RunState, k: int, with_nova: bool | None, include: list[str] | None) -> None:
        from app.platform import pipeline            # late import: pipeline imports this module for the run log
        status = "done"
        try:
            pipeline.run(state.person_id, emit=state.emit, k=k,
                         with_nova=settings.nova_live() if with_nova is None else with_nova, run_id=state.id, include=include)
        except Exception:                            # same shape as before: a generic error, then done closes the stream
            log.exception("run %s failed", state.id)
            status = "error"
            state.emit(RunEvent(type="error", data={"stage": "run", "message": "run failed"}))
            state.emit(RunEvent(type="done", data={"matches": 0, "errors": 1}))
            end(state.id, "error", errors=1, error="run failed, see the server log")
        finally:
            state.finish(status)

    def get(self, run_id: str) -> RunState | None:
        with self._lock:
            if run_id in self._runs:
                return self._runs[run_id]
        rows = store.db.q("SELECT person_id, status FROM runs WHERE id=?", (run_id,))
        if not rows:
            return None
        evs = [RunEvent(type=r["type"], data=json.loads(r["data"]), at=r["at"])
               for r in store.db.q("SELECT type, data, at FROM run_events WHERE run_id=? ORDER BY seq", (run_id,))]
        state = RunState(run_id, rows[0]["person_id"], status=rows[0]["status"], events=evs)
        with self._lock:
            return self._runs.setdefault(run_id, state)

    def attach_or_start(self, person_id: str, fresh: bool = False, k: int = 5) -> RunState:
        """In flight: join it. Finished with the same agent card and not fresh: replay it for free. Otherwise start one."""
        with self._lock:
            rid = self._active.get(person_id)
            if rid and self._runs[rid].status == "running":
                return self._runs[rid]
        if not fresh:
            rows = store.db.q("SELECT id, card_hash FROM runs WHERE person_id=? AND status='done' ORDER BY started_at DESC LIMIT 1", (person_id,))
            if rows and rows[0]["card_hash"] == cache.card_hash(store.cards[person_id]):
                return self.get(rows[0]["id"])
        return self.start(person_id, k=k)


runs = RunManager()


# ---- run log: the rows behind GET /runs/{id} and GET /metrics -------------------------------------------------------

def begin(run_id: str, person_id: str, k: int, with_nova: bool) -> None:
    card = store.cards.get(person_id)
    store.db.x("INSERT OR IGNORE INTO runs(id, person_id, status, started_at, k, with_nova, card_hash) VALUES(?,?,?,?,?,?,?)",
               (run_id, person_id, "running", now().isoformat(), k, int(with_nova), cache.card_hash(card) if card else ""))


def stage(run_id: str, name: str, duration_ms: int, with_id: str | None = None, model: str = "", input_tokens: int = 0,
          output_tokens: int = 0, cached: bool = False, ok: bool = True, error: str | None = None) -> None:
    store.db.x("INSERT INTO run_stages(run_id, stage, with_id, duration_ms, model, input_tokens, output_tokens, cached, ok, error) "
               "VALUES(?,?,?,?,?,?,?,?,?,?)",
               (run_id, name, with_id, duration_ms, model, input_tokens, output_tokens, int(cached), int(ok), error))
    log.info(json.dumps({"run": run_id, "stage": name, "with": with_id, "ms": duration_ms, "model": model,
                         "in": input_tokens, "out": output_tokens, "cached": cached, "ok": ok, "error": error}))


def end(run_id: str, status: str, conversations: int = 0, errors: int = 0, matches: int = 0, error: str | None = None) -> None:
    t = store.db.q("SELECT COALESCE(SUM(input_tokens),0) AS i, COALESCE(SUM(output_tokens),0) AS o, COALESCE(SUM(cached),0) AS c "
                   "FROM run_stages WHERE run_id=?", (run_id,))[0]
    hits = store.db.q("SELECT COUNT(*) AS n FROM run_stages WHERE run_id=? AND stage='converse' AND cached=1", (run_id,))[0]["n"]
    started = store.db.q("SELECT started_at FROM runs WHERE id=?", (run_id,))
    dur = int((now() - datetime.fromisoformat(started[0]["started_at"])).total_seconds() * 1000) if started else None
    store.db.x("UPDATE runs SET status=?, finished_at=?, duration_ms=?, conversations=?, errors=?, matches=?, cache_hits=?, "
               "input_tokens=?, output_tokens=?, error=? WHERE id=?",
               (status, now().isoformat(), dur, conversations, errors, matches, hits, t["i"], t["o"], error, run_id))


def recover() -> int:
    """On boot: runs that were in flight when the process died can never finish. Close them so readers do not hang."""
    rows = store.db.q("SELECT id FROM runs WHERE status='running'")
    for r in rows:
        n = store.db.q("SELECT COALESCE(MAX(seq),0) AS n FROM run_events WHERE run_id=?", (r["id"],))[0]["n"]
        for i, (type_, data) in enumerate((("error", {"stage": "run", "message": "interrupted by a restart"}), ("done", {"matches": 0, "errors": 1})), 1):
            store.db.x("INSERT INTO run_events(run_id, seq, type, data, at) VALUES(?,?,?,?,?)", (r["id"], n + i, type_, json.dumps(data), now().isoformat()))
        store.db.x("UPDATE runs SET status='error', error='interrupted by restart', finished_at=? WHERE id=?", (now().isoformat(), r["id"]))
    return len(rows)


def summary(run_id: str) -> dict | None:
    rows = store.db.q("SELECT * FROM runs WHERE id=?", (run_id,))
    if not rows:
        return None
    out = dict(rows[0])
    out["run_id"] = out.pop("id")
    out["with_nova"] = bool(out["with_nova"])
    out["stages"] = [{**dict(s), "cached": bool(s["cached"]), "ok": bool(s["ok"])}
                     for s in store.db.q("SELECT stage, with_id, duration_ms, model, input_tokens, output_tokens, cached, ok, error "
                                         "FROM run_stages WHERE run_id=? ORDER BY id", (run_id,))]
    return out


def _pct(xs: list[int], p: float) -> int | None:
    xs = sorted(x for x in xs if x is not None)
    return xs[min(len(xs) - 1, int(round(p * (len(xs) - 1))))] if xs else None


def metrics() -> dict:
    rs = store.db.q("SELECT status, duration_ms, input_tokens, output_tokens, matches, errors FROM runs")
    done = [r["duration_ms"] for r in rs if r["status"] == "done"]
    by_stage: dict[str, dict] = {}
    for s in store.db.q("SELECT stage, model, duration_ms, input_tokens, output_tokens, cached, ok FROM run_stages"):
        b = by_stage.setdefault(s["stage"], {"count": 0, "errors": 0, "cached": 0, "input_tokens": 0, "output_tokens": 0, "_ms": [], "models": []})
        b["count"] += 1; b["errors"] += 0 if s["ok"] else 1; b["cached"] += s["cached"]
        b["input_tokens"] += s["input_tokens"]; b["output_tokens"] += s["output_tokens"]
        if not s["cached"]:
            b["_ms"].append(s["duration_ms"])
        if s["model"] and s["model"] not in b["models"]:
            b["models"].append(s["model"])
    for b in by_stage.values():
        ms = b.pop("_ms")
        b["p50_ms"], b["p95_ms"] = _pct(ms, 0.5), _pct(ms, 0.95)
    return {
        "runs": {"total": len(rs), **{st: sum(r["status"] == st for r in rs) for st in ("running", "done", "error")}},
        "run_duration_ms": {"p50": _pct(done, 0.5), "p95": _pct(done, 0.95), "max": max(done) if done else None},
        "tokens": {"input": sum(r["input_tokens"] or 0 for r in rs), "output": sum(r["output_tokens"] or 0 for r in rs)},
        "by_stage": by_stage,
        "pair_cache_entries": store.db.q("SELECT COUNT(*) AS n FROM pair_cache")[0]["n"],
    }
```

### A.9 `backend/app/platform/pipeline.py`: seed, card reuse and shortlist rules

Add to the file from #13. New imports: `time`, `uuid`, `wait` from `concurrent.futures`, `AgentCard`, `Candidate`, `Person` from `app.contracts`, and `from app.platform import cache, runs as runlog, settings, usage`. `seed()` replaces the current one. In `run`, the pool and shortlist lines become `cands = _shortlist(me, k, include)` inside the existing `try`, and the Nova loop stores people with `_put_person(p)`.

```python
seed_state = {"status": "pending", "people": 0, "cards_built": 0, "cards_reused": 0, "errors": []}
_seed_lock = threading.Lock()


def _source(pid: str) -> str:
    p = store.people.get(pid)
    return p.source if p else ""


def card_for(p: Person) -> tuple[AgentCard, bool]:
    """Card for a person, reusing the persisted one when the person's data has not changed. Returns (card, reused)."""
    hit = cache.cached_card(p)
    if hit:
        return hit, True
    card = agents.build_card(p)
    cache.save_card(p, card)
    return card, False


def _put_person(p: Person, card: AgentCard | None = None) -> bool:
    """Store a person and make sure a current card exists. True when nothing had to be built."""
    old = store.people.get(p.id)
    if old == p and p.id in store.cards:
        return True
    reused = card is not None
    if card is None:
        card, reused = card_for(p)
    store.people[p.id] = p
    store.cards[p.id] = card
    return reused


def seed() -> None:
    """Idempotent. A restart with the same people makes zero LLM calls. Dataset people that left the seed are removed.
    Cards are built in parallel but stored in the order Part 1 returned the people, so the pool order is stable."""
    with _seed_lock:
        seed_state.update(status="running", errors=[], cards_built=0, cards_reused=0)
        try:
            attendees = people.load_event_attendees(DEFAULT_EVENT.id)
            extra: list[Person] = []
            for q in [x.strip() for x in os.getenv("NOVA_SEED_QUERIES", "").split(";") if x.strip()]:
                try:
                    extra += people.search_nova(q, limit=int(os.getenv("NOVA_SEED_LIMIT", "5")))
                except Exception as e:                      # Nova down must not block the boot
                    seed_state["errors"].append(f"nova:{q[:40]}: {e}"[:200])

            def build(p: Person):
                try:
                    if store.people.get(p.id) == p and p.id in store.cards:
                        return p, store.cards[p.id], True
                    return (p, *card_for(p))
                except Exception as e:
                    return p, None, f"{p.id}: {type(e).__name__}: {e}"[:200]

            with ThreadPoolExecutor(max_workers=max(1, MAX_PARALLEL), thread_name_prefix="seed") as ex:
                built = list(ex.map(build, attendees + extra))
            for p, card, reused in built:                   # single thread, input order
                if card is None:
                    seed_state["errors"].append(reused)
                    continue
                _put_person(p, card)
                seed_state["cards_reused" if reused is True else "cards_built"] += 1
            keep = {p.id for p in attendees}
            for pid, p in store.people.items():
                if p.source == "dataset" and pid not in keep:
                    del store.people[pid]
                    store.cards.pop(pid, None)
            seed_state.update(status="done", people=len(store.people))
        except Exception as e:
            seed_state.update(status="error")
            seed_state["errors"].append(str(e)[:200])
            raise


def _shortlist(me: AgentCard, k: int, include: list[str] | None) -> list[Candidate]:
    """Part 3 picks; the platform only cleans (unknown ids, self, duplicates, more than k) and applies two event rules."""
    pool = [c for pid, c in store.cards.items() if pid != me.person_id]
    seen: set[str] = set()
    cands: list[Candidate] = []
    for c in matching.shortlist(me, pool, k=k):
        if c.person_id in store.cards and c.person_id != me.person_id and c.person_id not in seen:
            seen.add(c.person_id)
            cands.append(c)
    cands = cands[:k]

    forced: set[str] = set()

    def force(pid: str, why: str) -> None:
        if pid in seen or pid not in store.cards or pid == me.person_id:
            return
        if len(cands) >= k:
            weakest = next((c for c in reversed(cands) if c.person_id not in forced), None)   # last pick that nobody forced
            if weakest is None:
                return
            cands.remove(weakest)
            seen.discard(weakest.person_id)
        seen.add(pid)
        forced.add(pid)
        cands.append(Candidate(person_id=pid, prefilter_score=0.5, why=why))

    for pid in include or []:                               # demo and product: "also check this person"
        force(pid, "requested by the user")
    nova = [c for pid, c in store.cards.items() if pid != me.person_id and _source(pid) == "nova"]
    if settings.ensure_nova() and nova and not any(_source(c.person_id) == "nova" for c in cands):
        best = matching.shortlist(me, nova, k=1)               # still Part 3's ranking, restricted to Nova people
        if best and best[0].person_id in store.cards:
            force(best[0].person_id, best[0].why or "best profile from Nova Recruiter")
    return cands
```

### A.10 `backend/app/platform/pipeline.py`: the task of one candidate

The `task` of #13 with the new lines marked. It needs, at module level, `_gate = threading.BoundedSemaphore(settings.global_max())`, `class ConversationCancelled(Exception)` and `def _ms(t0): return int((time.perf_counter() - t0) * 1000)`; and inside `run`, before it, `run_id = run_id or "run_" + uuid.uuid4().hex[:12]`, `runlog.begin(run_id, person_id, k, with_nova)`, `abandoned = threading.Event()` and `dead: set[str] = set()`. After `done` is emitted call `runlog.end(run_id, "done", conversations=len(results), errors=errors, matches=...)`. The executor block is the one in section 4.1.

```python
        def task(c) -> tuple[MatchResult | None, bool]:
            """Returns (result, failed). Same contract as today; new lines are marked."""
            if cancelled():
                return None, False
            cid = c.person_id
            stage = "converse"
            sent = 0
            try:
                other = store.cards[cid]

                def on_turn(t):
                    nonlocal sent
                    if abandoned.is_set():                               # new: the run stopped waiting for this conversation
                        raise ConversationCancelled(cid)
                    sent += 1
                    if not cancelled():
                        safe_emit(RunEvent(type="turn", data={"with": cid, **t.model_dump()}))

                key = cache.pair_key(me, other, settings.max_turns())    # new: pair cache
                hit = cache.get_pair(key)
                t0 = time.perf_counter()
                if hit:
                    conv, v = hit
                    for t in conv.turns:
                        on_turn(t)
                        time.sleep(settings.replay_turn_delay_s())
                    store.conversations[conv.id] = conv
                    runlog.stage(run_id, "converse", _ms(t0), cid, model=conv.model, cached=True)
                else:
                    if not _gate.acquire(timeout=settings.run_timeout_s()):   # new: global gate
                        raise TimeoutError("no free conversation slot")
                    try:
                        with usage.stage() as u:                         # new: tokens recorded by the part, if any
                            conv = agents.converse(me, other, max_turns=settings.max_turns(), on_turn=on_turn)
                    finally:
                        _gate.release()
                    for t in conv.turns[sent:]:                          # new: the part forgot on_turn
                        on_turn(t)
                    store.conversations[conv.id] = conv
                    runlog.stage(run_id, "converse", _ms(t0), cid, model=conv.model or u.model,
                                 input_tokens=u.input_tokens or conv.input_tokens, output_tokens=u.output_tokens or conv.output_tokens)
                    if cancelled():
                        return None, False
                    stage = "judge"
                    t0 = time.perf_counter()
                    with usage.stage() as u:
                        v = matching.judge(conv, me, other)
                    runlog.stage(run_id, "judge", _ms(t0), cid, model=u.model, input_tokens=u.input_tokens, output_tokens=u.output_tokens)
                    cache.put_pair(key, conv, v)
                safe_emit(RunEvent(type="verdict", data={**v.model_dump(), "with": cid}))
                if cancelled():
                    return None, False
                stage = "decide"
                r = matching.decide(v, conv.id)                          # never cached: threshold changes apply at once
                safe_emit(RunEvent(type="result", data={**r.model_dump(), "with": cid}))
                return r, False
            except ConversationCancelled:
                return None, False
            except Exception as e:
                runlog.stage(run_id, stage, _ms(t0) if "t0" in locals() else 0, cid, ok=False, error=type(e).__name__)
                error(cid, stage, e)
                return None, True
```

### A.11 `backend/app/main.py`: pieces to add or replace

New imports: `Body`, `Header`, `Query`, `Response` from `fastapi`, `JSONResponse` from `fastapi.responses`, `from app.platform import parts, pipeline, runs as runlog, settings` and `from app.platform.runs import RunLimit, runs`. `run_stream` replaces the queue version of #13 (the `queue` import goes away). `create_profile` and `add_intro` lose `async` and read with `cv.file.read()` and `media.file.read()`; `create_profile` should build the card with `pipeline.card_for(p)[0]`.

```python
SSE_HEADERS = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}      # exactly as today: a test compares the first one


def bootstrap() -> None:
    parts.apply_mocks()                      # MOCK_PARTS, before anything calls a part
    runlog.recover()                         # close runs that were in flight when the process died
    mode = settings.seed_mode()
    if mode == "sync":
        pipeline.seed()
    elif mode == "background":
        def work() -> None:
            try:
                pipeline.seed()
            except Exception:
                logger.exception("seed failed")
        threading.Thread(target=work, daemon=True, name="seed").start()


bootstrap()                                  # replaces the bare pipeline.seed() call


@app.get("/health")
def health():
    """Liveness. Cheap, never waits for the seed or for Claude."""
    return {"ok": True, "event": DEFAULT_EVENT.id, "people": len(store.people), "seed": pipeline.seed_state["status"],
            "mock_parts": sorted(settings.mock_parts()), "version": os.getenv("RAILWAY_GIT_COMMIT_SHA", "dev")[:7]}


@app.get("/ready")
def ready():
    """Readiness. 200 only when the seed finished, the database accepts writes and a key exists for the real parts."""
    problems = []
    if pipeline.seed_state["status"] != "done":
        problems.append(f"seed {pipeline.seed_state['status']}")
    try:
        store.db.x("INSERT OR REPLACE INTO meta(key, value) VALUES('ready_probe', datetime('now'))")
    except Exception as e:
        problems.append(f"db {type(e).__name__}")
    if len(settings.mock_parts()) < len(settings.PART_GROUPS) and not os.getenv("ANTHROPIC_API_KEY"):
        problems.append("ANTHROPIC_API_KEY missing")
    body = {"ready": not problems, "problems": problems, "seed": pipeline.seed_state, "people": len(store.people),
            "cards": len(store.cards), "db": store.db.path, "mock_parts": sorted(settings.mock_parts())}
    return JSONResponse(status_code=200 if not problems else 503, content=body)


@app.get("/profiles/{pid}/card")
def card(pid: str):
    """Full card for live profiles. Seeded and Nova people only expose the public part."""
    if pid not in store.cards:
        raise HTTPException(404)
    c = store.cards[pid]
    p = store.people.get(pid)
    if p is not None and p.source != "live":
        return c.model_dump(exclude={"private_goal", "dealbreakers"})
    return c


def _stream(state, last_event_id: str | None, after: int | None):
    pos = after if after is not None else int(last_event_id) if (last_event_id or "").isdigit() else 0
    if state.status != "running" and pos > 0 and pos >= len(state.events):
        return Response(status_code=204)             # tells EventSource to stop reconnecting
    return StreamingResponse(state.stream(after=pos), media_type="text/event-stream", headers={**SSE_HEADERS, "X-Run-Id": state.id})


@app.get("/profiles/{pid}/run")
def run_stream(pid: str, fresh: bool = False, after: int | None = Query(None), last_event_id: str | None = Header(None)):
    """Server-sent events: shortlist, turn, verdict, result, error, done. Joins the run in flight, replays the last finished
    run when the card has not changed, otherwise starts one. fresh=1 forces a new run."""
    if pid not in store.cards:
        raise HTTPException(404)
    try:
        state = runs.attach_or_start(pid, fresh=fresh)
    except RunLimit as e:
        raise HTTPException(429, {"code": "run_limit", "message": str(e)})
    return _stream(state, last_event_id, after)


@app.post("/profiles/{pid}/runs")
def start_run(pid: str, k: int = Body(5, embed=True), with_nova: bool | None = Body(None, embed=True),
              include: list[str] | None = Body(None, embed=True)):
    if pid not in store.cards:
        raise HTTPException(404)
    try:
        state = runs.start(pid, k=max(1, min(k, 8)), with_nova=with_nova, include=include)
    except RunLimit as e:
        raise HTTPException(429, {"code": "run_limit", "message": str(e)})
    return {"run_id": state.id, "status": state.status, "stream": f"/runs/{state.id}/stream"}


@app.get("/runs/{run_id}/stream")
def run_events(run_id: str, after: int | None = Query(None), last_event_id: str | None = Header(None)):
    state = runs.get(run_id)
    if state is None:
        raise HTTPException(404, {"code": "run_not_found"})
    return _stream(state, last_event_id, after)


@app.get("/runs/{run_id}")
def run_summary(run_id: str):
    s = runlog.summary(run_id)
    if s is None:
        raise HTTPException(404, {"code": "run_not_found"})
    return s


@app.get("/metrics")
def metrics():
    return runlog.metrics()


@app.delete("/profiles/{pid}")
def delete_profile(pid: str):
    p = store.people.get(pid)
    if p is None:
        raise HTTPException(404, {"code": "profile_not_found"})
    if p.source != "live":
        raise HTTPException(403, {"code": "seeded_profile"})
    for cid, conv in list(store.conversations.items()):
        if pid in (conv.a_id, conv.b_id):
            del store.conversations[cid]
    for iid, i in list(store.intros.items()):
        if pid in (i.from_id, i.to_id):
            del store.intros[iid]
    store.results.pop(pid, None)
    store.cards.pop(pid, None)
    del store.people[pid]
    return {"deleted": pid}
```

### A.12 `backend/scripts/smoke.sh`

```bash
#!/usr/bin/env bash
# Smoke test against a running backend. Usage: scripts/smoke.sh https://<service>.up.railway.app   (default http://localhost:8000)
# Creates one profile, runs it, checks every event type arrived, checks matches, deletes the profile. Exit code 0 = pass.
set -euo pipefail
B="${1:-http://localhost:8000}"
say() { printf '%s\n' "$*"; }
json() { python3 -c "import sys,json; d=json.load(sys.stdin); print($1)"; }

say "1. health";   curl -fsS "$B/health" | json "d['ok'], 'people', d['people'], 'seed', d.get('seed'), 'mock', d.get('mock_parts')"
say "2. ready";    curl -sS -o /dev/null -w '%{http_code}\n' "$B/ready"
say "3. profile";  PID=$(curl -fsS -X POST "$B/profiles" -F name="Smoke $(date +%H%M%S)" -F interests="find a cofounder, meet product people" \
                        -F offers="backend engineering" -F cv_text="Ten years building data platforms in Madrid." | json "d['profile_id']")
say "   $PID"
trap 'curl -sS -X DELETE "$B/profiles/$PID" >/dev/null || true' EXIT
say "4. run (streaming, up to 240 s)"
OUT=$(mktemp); T0=$(date +%s)
curl -fsSN --max-time 240 "$B/profiles/$PID/run?fresh=1" | tee "$OUT" | grep --line-buffered '^event:' | sed 's/^/   /' || true
say "   took $(( $(date +%s) - T0 )) s"
for ev in shortlist turn verdict result done; do
  grep -q "^event: $ev" "$OUT" || { say "FAIL: no '$ev' event"; exit 1; }
done
if grep -q '"fatal": true' "$OUT"; then say "FAIL: fatal error in the stream"; exit 1; fi
say "   non-fatal errors: $(grep -c '^event: error' "$OUT" || true)"
say "5. matches";  curl -fsS "$B/profiles/$PID/matches" | json "len(d), 'results,', sum(m['is_match'] for m in d), 'matches, sources', sorted({m.get('other', {}).get('source', '?') for m in d})"
RUN=$(grep -m1 -o 'run_[0-9a-f]\{12\}' "$OUT" || true)
if [ -n "$RUN" ]; then say "6. run log"; curl -fsS "$B/runs/$RUN" | json "d['status'], d['duration_ms'], 'ms,', d['conversations'], 'conversations,', d['input_tokens'], 'in,', d['output_tokens'], 'out, cache hits', d['cache_hits']"; fi
say "PASS"
```

### A.13 `backend/integration/test_parts_live.py`

```python
"""Conformance of the REAL parts with what the platform relies on. Needs ANTHROPIC_API_KEY (and Nova access for the last one).
Lives outside tests/ so CI never collects it. Run one part at a time during integration:
  cd backend && pytest integration/test_parts_live.py -k people   (or cards, converse, shortlist, judge, nova)
These call the part modules directly, so MOCK_PARTS does not affect them."""
import pytest

from app import agents, matching, people
from app.contracts import DEFAULT_EVENT, AgentCard, Conversation, Person, Verdict



@pytest.fixture(scope="module")
def attendees() -> list[Person]:
    return people.load_event_attendees(DEFAULT_EVENT.id)


@pytest.fixture(scope="module")
def cards(attendees) -> list[AgentCard]:
    return [agents.build_card(p) for p in attendees[:3]]


def test_people_seed(attendees):
    ids = [p.id for p in attendees]
    assert len(ids) == len(set(ids)) and len(ids) >= 3, "ids must be unique"
    assert all(p.source == "dataset" and p.display_name and p.id for p in attendees)
    assert people.load_event_attendees(DEFAULT_EVENT.id) == attendees, "same input must give the same people, or every restart rebuilds all cards"


def test_cards(attendees, cards):
    for p, c in zip(attendees, cards):
        assert isinstance(c, AgentCard) and c.person_id == p.id and c.summary and isinstance(c.wants, list)


def test_converse_streams_every_turn_and_can_be_cancelled(cards):
    a, b = cards[0], cards[1]
    seen = []
    conv = agents.converse(a, b, max_turns=4, on_turn=seen.append)
    assert isinstance(conv, Conversation) and (conv.a_id, conv.b_id) == (a.person_id, b.person_id)
    assert 1 <= len(conv.turns) <= 4 and seen == conv.turns, "on_turn must be called once per turn, in order"
    assert {t.speaker for t in conv.turns} <= {a.person_id, b.person_id}
    assert conv.model, "set Conversation.model"

    class Stop(Exception):
        pass

    def stop(_):
        raise Stop()

    with pytest.raises(Stop):                       # the platform cancels a late conversation by raising inside on_turn
        agents.converse(a, b, max_turns=4, on_turn=stop)


def test_shortlist(cards):
    me, pool = cards[0], cards[1:]
    got = matching.shortlist(me, pool, k=1)
    assert len(got) <= 1 and all(c.person_id in {p.person_id for p in pool} and c.why for c in got)


def test_judge(cards):
    a, b = cards[0], cards[1]
    conv = agents.converse(a, b, max_turns=4)
    v = matching.judge(conv, a, b)
    assert isinstance(v, Verdict) and (v.a_id, v.b_id) == (a.person_id, b.person_id)
    r = matching.decide(v, conv.id)
    assert r.conversation_id == conv.id and 0 <= r.score <= 100


def test_nova():
    got = people.search_nova("senior product people in Madrid fintech", limit=2)
    assert got, "no Nova profiles came back"
    assert all(p.source == "nova" and p.id and p.display_name for p in got)
    assert not {p.id for p in got} & {p.id for p in people.load_event_attendees(DEFAULT_EVENT.id)}, "Nova ids must not collide with dataset ids"
    again = people.search_nova("senior product people in Madrid fintech", limit=2)
    assert {p.id for p in again} == {p.id for p in got}, "ids must be stable between calls, or the pool grows on every run"
```
