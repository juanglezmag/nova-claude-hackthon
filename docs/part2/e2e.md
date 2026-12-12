# Part 2 · end-to-end test in the pipeline (#16)

## What exists

`backend/tests/test_agents_pipeline_e2e.py`: Part 2's real `build_card` and `converse` running inside the platform pipeline, offline. `parts.apply_mocks("people,nova,shortlist,judge,interview")` (and the same `MOCK_PARTS` env), four fake people with distinctive private goals, the real `pipeline.seed()`, and a fake Anthropic client put in place of `app.agents.conversation.make_client`. Every test puts the mocks back with `parts.apply_mocks("all")`. About 2 s in all.

| Test | Checks |
|---|---|
| `test_real_converse_streams_turns_in_order_and_ends_with_done` | through `RunManager.start` (what `POST /profiles/{pid}/run` does): `shortlist` first, then per candidate the 6 turns in order with `with`, `speaker`, `text`, then one `result`, `done` last; the turn where the fake tries to say its private goal arrives as the neutral line; no private goal or dealbreaker in the prompts sent, the RunEvents, the saved `run_events` and `run_stages`, the run summary, stored Conversations and results, or any log record |
| `test_client_failing_every_call_...` (2) | an API error on every call, and the real `make_client` with an empty key: one `converse failed` error per candidate, no turns, `done` with `errors = 3` |
| `test_converse_deadline_...` (2) | `PART2_CONVERSE_TIMEOUT_S=10` and a virtual clock: 2 s per call gives a partial 2-turn conversation that is judged; 11 s per call (past the whole limit) leaves 1 turn, a per-candidate error |
| `test_hung_client_is_cut_by_part_timeout_and_then_stops` | a client that really sleeps past `PART_TIMEOUT_S`: `done` arrives before the call returns, then the stale conversation makes no new call |
| `test_abandoned_run_stops_converse_calling_the_client` | `RUN_TIMEOUT_S` passes mid-conversation: errors, `done`, and `on_turn` raising stops each converse at its next turn |
| `test_cancel_event_stops_converse_calling_the_client` | **xfail**: see below |

## Run it

```bash
cd backend
.venv/bin/pytest -q tests/test_agents_pipeline_e2e.py -rx
```

## Decisions

- No hook was added to `conversation.py`: `make_client` is already a module-level function and `_clock` is already replaceable, so the tests monkeypatch those two.
- The `build_card` on this branch is still the stub and sets no `private_goal`, so the fixture adds each person's goal (and a dealbreaker) to the seeded card when it is empty. The goal is also in `extra.p09_reto_profesional`, which A1's offline card reads, so the test keeps working when A1 lands.

## Found: the `cancel` Event does not stop converse (Part 4)

In `pipeline.run`, `on_turn` raises `ConversationCancelled` only when the run was abandoned or the candidate went stale. When `cancel` is set it only skips the emit, so converse keeps calling Claude until the conversation ends (12 calls instead of at most 6 in the test). Nothing passes `cancel` today (`main.py` does not), so it costs nothing yet. The fix belongs to Part 4: in `on_turn`, also raise when `cancelled()`. The xfail test turns into a pass when that lands.
