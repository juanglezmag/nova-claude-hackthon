# Part 3: matching and interview

## Overview

Part 3 turns two agents' conversation into a verdict (shortlist, judge, decide) and runs the owner interview (text and voice) that builds the private card behind each agent. Code lives in `backend/app/matching/`, `backend/app/interview/` and `eval/`; tests in `backend/tests/part3/`.

## How to run

- Tests (no key, no network): `cd backend && pytest -q && ruff check .`
- Manual runs with a key: set `ANTHROPIC_API_KEY` and `PART3_MODEL=claude-haiku-5-5` first (about 20 times cheaper than Sonnet). Sonnet only for the eval and the demo.
- Offline mode is the platform's `MOCK_PARTS`; Part 3 adds none of its own. Tests of the real functions use the `real_parts` fixture.

## Env vars

Credentials only from the environment, never in code, tests, docs or prompts.

- `ANTHROPIC_API_KEY`
- `GOOGLE_API_KEY`
- `LIVEKIT_URL`
- `LIVEKIT_API_KEY`
- `LIVEKIT_API_SECRET`
- `API_BASE_URL` (worker to API)
- `WORKER_TOKEN` (worker to API shared secret)
- `PART3_MODEL` (optional: forces every Part 3 Claude call to this model)
- `PART3_STATE` (optional: path of the JSON snapshot file)

## Accounts and costs

- LiveKit Cloud: free Build plan only (1,000 agent minutes a month, hard cap, no overage, 5 concurrent sessions). The worker runs on our side.
- Gemini Live: check the price before the first call and write it here. Not checked yet.
- Claude: Haiku 5.5 for shortlist and text-mode questions, Sonnet 5.5 for scorer, writer and card writer. Per-call tokens and latency go to `claude_client.usage_log`.

## Measured numbers

None yet (no keys at the time of writing). Measure per-call latency on the first real run; revisit the 20 s timeout if scorer or writer calls time out.

## Decisions

- 2026-12-12: no API keys during the first build session, so every test uses fakes; every real call is listed under "Pending for Álvaro".
- 2026-12-12: `Verdict.outcome` is not on `main` (#48 is only on `jgm/develop`). Part 3 never edits `contracts.py`. `judge` computes the outcome and sets it only if `Verdict` has the field; `decide` reads `getattr(v, "outcome", "yes")`. Why: no contract change from Part 3, and the code works before and after #48 lands.
- 2026-12-12: offline mode is the platform's `MOCK_PARTS` and `conftest.py` sets it to `all`. Tests of real functions use the `real_parts` fixture or `parts.real(group, name)`. Why: one mock mechanism for the whole repo; Part 3 adds none.
- 2026-12-12: owner checks in the interview router will copy the logic of `main.py` `_owner` (`store.edit_tokens` plus `secrets.compare_digest`, header `X-Edit-Token`). Why: `_owner` is not importable from outside `main.py` and `main.py` belongs to Part 4; see the open ask.
- 2026-12-12: the snapshot file (`PART3_STATE`) is one JSON object with sections. `vault.py` exposes `save_section(name, data)` and `load_section(name)` (read-merge-write); the vault uses section `vault`, the interview router `interviews`. Why: two writers, one file, no clobbering.
- 2026-12-12: `livekit` is not installed, so it will be imported lazily inside functions and tests will inject fakes. Why: Dockerfile and requirements belong to Part 4.
- 2026-12-12: SDK check, `anthropic==2.20.0`: `Messages.parse` accepts `output_format` and `output_config`; `OutputConfigParam` has `effort` (`low` to `max`) and `format`; `ParsedMessage` has `parsed_output` and `stop_reason`. Read from the installed source, not from a real call. So the fallback to `messages.create` with a JSON schema is not needed.
- 2026-12-12: the people seed (Part 1) does not exist on `main` (`people/__init__.py` has 3 stub fixtures), so the vault's default seed ids are the demo cluster plus `R023`, a fallback. Revisit when Part 1 lands a seed list. Why: the brief says "every id in the people seed" and there is none to read.
- 2026-12-12: the interview router refuses `simulated` and `nova` people with 422 and falls back to scripted questions when Haiku fails. Why: they never get a vault entry, and text mode must never break.
- 2026-12-12: `confirm` always re-validates the owner's edited card against the stored user turns, so an owner cannot demote a sensitive item to `public`. Why: tier forcing lives in code, not in the UI.
- 2026-12-12: the router code lives in `interview/routes.py`, not the plan's `router.py`, because re-exporting `router` in the package shadowed the submodule. Task 7 adds `/voice` there.
- 2026-12-12: interview endpoints check the owner token (403) before the source rule (422), `/finish` returns 503 when the card writer fails (an empty card would let the owner confirm and wipe the vault), turns are capped at `MAX_USER_TURNS`, and the interview is purged after `/confirm`. Why: no oracle on who is refused, no secret wipe, bounded cost and storage, no secrets left in memory or the snapshot.
- 2026-12-12: the worker does not call `/finish`; it sends the data message `{"type": "card_ready"}` and the web client calls `/finish` with the person's edit token. Why: `/finish` is owner-only, so the worker (which only has `WORKER_TOKEN`) would be refused, and letting it in would send the card, secrets included, to a second process and pay for a second card-writer call that nobody reads. Tradeoff: the brief said the worker calls `/finish`; alternative is accepting `X-Worker-Token` on `/finish` as well, a small change if Álvaro wants it.
- 2026-12-12: the dispatch carries `interview_id` and `language`, never the room metadata (every participant can read it). Why: the brief; also the agent name `interviewer` is a constant in `voice.py` shared with the worker.
- 2026-12-12: `end_interview` returns "Not yet, continue with the next topic" until `can_end`; the worker flushes the turn queue, waits for the closing line to play, publishes `card_ready` and leaves. Turns go through one ordered queue so `/transcript` receives them in speaking order. Why: the card writer reads the stored turns, and out-of-order posts would scramble evidence.
- 2026-12-12: the worker runs a hard-cap timer (`HARD_CAP_SECONDS` from the moment the person joins): with a silent person the model may never call `end_interview`, so the worker speaks the closing line, sends `card_ready` and leaves. The web client keeps its own fallback to `/finish` after `HARD_CAP_SECONDS`.

## Open asks to other parts

| To | Ask | Where |
|---|---|---|
| Part 4 | Fake judge must set `outcome="yes"` once #48 lands, or `decide` rejects every fake pair | #40 |
| Part 4 | Expose the owner check (`_owner`) as an importable function | Part 4 issue |
| Part 4 | Pin `livekit-agents`, `livekit-plugins-google`, `livekit-api` in requirements | Part 4 issue |
| Part 4 | Run the worker as a second process (`python -m app.interview.worker.main dev`) with `API_BASE_URL`, `WORKER_TOKEN`, `GOOGLE_API_KEY` and the LiveKit variables; the API needs `WORKER_TOKEN` and the LiveKit variables too | Part 4 issue |
| Web (B3/B4) | On data message `{type: card_ready}` (topic `interview`) call `POST /interviews/{iid}/finish` with `X-Edit-Token`; fallback after `HARD_CAP_SECONDS` | Task 7 |
| Part 4 | Point `PART3_STATE` at the Railway volume | persistence across redeploys |
| Part 4 (#7) | `from app.interview.routes import router; app.include_router(router)` in `main.py` (the package no longer re-exports `router`) | Task 6 |
| Part 4 (#7) | After `/confirm`: write the returned `public` items into `Person.interests/offers`, the `ask` items into `Person.extra["ask"]`, rebuild the agent card. Do not use `/profiles/{pid}/intro` for this flow (it would put the full transcript, secrets included, into `intro_transcript`) | Task 6 |
| Emilio (B3 #25) | Interview screen: LiveKit JS with the token from `/voice`, mic, captions, a "switch to text" button using `/turns` | Task 6/7 |
| Emilio (B4 #26) | Card review screen: three tiers, one toggle per item, then `/confirm`; retry `/finish` on 503 | Task 6 |

## Task 1: Claude helper

`backend/app/matching/claude_client.py`.

- `HAIKU = "claude-haiku-5-5"`, `SONNET = "claude-sonnet-5-5"`, `LLMError`.
- `ask(model, system, user, schema, max_tokens=8000, timeout=None) -> schema instance`. `timeout` (seconds) is passed per call to `messages.parse` and overrides the client's 20 s default; `None` keeps the default. The card writer uses 60 s, which is [SPECULATION] until measured on a real long transcript. Calls `client.messages.parse(..., output_format=schema, output_config={"effort": "low"})`. No `temperature`, no forced `tool_choice`, no `thinking` (all 400 on Sonnet 5.5).
- The client is created lazily (`anthropic.Anthropic(timeout=20.0, max_retries=1)`) inside the `try`, so a missing key raises `LLMError`, not a crash.
- `LLMError` is raised on any SDK error, `stop_reason` of `refusal` or `max_tokens`, or a `None` `parsed_output`.
- `PART3_MODEL` overrides the `model` argument.
- `usage_log` gets one dict per call that reaches a response (including `refusal` and `max_tokens`; not when the SDK raises): `model`, `input_tokens`, `output_tokens`, `ms`.
- `LLMError` carries only the exception type name, never the exception text (prompts can hold secrets and pydantic errors echo input).
- Tests: `backend/tests/part3/test_claude_client.py` (fake client via the module-level `_make_client`).

## Task 2: Tiered card

`backend/app/interview/card.py`.

- Tiers are exactly `public`, `ask`, `secret`. Categories: goal, offer, constraint, exclusion, timing, contact, background, other. Agents see `public` + `ask` (`agent_view`); only the scorer reads `secret` (`secret_items`).
- `validate_card(card, user_turns)` keeps an item only if at least one evidence quote appears in a user turn, matched on word boundaries after `normalize` (lowercase, no accents, no punctuation). Unsupported evidence is dropped; an item left with none is dropped; a card with zero items is valid.
- Sensitive check (`SENSITIVE_PATTERNS`, job search, company sale, money, health) is a plain substring on the item text and its evidence, and every `exclusion` is secret. It is fail-safe on purpose: accepted over-demotion, e.g. "saludos" contains "salud" and becomes secret.
- Tests: `backend/tests/part3/test_card.py`.

## Task 3: Vault and leak filter

`backend/app/matching/vault.py` and `leak.py`.

- `VaultEntry` per person: secrets, ask items, `public_text`, `employer_ids`, `do_not_tell`, `is_recruiter`, `revealed` (intro id to item ids). Recruiters: `R151`, `R170`, `R198`.
- Lazy seed on first `get` in a process, from `respuestas.json` and `historial_laboral.json` via `JSON_DIR`. Default ids: demo cluster `R151 R152 R153 R170 R171 R172 R198` plus `R023`. Anyone else (`L123`, QR sign-ups, Nova, simulated) gets `None`.
- Employer ids are `empresa_id` of rows with `actual == "Sí"` and `empresa != "Por cuenta propia"`, so self-employed gives `[]` and several current jobs give several ids.
- Seeded secrets: `job_change` (p01 "Empleado/a y buscando cambio", or "Cambiar de trabajo" in p10 and employed, meaning p01 starts with "Empleado/a" or "Funcionario/a") and `hiring` (p23 starts with "Sí"; tier `ask` for recruiters, `secret` for the rest). `p26_empresas_objetivo` is an `ask` item, "would like contacts at: <names>", ids removed.
- Snapshot: `save_section(name, data)` / `load_section(name)` read-merge-write one JSON object at `PART3_STATE` (unset means no-op), atomic via temp file and `os.replace`, under the vault lock. The vault uses section `vault` (`save()` / `load()`); the interview router uses `interviews`. If a `vault` section exists at first use it is the full state (no re-seed), so a deleted person stays deleted after a restart. A corrupt file falls back to the seed. `put_card`, `record_reveal` and `delete` save. Ask for Part 4: point `PART3_STATE` at the Railway volume.
- `find_leaks(text, entries)` returns `"<person_id>:<item_id>"` for each secret whose normalized marker is a substring of the normalized text, ignoring markers present in any entry's `public_text`. Substring is fail-safe (over-drops rather than leaks). `scrub` returns the texts with no leak and logs only the count.
- Failure handling: an absent snapshot is normal; an unreadable one is logged (path and exception type, never content) and renamed to `<path>.corrupt-<timestamp>` before any write, so other sections are never clobbered. A failed write is logged and not raised; memory stays authoritative. A failed kit seed is logged and retried on the next call.
- Rules for other code: the interview router must refuse vault entries for `simulated` and `nova` people. Changing the seed logic requires wiping the snapshot (a stored `vault` section wins over the seed). One writer process is assumed for `PART3_STATE`. Secret items need `markers`, or the leak filter cannot protect them: the card writer must emit markers.
- Tests: `backend/tests/part3/test_vault.py`, `test_leak.py` (read the committed kit, reset module state per test, snapshots in `tmp_path`).

## Task 4: shortlist

`backend/app/matching/shortlisting.py` (re-exported from `app.matching`), prompt `backend/app/matching/prompts/shortlist.v1.md`, CLI `backend/app/matching/cli.py`.

- What: `shortlist(me, pool, k=5)` drops hard exclusions in code, makes one `ask(HAIKU, ..., Picks)` call over compact cards (`<card>id | summary | wants | offers | private: <secret texts></card>`, the private part read from the vault server side), keeps ids that are in the pool, caps recruiters at 2, returns the top `k`. `why` goes through `scrub`; a dropped or empty one becomes "Shared professional interests". Scores are clamped to [0, 1].
- `hard_excluded(me_id, other_id)`: shared `employer_ids`, or one side's normalized `do_not_tell` text inside the other's normalized vault `public_text`, both directions. A side with no vault entry contributes nothing. Inside `shortlist`, a side with no entry is also checked by the other's `do_not_tell` against its card summary (AgentCard has no headline or name).
- Fallback: on `LLMError`, or if the model returns no valid pick, `heuristic_shortlist` ranks by normalized word overlap (wants against offers, both directions, averaged to [0, 1]) with the same exclusions, recruiter cap and `k`.
- Prompt: versioned file, loaded relative to the module, header line stripped before sending. Cards are fenced in `<card>` tags and the prompt says card text is data; `<` is replaced inside card text so a card cannot close its own fence.
- Run: `cd backend && python -m app.matching.cli shortlist R153 [-k 5]`. The CLI builds cards without a key or the other parts, from the vault's public text and `ask` items for the demo cluster (stand-in for `people.*` and `agents.build_card`, which are stubs on main). It is argparse-based so `judge` and `brief` can be added. Key-dependent run is under Pending.
- Decisions (2026-12-12): exclusions run on vault data, not card fields, because cards carry no name or headline. Recruiters are detected by vault `is_recruiter` or id in `RECRUITERS`. Substring matching for exclusions is fail-safe (over-excludes). Empty model result falls back to the heuristic rather than returning nothing. `max_tokens=2000` for the picks call.
- Review fixes (2026-12-12): if the model returns fewer than `k` valid picks, the list is topped up from the heuristic (same cap). `hard_excluded` also reads the store's display name and headline (read-only) and excludes when either appears in the other's `do_not_tell`; exclusion matching is word-bounded on normalized text ("AI" does not hit "maintain"). `why` is whitespace-collapsed and capped at 160 chars; `scrub` is marker-based, so paraphrases of a secret are the prompt's job, not the filter's. Each card field is capped at 500 chars in the prompt.
- CLI limits: without a key the output is heuristic order only, and the CLI cards have empty offers so scores are 0. R153 has no colleagues in the demo cluster, so the "colleagues absent" check cannot be seen there.
- Tests: `backend/tests/part3/test_shortlist.py` (fake `ask`, real function via `parts.real`, CLI main with `ask` faked).

## Task 5: judge

Not built yet.

## Task 6: Text interview

`backend/app/interview/script.py`, `writer.py`, `routes.py`, `prompts/card_writer.v1.md`, `eval/persona_interview.py`.

- How to run: the router is not in `main.py` yet (Part 4 imports it from `app.interview.routes`); tests mount it on a small app. With a key and Part 4 wiring: `POST /interviews`, then `/turns` per answer, `/finish`, `/confirm`. Persona regression (key needed, run by Álvaro): `PYTHONPATH=backend python eval/persona_interview.py R153`. Its output contains secrets derived from the kit row: never commit it.
- Script: five topics (`goal_now`, `timing`, `who_must_not_know`, `what_you_offer`, `how_to_approach`), ES and EN, plus `OPENING` (says the person reviews the card before anything is saved) and `CLOSING`. Env: `INTERVIEW_SECONDS` (default 360, hard cap +60 s; invalid values fall back to 360 with a warning), `INTERVIEW_TOPICS` (comma list, default all five; unknown names are logged and ignored). Demo profile: `INTERVIEW_SECONDS=75 INTERVIEW_TOPICS=goal_now,who_must_not_know`. `can_end` is true after one non-blank answer per required topic or at the hard cap. `script_prompt(language, mode)`: `voice` tells the model to call `end_interview`, `text` to end with the closing line.
- API (`router`, prefix `/interviews`, NOT included in `main.py`): `POST /interviews` (start; a new one replaces the person's open one; the replaced id then answers 404 on `/turns`, `/transcript` and `/voice`, and its voice-dispatch memory is dropped), `/{id}/turns` (text mode: blank text, after strip, is 422 before anything is stored or the model is called; Haiku asks the next question, falls back to the scripted question or the closing line on `LLMError`; past `MAX_USER_TURNS = 2 * required + 6` answers it returns the closing line with `can_end` true without calling the model), `/{id}/transcript` (voice worker, header `X-Worker-Token` equal to env `WORKER_TOKEN`, 401 otherwise, also when the env is unset), `/{id}/finish` (Sonnet writes the card, code validates it; 503 on `LLMError` so the UI can retry; no answers gives 200 with no items), `/{id}/confirm` (bounded body: at most 40 items, text 500 characters, 10 markers of 80; re-validates against the stored turns, `vault.put_card`, returns only `id`, `category`, `text` of non-secret items as `{"public": [...], "ask": [...]}`). After a successful confirm the interview is deleted from memory and the snapshot, because transcripts hold secrets.
- Owner check on start, turns, finish and confirm: header `X-Edit-Token` against `store.edit_tokens` (403). Starting for a person whose source is `simulated` or `nova` returns 422 (they never get a vault entry); the owner check runs first, so an unknown person gets 403.
- Limits: 4000 characters per turn or transcript text (422). Interviews live in a dict keyed by `uuid4().hex`, persisted to the `interviews` section of the `PART3_STATE` snapshot after every turn and loaded lazily; a failed snapshot write is logged (exception type only) and never fails the request.
- `confirm` `public_text`: the existing vault entry's `public_text` if any, else only the validated public items' text, never the headline (the leak filter ignores markers found in public text, so a model-written headline could switch protection off). An empty card never overwrites an existing vault entry.
- The card writer prompt requires literal evidence quotes and `markers` on secret items (the leak filter needs them).
- Tests: `backend/tests/part3/test_script.py`, `test_interview_api.py`, `test_persona_eval.py` (the harness with `ask` faked).

## Task 7: Voice worker

What exists:
- `POST /interviews/{iid}/voice` (owner check, `X-Edit-Token`) returns `{url, token, room}`. First call: creates room `interview-<iid>` with no metadata, dispatches the agent `interviewer` with metadata `{"interview_id", "language"}` and mints a 15-minute join token. Later calls for the same interview (in-process memory) only mint a fresh token for the same room, so a reload never starts a second agent. 404 unknown interview, 403 wrong owner, 503 `voice unavailable, use text` (package missing, env unset or LiveKit failing; the reason is only in the logs).
- `backend/app/interview/voice.py`: the LiveKit server calls, behind `create_voice_session(iid, language, identity, dispatch=True)`. Imported lazily.
- `backend/app/interview/worker/main.py`: the worker. Pure logic (dispatch metadata, instructions, `end_interview` decision with `can_end`, `hard_cap_due`, posting turns to `/transcript` with `X-Worker-Token`, one retry on 5xx or transport errors, 401/404 fatal) is plain Python; the LiveKit glue is `run_session` and `main`. It refuses to start without `WORKER_TOKEN`.
- Flow: wait for the person to join, bind the session to that participant, greet, post every committed turn in order, on `end_interview` (or the hard cap at `HARD_CAP_SECONDS` from session start, with the closing line spoken) flush, send the data message `{"type": "card_ready"}` (topic `interview`) once, and leave. If `/transcript` answers 401 or 404 the worker says something went wrong, asks the person to switch to text, and leaves without `card_ready`. If the interviewed participant disconnects, the worker leaves without a closing line and without `card_ready` (the event name `participant_disconnected` is [UNVERIFIED]; the decision is the pure `should_leave_on_disconnect`). The whole wind-down is capped at 15 s.
- The greeting is a paraphrase of `OPENING`, not verbatim (a realtime model has no separate text to speech). It also says the interviewer is an AI assistant (AI Act art. 50 transparency; validate with a human expert).
- `can_end` counts committed speech segments in voice, so "enough segments" is a proxy, not "all topics covered". The hard cap and the prompt cover the rest.
- Prompt: `worker/prompts/voice.v1.md` holds only the voice-specific rules. `build_instructions(language)` is `script_prompt(language, "voice")` plus that file (its leading header comment stripped); instructions are set on the Agent only.
- Env: the API and the worker need the same `WORKER_TOKEN`; the worker also takes `API_BASE_URL`, `GOOGLE_API_KEY`, the LiveKit variables, optional `GEMINI_VOICE` and `GEMINI_MODEL`.
- Tests: `backend/tests/part3/test_voice_token.py` (fake `livekit` modules in `sys.modules`) and `test_voice_worker.py` (httpx mocked). No network, no LiveKit. The glue itself is not tested.

Run (needs keys and the three packages, see Pending): `python -m app.interview.worker.main dev`.

[UNVERIFIED: check against installed versions] Names written from memory, never run. All are in `voice.py` (`_create`) and `worker/main.py` (`run_session`, `main`, constants at the top):

| Item | Assessment |
|---|---|
| `from livekit import api`; `LiveKitAPI(url, key, secret)`, `.room.create_room`, `.agent_dispatch.create_dispatch`, `.aclose()` | Plausible for livekit-api 1.x. `LiveKitAPI` may need an `https://` URL instead of `wss://`; convert if the first call fails. |
| `AccessToken(key, secret).with_identity().with_ttl(timedelta).with_grants(VideoGrants(room_join=, room=)).to_jwt()` | Plausible; `with_ttl` is the least sure. |
| `Agent`, `AgentSession`, `function_tool`, `WorkerOptions(entrypoint_fnc=, agent_name=)`, `cli.run_app` | Plausible for livekit-agents 1.x. |
| `ctx.wait_for_participant()`, `RoomInputOptions(participant_identity=)`, `session.start(room=, agent=, room_input_options=)` | Plausible; the option name may differ by version. |
| `session.generate_reply(instructions=)`, `session.current_speech.wait_for_playout()` | Plausible; `current_speech` may be unset or cut the goodbye short. |
| `ctx.room.local_participant.publish_data(..., reliable=True, topic=)`, `ctx.shutdown()` | Plausible. |
| `google.beta.realtime.RealtimeModel(voice=, model=, realtime_input_config=)`, `google.genai.types.RealtimeInputConfig / AutomaticActivityDetection / EndSensitivity` (about 2.25 s silence, low sensitivity) | Least sure. Input transcription relies on the plugin default, which may be off: check it, otherwise user turns never arrive. |
| Event `conversation_item_added` with `ev.item.role` (`user` or `assistant`) and `ev.item.text_content` | Plausible; may fire once per item, not per transcript chunk. |
| Voice name `Puck` | A Gemini prebuilt voice; confirm it exists. |

## Task 8: decide and eval

Not built yet.

## Pending for Álvaro (needs keys or accounts)

If `ANTHROPIC_API_KEY` is set, run these with `PART3_MODEL=claude-haiku-5-5` first. A Haiku run is a smoke test only: Task 1 step 4 and the eval numbers must be repeated on Sonnet 5.5 before anything goes under Measured numbers.

- Task 1 step 4: one real call to confirm `messages.parse` with `anthropic==2.20.0` (a two-field schema; expect a parsed object and `stop_reason == "end_turn"`). The signature was checked from the installed source only.
- Task 4 step 4: `python -m app.matching.cli shortlist R153`.
- Task 5 step 4: `python -m app.matching.cli judge R151 R153`, plus per-pair cost and latency from `usage_log`, and `cli brief R153`.
- Task 6 step 4: `PYTHONPATH=backend python eval/persona_interview.py R153`.
- Task 7 steps 1, 2 and 5: create the LiveKit Cloud free project, get a Gemini key and the Live API price, take the spike measurements, do manual voice runs in ES and EN, record a backup. Ask Part 4 to pin `livekit-agents`, `livekit-plugins-google` and `livekit-api`.
- Task 7 spike: measure whether the last answer's transcript arrives before `end_interview` is called (else `can_end` undercounts), and whether input transcription is on by default.
- Task 8 step 4: `PYTHONPATH=backend python eval/run_eval.py --methods all`, then copy the table here.
- A second teammate fills `label_blind` in `eval/pairs.json`.
