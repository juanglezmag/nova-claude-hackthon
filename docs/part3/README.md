# Part 3: matching and interview

## Overview

Part 3 turns two agents' conversation into a verdict (shortlist, judge, decide) and runs the owner interview (text and voice) that builds the private card behind each agent. Code lives in `backend/app/matching/`, `backend/app/interview/` and `eval/`; tests in `backend/tests/part3/`.

## Night summary (2026-12-12)

Built overnight by agents from `docs/superpowers/plans/2026-12-11-part3-mediator-and-interview.md`. Each task had two reviewers (plan compliance and code quality), fixes and a re-review. The whole branch then got a final review, one fix wave and a re-review. Tests use fakes only, because there were no API keys.

**Done**

| Task | What | PR | State |
|---|---|---|---|
| 1-3 (A3) | Claude helper, tiered card, vault, leak filter | #79 | merged |
| 4 (A4) | shortlist with hard exclusions and heuristic fallback | #86 | merged |
| 5 (A3) | two-call mediator judge (secrets in, numbers out), debrief to the scorer only | #89 | merged |
| 8 (A7) | `decide` on outcome, four-method eval, final-review fixes for matching | #101 | merged |
| 6 (C4) | text interview API and card writer | #90 | open, base `main`: review #115 asked for the hashed edit token (`app.platform.auth.is_owner`, fixed in 70b263a); waiting for re-review and merge |
| 7 (C4) | live voice interview, LiveKit + Gemini Live worker, final-review fixes for the interview | #99 | open, stacked on #90 (base `c4-voice-intro`): merges after #90; voice never run against a real LiveKit room |

Still to merge: #90 (base `main`), then #99 (stacked on #90; GitHub retargets it to `main` once #90 merges). #106 (Part 4: mounts the router, `/confirm` writes the card into the profile) goes after #90.

**Decisions taken overnight that you should check**

- `decide` rejects on `outcome` only when the verdict sets it explicitly (`"outcome" in v.model_fields_set`). #48 made the default `"no"`, and the team's `tests/test_contract.py::test_decide_rule` expects a verdict without `outcome` to match. Our judge always sets it.
- `Conversation.debrief` (#78) reaches the scorer only, never the writer, because a `concern` can be about the other person.
- The writer sees the other person's `ask` items only when that person said them in their own turns.
- Interview exclusions keep their markers in the vault, and the shortlist checks them on word boundaries.
- Confirming an interview card keeps secrets seeded from the kit.
- The voice greeting says it is an AI assistant (AI Act art. 50 transparency). Validate this with a human expert.

**Open asks filed**: #102 (Part 4: router, `/confirm` wiring, owner check, LiveKit deps, worker process, `PART3_STATE`, reveal endpoint, verdict allowlist), #103 (web: interview and card review screens), #111 (Part 1: fill `AgentCard.ask`, keep private goals out of `wants`). #88 already covers `debrief` on `GET /conversations`.

**Missing and why**

- No real call has been made yet: there was no `ANTHROPIC_API_KEY`, Gemini key or LiveKit account. Every step that needs one is in "Pending for Álvaro" below. That includes the eval numbers and the per-pair cost.
- The LiveKit and Google names in the voice worker are unverified. The list to check on the first run is in the Task 7 section.
- `label_blind` in `eval/pairs.json` is empty: a second teammate has to fill it.
- Not posted on the team board #47: the drafts are in `docs/part3/board-drafts.md`. The night log #69 has the `[done]` lines.
- Parked minor items, not blocking:
  - On a non-empty confirm, seeded `ask` items are replaced.
  - Secrets from an earlier interview are never pruned. They are seen by the scorer only.
  - `usage_log` is unbounded.
  - Snapshot writes are not fsynced.
  - The voice goodbye may be cut short (unverified).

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
- `PART3_SCORE_PROMPT` (optional: `v3`, the default, or `v2`; picks the scorer prompt, see "Scorer prompt v3")

## Accounts and costs

- LiveKit Cloud: free Build plan only (1,000 agent minutes a month, hard cap, no overage, 5 concurrent sessions). The worker runs on our side.
- Gemini Live: check the price before the first call and write it here. Not checked yet.
- Claude: Haiku 5.5 for shortlist and text-mode questions, Sonnet 5.5 for scorer, writer and card writer. Per-call tokens and latency go to `claude_client.usage_log`.

## Measured numbers

None yet (no keys at the time of writing). Measure per-call latency on the first real run; revisit the 20 s timeout if scorer or writer calls time out.

## Decisions

- 2026-12-12: no API keys during the first build session, so every test uses fakes; every real call is listed under "Pending for Álvaro".
- 2026-12-12: (superseded by the C1 line below) before #48 landed, `judge` set `outcome` only if `Verdict` had the field and `decide` read it through `getattr`. Why at the time: no contract change from Part 3.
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
- 2026-12-12: if the scorer fails (`LLMError`) the verdict is the conservative one (zeros, outcome `no`). If only the writer fails after a positive score, the score is kept, `reasons` and `evidence` are empty and `first_question` is the default. Why: a real score is more useful to `decide` than a zeroed pair, and empty text cannot leak.
- 2026-12-12: when `outcome == "no"` the writer is skipped and `first_question` is empty; when the outcome is positive but there is no public topic, `reasons` is empty and the default question is used.
- 2026-12-12: the thresholds are named constants (`MATCH_THRESHOLD`, `MIN_SIDE_VALUE`) frozen before the eval scores anything. Why: tuning a threshold on the pairs it is scored on would inflate the result.
- 2026-12-12 (#154): changed after measuring to `MATCH_THRESHOLD = 60`, `MIN_SIDE_VALUE = 2`, with scorer v3 as the default. The rule was tuned on what the #154 run and the hand-labelled gold showed, so any table on those pairs overstates it: say so whenever one is shown.
- 2026-12-12, known limits (parked): on a non-empty interview confirm, `put_card` replaces the seeded `ask` items (`target_companies`, and `hiring` for recruiters) with the card's; secrets from an earlier interview are never pruned, since `put_card` keeps every old secret id the new card lacks. Why parked: those secrets reach the scorer only, so they skew a score but never leak.
- 2026-12-12: hard negatives are same-`area` pairs with no private fit: no `p11`/`p22` word overlap (6-letter stems), no quiet job change facing a hiring side, no target company that is the other's current employer (read from the vault seeded from the kit); random negatives are a seeded sample of the remaining pairs; both come from `eval/make_pairs.py`, which writes ids only. Why: public repo, no kit text, and the file must be reproducible.
- 2026-12-12: the mediator methods run on an empty conversation (the scorer reads cards and private notes only), so `mediator_vault` minus `mediator_no_vault` isolates what the vault adds; `full` adds the Part 2 conversation. A failed model call counts as "no" in the eval and shows in an `errors` column.
- 2026-12-12: the empty `first_question` for outcome "no" mirrors the conservative verdict. Reasons are capped at 3 and evidence at 3 in code; the topic is scrubbed on its own, so `reasons[0]` is the topic only if it survived. With `use_vault=False` the scorer also gets no `ask` items (clean ablation for the eval). Prompt data has `<` and `>` replaced so a card or transcript cannot fake a tag.
- 2026-12-12: `Conversation.debrief` (Part 2, PR #78) goes to the scorer only and never to the writer. Why: it is each agent's private post-call opinion (`concern` can be about the other person), so it must not surface in reasons or the first question shown to the other side. Absent field is fine.
- 2026-12-12 (C1): `decide` rejects only an explicit `outcome == "no"` (`"outcome" in v.model_fields_set`); `judge`, `conservative()` and `build_verdict` always set `outcome` explicitly, and the pre-#48 value cap is gone. Why: #48 made `"no"` the default "to keep older verdicts valid", so reading the default as a rejection made `decide` reject every verdict that omits the field (the platform's fake judge, older callers). Tradeoff: a Verdict that omits `outcome` is read as "no opinion" and decided on values and dealbreakers alone; one reloaded via `model_validate(model_dump())` carries `outcome` explicitly, so a stored "no" stays a "no".

## Open asks to other parts

| To | Ask | Where |
|---|---|---|
| Part 4 | ~~Fake judge must set `outcome="yes"`~~ No longer needed: since C1 `decide` treats an omitted `outcome` as "no opinion", so the fake judge works as is | #40 |
| Part 4 | Exclude `Conversation.debrief` from `GET /conversations/{cid}`, or serve it only to its owner: it is each agent's private opinion of the other side | [#88](https://github.com/juanglezmag/nova-claude-hackthon/issues/88) |
| Part 4 | Reveal endpoint: body `revealed_item_ids`, calls `vault.record_reveal` (its `ValueError` becomes 422), plus a way to list one's own secrets via `vault.reveal_options`; owner only | Part 4 issue |
| Part 4 | `main.py:_revealed` reads `vault.revealed_items(person_id, intro_id)` (same `{id, category, text}` shape) instead of looking ids up in today's secrets | #102, PR "A3: store revealed text at reveal time" |
| Part 4 | Stream only an allowlist of `Verdict` fields to the front (not the whole model), so a future private field cannot leak by default | Part 4 issue |
| Part 1 | Build `AgentCard.ask` by copying `Person.extra["ask"]` verbatim (no LLM rewrite), and keep `p10_objetivos` goal answers such as "Cambiar de trabajo" out of the public `wants` | Part 1 issue |
| Part 4 | Expose the owner check (`_owner`) as an importable function | Part 4 issue |
| Part 4 | Pin `livekit-agents`, `livekit-plugins-google`, `livekit-api` in requirements | Part 4 issue |
| Part 4 | Run the worker as a second process (`python -m app.interview.worker.main dev`) with `API_BASE_URL`, `WORKER_TOKEN`, `GOOGLE_API_KEY` and the LiveKit variables; the API needs `WORKER_TOKEN` and the LiveKit variables too | Part 4 issue |
| Web (B3/B4) | On data message `{type: card_ready}` (topic `interview`) call `POST /interviews/{iid}/finish` with `X-Edit-Token`; fallback after `HARD_CAP_SECONDS` | Task 7 |
| Part 2 | Agents never verbalise `private_goal` or `dealbreakers` (the leak filter only covers vault markers) | Part 2 issue |
| Front / Part 4 | Tolerate empty `Verdict.reasons` | Part 4 issue |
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
- Sensitive check (`SENSITIVE_PATTERNS`, job search, company sale, money, health) is a plain substring on the item text and its evidence, and every `exclusion` is secret. It is fail-safe on purpose: accepted over-demotion, e.g. "saludos" contains "salud" and becomes secret. An item forced to secret gets the patterns that matched added to its `markers`, so the leak filter covers it even without model markers. Markers that normalize to under 3 chars, and normalized duplicates, are dropped from every kept item.
- Tests: `backend/tests/part3/test_card.py`.

## Task 3: Vault and leak filter

`backend/app/matching/vault.py` and `leak.py`.

- `VaultEntry` per person: secrets, ask items, `public_text`, `employer_ids`, `do_not_tell`, `do_not_tell_markers` (markers of the card's exclusion items; empty for kit-seeded entries), `is_recruiter`, `revealed` (intro id to item ids whose current text is still what was revealed) and `revealed_items` (intro id to `{id, category, text}` frozen at reveal time). `vault.revealed_items(pid, intro_id)` reads the frozen text: if a repeated interview reuses an id with new text, the other side still sees what was chosen, and the id leaves `revealed` so an id-based reader never shows the new text. Recruiters: `R151`, `R170`, `R198`.
- Lazy seed on first `get` in a process, from `respuestas.json` and `historial_laboral.json` via `JSON_DIR`. Default ids (`vault.default_seed_ids`): every kit attendee Part 1's `load_event_attendees` returns (source `dataset`, 30 in Madrid 25-44), then the demo cluster `R151 R152 R153 R170 R171 R172 R198 R023`. If the attendee list fails, the demo cluster only. Anyone else (`L123`, QR sign-ups, Nova, simulated S### and H###) gets `None`. `hiring` reads "Hiring now" or "Hiring in the next 6 months" (p23); the kit has no role or level for the position being hired.
- Employer ids are `empresa_id` of rows with `actual == "Sí"` and `empresa != "Por cuenta propia"`, so self-employed gives `[]` and several current jobs give several ids.
- Seeded secrets: `job_change` (p01 "Empleado/a y buscando cambio", or "Cambiar de trabajo" in p10 and employed, meaning p01 starts with "Empleado/a" or "Funcionario/a") and `hiring` (p23 starts with "Sí"; tier `ask` for recruiters, `secret` for the rest). `p26_empresas_objetivo` is an `ask` item, "would like contacts at: <names>", ids removed.
- Snapshot: `save_section(name, data)` / `load_section(name)` read-merge-write one JSON object at `PART3_STATE` (unset means no-op), atomic via temp file and `os.replace`, under the vault lock. The vault uses section `vault` (`save()` / `load()`); the interview router uses `interviews`. If a `vault` section exists at first use it is the full state (no re-seed), so a deleted person stays deleted after a restart. A corrupt file falls back to the seed. `put_card`, `record_reveal` and `delete` save. `put_card` keeps existing secrets (with their markers) whose ids the new card does not carry, so kit-seeded `job_change` and `hiring` survive an interview confirm; a card item with the same id replaces it; an empty card never wipes an entry (only `public_text` and `employer_ids` may change). Ask for Part 4: point `PART3_STATE` at the Railway volume.
- `find_leaks(text, entries)` returns `"<person_id>:<item_id>"` for each secret whose normalized marker is a substring of the normalized text, ignoring markers present in any entry's `public_text`. Substring is fail-safe (over-drops rather than leaks). `scrub` returns the texts with no leak and logs only the count.
- Failure handling: an absent snapshot is normal; an unreadable one is logged (path and exception type, never content) and renamed to `<path>.corrupt-<timestamp>` before any write, so other sections are never clobbered. A failed write is logged and not raised; memory stays authoritative. A failed kit seed is logged and retried on the next call.
- Rules for other code: the interview router must refuse vault entries for `simulated` and `nova` people. Changing the seed logic requires wiping the snapshot (a stored `vault` section wins over the seed). One writer process is assumed for `PART3_STATE`. Secret items need `markers`, or the leak filter cannot protect them: the card writer must emit markers.
- Tests: `backend/tests/part3/test_vault.py`, `test_leak.py` (read the committed kit, reset module state per test, snapshots in `tmp_path`).

## Task 4: shortlist

`backend/app/matching/shortlisting.py` (re-exported from `app.matching`), prompt `backend/app/matching/prompts/shortlist.v1.md`, CLI `backend/app/matching/cli.py`.

- What: `shortlist(me, pool, k=5)` drops hard exclusions in code, makes one `ask(HAIKU, ..., Picks)` call over compact cards (`<card>id | summary | wants | offers | private: <secret texts></card>`, the private part read from the vault server side), keeps ids that are in the pool, caps recruiters at 2, returns the top `k`. `why` goes through `scrub`; a dropped or empty one becomes "Shared professional interests". Scores are clamped to [0, 1].
- `hard_excluded(me_id, other_id)`: shared `employer_ids`, or one side's normalized `do_not_tell` text inside the other's normalized vault `public_text`, both directions. A side with no vault entry contributes nothing. Inside `shortlist`, a side with no entry is also checked by the other's `do_not_tell` against its card summary, and each side's `do_not_tell_markers` (at least 3 normalized chars) are matched on word boundaries against the other's display name, headline, vault `public_text` and card summary, both directions: marker "acme" excludes a live sign-up whose headline is "PM at Acme", not "Acmeson".
- Fallback: on `LLMError`, `heuristic_shortlist` ranks by normalized word overlap (wants against offers, both directions, averaged to [0, 1]) with the same exclusions, recruiter cap and `k`.
- Prompt: versioned file, loaded relative to the module, header line stripped before sending. Cards are fenced in `<card>` tags and the prompt says card text is data; `<` is replaced inside card text so a card cannot close its own fence.
- Run: `cd backend && python -m app.matching.cli shortlist R153 [-k 5]`. The CLI builds cards without a key or the other parts, from the vault's public text and `ask` items for the demo cluster (stand-in for `people.*` and `agents.build_card`, which are stubs on main). It is argparse-based so `judge` and `brief` can be added. Key-dependent run is under Pending.
- Decisions (2026-12-12): exclusions run on vault data plus the store's display name and headline, because cards carry neither. Recruiters are detected by vault `is_recruiter` or id in `RECRUITERS`. A model result with fewer than `k` valid picks (including none) is topped up from the heuristic rather than returning fewer. `max_tokens=2000` for the picks call.
- Review fixes (2026-12-12): if the model returns fewer than `k` valid picks, the list is topped up from the heuristic (same cap). `hard_excluded` also reads the store's display name and headline (read-only) and excludes when either appears in the other's `do_not_tell`; exclusion matching is word-bounded on normalized text ("AI" does not hit "maintain"). `why` is whitespace-collapsed and capped at 160 chars; `scrub` is marker-based, so paraphrases of a secret are the prompt's job, not the filter's. Each card field is capped at 500 chars in the prompt.
- CLI limits: without a key the output is heuristic order only, and the CLI cards have empty offers so scores are 0. R153 has no colleagues in the demo cluster, so the "colleagues absent" check cannot be seen there.
- Tests: `backend/tests/part3/test_shortlist.py` (fake `ask`, real function via `parts.real`, CLI main with `ask` faked).

## Task 5: judge

`judge` is a two-call mediator (code in `backend/app/matching/mediator.py`, entry point `app.matching.judge`).

- Scorer call (`score_pair`, Sonnet, `prompts/score.v2.md` (v1 kept)): reads both cards (public fields plus the `ask` items), both people's private notes (`private_goal`, `dealbreakers`, vault secrets, `do_not_tell`) and the transcript. Returns numbers and flags only (`Score`).
- Ask items: each side's `AgentCard.ask` (Part 2, #78) when non-empty, else its vault `ask` items. The scorer sees them all. With `use_vault=False` it still sees `AgentCard.ask` (agent-visible data, not vault data) but never the vault's ask items.
- Writer call (`write_pair`, Sonnet, `prompts/write.v1.md`): only runs if `has_public_topic` and `outcome != "no"`. Its input is built by `writer_input(public_a, public_b, transcript)`, which takes strings only, so no vault object, secret, `private_goal` or dealbreaker can reach it. Of each person's ask items it gets only those whose normalized text appears on word boundaries inside a single turn spoken by that person (`said_in`; the other side repeating it does not count): an ask item nobody said was never shared with the other side, so it must not surface in reasons. Tests capture the prompt and check both.
- After the writer: `reasons = scrub([topic] + reasons)`, `evidence` keeps only quotes found verbatim in a turn (normalized, word boundaries) and then scrubbed, `first_question` is scrubbed, with `"What are you focusing on this quarter?"` as fallback. Scrub uses the vault entries of both people that exist. A pair with no vault entry runs on public data.
- `outcome` is always set explicitly on `Verdict` (see the C1 decision). If the conversation has a `debrief` field (`person_id` to answers), it goes to the scorer only, as `person_id: key=value` lines in its own tag.
- Cards and transcript are fenced in tags and the prompts say they are data, not instructions.
- Run (needs a key, not run yet; see Pending): `PART3_MODEL=claude-haiku-5-5 python -m app.matching.cli judge R151 R153` prints the verdict, call count, tokens and seconds from `usage_log`. `python -m app.matching.cli brief R153` runs shortlist, Part 2's `converse`, `judge` and `decide` over the demo cluster and prints name | topic | first question for each match. Cards come from `people.load_event_attendees` plus `agents.build_card`; a person not found there gets a card from the vault's `public_text`. `cli.py` uses argparse subcommands (`shortlist`, `judge`, `brief`).
- Measured cost and latency per pair: not measured yet (see Pending).

## Task 6: Text interview

`backend/app/interview/script.py`, `writer.py`, `routes.py`, `prompts/card_writer.v1.md`, `eval/persona_interview.py`.

- How to run: the router is not in `main.py` yet (Part 4 imports it from `app.interview.routes`); tests mount it on a small app. With a key and Part 4 wiring: `POST /interviews`, then `/turns` per answer, `/finish`, `/confirm`. Persona regression (key needed, run by Álvaro): `PYTHONPATH=backend python eval/persona_interview.py R153`. Its output contains secrets derived from the kit row: never commit it.
- Script: five topics (`goal_now`, `timing`, `who_must_not_know`, `what_you_offer`, `how_to_approach`), ES and EN, plus `OPENING` (says the person reviews the card before anything is saved) and `CLOSING`. Env: `INTERVIEW_SECONDS` (default 360, hard cap +60 s; invalid values fall back to 360 with a warning), `INTERVIEW_TOPICS` (comma list, default all five; unknown names are logged and ignored). Demo profile: `INTERVIEW_SECONDS=75 INTERVIEW_TOPICS=goal_now,who_must_not_know`. `can_end` is true after one non-blank answer per required topic or at the hard cap. `script_prompt(language, mode)`: `voice` tells the model to call `end_interview`, `text` to end with the closing line.
- API (`router`, prefix `/interviews`, NOT included in `main.py`): `POST /interviews` (start; a new one replaces the person's open one; the replaced id then answers 404 on `/turns`, `/transcript` and `/voice`, and its voice-dispatch memory is dropped), `/{id}/turns` (text mode: blank text, after strip, is 422 before anything is stored or the model is called; Haiku asks the next question, falls back to the scripted question or the closing line on `LLMError`; past `MAX_USER_TURNS = 2 * required + 6` answers it returns the closing line with `can_end` true without calling the model; the response carries `ended`, true once the closing line is sent, and a turn after that stores nothing, calls no model and returns the same closing line, so it is never repeated (#321)), `/{id}/transcript` (voice worker, header `X-Worker-Token` equal to env `WORKER_TOKEN`, 401 otherwise, also when the env is unset), `/{id}/finish` (Sonnet writes the card, code validates it; 503 on `LLMError` so the UI can retry; no answers gives 200 with no items), `/{id}/confirm` (bounded body: at most 40 items, text 500 characters, 10 markers of 80; re-validates against the stored turns, `vault.put_card`, returns only `id`, `category`, `text` of non-secret items as `{"public": [...], "ask": [...]}`). After a successful confirm the interview is deleted from memory and the snapshot, because transcripts hold secrets.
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
- Env: the API and the worker need the same `WORKER_TOKEN`; the worker also takes `API_BASE_URL`, `GOOGLE_API_KEY`, the LiveKit variables, optional `GEMINI_VOICE`, `GEMINI_MODEL` (default `gemini-3.1-flash-live-preview`) and `VOICE_CUSTOM_VAD` (default off).
- Tests: `backend/tests/part3/test_voice_token.py` (fake `livekit` modules in `sys.modules`) and `test_voice_worker.py` (httpx mocked). No network, no LiveKit. The glue itself is not tested.

Run (needs keys and the three packages, see Pending): `python -m app.interview.worker.main dev`.

- C4 voice fix (2026-12-12, production "agent never spoke"): the warning `received server content but no active generation` means Gemini answered the greeting's `generate_reply` with an empty turn (reproduced offline against livekit-agents 1.9.2 with a faked Gemini socket). The worker now greets from `Interviewer.on_enter` with one retry, defaults to `gemini-3.1-flash-live-preview` (override `GEMINI_MODEL`), uses Gemini's own turn detection unless `VOICE_CUSTOM_VAD=1`, and preloads the plugin in `prewarm`. Unverified until a live run: that 3.1 greets on the first turn, and why the person's speech got no answer (best guess: our low-sensitivity end-of-turn setting kept the turn open).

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

- `decide` (plain code, `app.matching`): `MATCH_THRESHOLD = 60`, `MIN_SIDE_VALUE = 2` (65 and 3 until #154). A pair matches only if the scorer did not explicitly say "no" (`"outcome" in v.model_fields_set and v.outcome == "no"` rejects; an omitted outcome is "no opinion"), no dealbreaker was hit, both values are at least 2 and `(a + b) * 10 >= 60`. So 3/3 and one-sided 4/2 pairs match; scorer v3 gives the giving side a 2 only when it explicitly offers that help. `top_matches(results, k=3)` keeps the best matches of a run by (score, larger side), a cap and never a quota. It does not read `reasons`. `tests/test_contract.py` passes unchanged.
- Eval in `eval/` (see `eval/README.md`): `pairs.json` (30 rows, ids only: 9 positives we picked, 10 same-area hard negatives with no private fit (p11/p22 word overlap, job change vs hiring, target company = other's employer; both hiring is not a fit), 11 random negatives, seed 11), `make_pairs.py` (rebuilds it), `run_eval.py` (four methods: `attribute`, `mediator_no_vault`, `mediator_vault`, `full`), `eval_metrics.py` (`score(pairs, predicted)`: accuracy, precision, recall, n, always-no baseline), `eval_rules.py` (the attribute rule and the private-fit test).
- Thresholds are frozen before scoring. Verdicts are cached in `eval/results/cache/` (gitignored). Only `eval/results/<date>.md` (aggregates) is committed.
- Run: `PYTHONPATH=backend python eval/run_eval.py --methods all` (needs a key; not run yet, see Pending). Tests (`backend/tests/part3/test_decide.py`) run the whole runner on 3 pairs with `ask` and `converse` faked, writing to a temp dir.
- Caveats to state when the table is shown: the positives were chosen by us from the dataset; n = 30; `label_blind` is empty until a second teammate labels blind. The `attribute` baseline predicts yes for all 10 hard negatives by construction (same area), so those rows test whether the mediator sees what the area label cannot.
- `full` scores the Part 2 conversation with the same scorer `judge` uses (`score_pair`), then `decide`; the writer is skipped. `app.matching.build_verdict` and `score_fields` are the single Verdict builder for `judge` and the eval. The cache key is `CACHE_SCHEMA = 2` (the pre-#48 `has_outcome` field is gone; older entries are ignored and re-scored).
- Cut line: hard negatives (`same_area`) go first, then `full`; dropping them changes n.
- Caveat: hard negatives are selected with a rule, so `attribute` is wrong on them by construction; random negatives are unfiltered and `label_blind` will catch real matches there.
- Result: not measured yet (no key).

## Scorer prompt v3 (#154)

- Why: in the #154 run (Sonnet 5.5, n = 30, positives chosen by us), `full` found 0 of 9 positives while `mediator_vault`, same scorer on an empty conversation, found 3. The agents never see private notes, so a polite "no" in the transcript outweighed what the notes reveal.
- `prompts/score.v3.md`: same output fields and scale as v2. It says the agents' yes or no reflects public data only, scores the value the private notes reveal even when the agents said no, and uses the transcript only as evidence of public fit or of an explicit dealbreaker. Since #154 v3 is the default (`PART3_SCORE_PROMPT=v2` switches back) and also says the giving side of a one-sided pair scores 2 only when it explicitly offers that help, else 0 or 1.
- `prompts/write.v2.md` (#203, default; `PART3_WRITE_PROMPT=v1` switches back): the writer gets each person's first name (`display_label`: the platform store's `display_name`, else the headline, else the id; `pair_labels` adds the surname initial when both share a first name) and writes reasons and `first_question` in the third person with those names, so the brief reads right for either person. In code, `name_labels` replaces only "Persona A/B" and "Person A/B"; bare letters stay, because "A Lucía le interesa", "plan B" and "Serie A" are ordinary words (#231). A "no" from the scorer also calls the writer, on Haiku, with `<outcome>no</outcome>` and public data only, for 1 or 2 public reasons; if there is none, the writer fails, or the leak filter drops them all, the reason is a fixed line in the conversation's language (`NEUTRAL_NO_REASONS`, "es" or "en" from common words in the transcript, Spanish on a tie). A scorer failure (`LLMError`) keeps `reasons=[]`, so `pipeline._fallback_verdict` still reads it as a failure and does not cache it. Cost: one Haiku call per "no" pair, inside the judge timeout; matches keep Sonnet. The eval never calls the writer.
- Eval cache: v2 keeps its old file names, so existing caches still replay; v3 adds `__scorev3`, so it never replays a v2 verdict. The report names the prompt.
- Run (needs a key, not run yet): with a new cache folder, `PYTHONPATH=backend python eval/run_eval.py --methods mediator_vault,full --cache eval/results/cache-v2-<date>`, then the same with `PART3_SCORE_PROMPT=v3`. #174 (Part 2 agent prompt v2) is still open: say in the table whether it was merged for the run.

| scorer prompt | method | accuracy | precision | recall | TP | FP | FN | TN |
|---|---|---|---|---|---|---|---|---|
| v2 | mediator_vault | pending | | | | | | |
| v2 | full | pending | | | | | | |
| v3 | mediator_vault | pending | | | | | | |
| v3 | full | pending | | | | | | |

n = 30 (9 positives chosen by us, 10 same-area negatives, 11 random). Always-no baseline 0.70. #174 merged for the run: to fill in.

## Gold eval (#154)

- `eval/gold_pairs.json`: the hand-labelled gold set, ids only plus type and one line of why. 19 positives (11 mutual, 8 one-sided; `shape`, `strength`) and 16 hard negatives, each with its `trap`: `same_employer`, `wrong_level`, `same_target`, `past_employer`, `nothing_to_trade`. 8 of the 19 positives involve R170, R171, R172 or R023, who are not event attendees (age filter 25-44).
- `eval/gold.py`: replays decision rules (`old 65 / min 3`, `new 60 / min 2`) on the cached scorer results. It reports positives found, mutual and one-sided separately, false positives by trap, the score histogram and which positives the new rule misses. Counts, not rates.
- `run_eval.py --replay`: cache only, never calls a model; an uncached pair counts as missing. `--vault live` scores with the platform's default vault seed instead of the kit seed for everyone in the pairs, and caches under its own names (`__vaultlive`).
- Commands (need `ANTHROPIC_API_KEY`; Sonnet 5.5 is the default model, use a new cache folder):
  ```
  PYTHONPATH=backend python eval/run_eval.py --methods mediator_vault,full --pairs eval/gold_pairs.json --cache eval/results/cache-gold-<date>
  PYTHONPATH=backend python eval/run_eval.py --methods mediator_vault,full --pairs eval/gold_pairs.json --cache eval/results/cache-gold-<date> --vault live
  PYTHONPATH=backend python eval/run_eval.py --methods mediator_vault,full --pairs eval/gold_pairs.json --cache eval/results/cache-gold-<date> --replay
  ```
  Add `PART3_SCORE_PROMPT=v2` or `v3` to compare prompts; each prompt and each vault variant has its own cache files.
- Result: not measured (no key). When shown, say that n is small (35), that the labels are one person's, and that the threshold was changed after measuring.

## Job fair: stands in the shortlist (#6)

- `shortlist_with_stands(me, pool, k, stands=None)`: every stand of the event (`stands`, passed by the caller; none by default) enters the shortlist of a candidate who is not a stand, after the hard exclusions (same employer, people who must not find out) and outside k and `MAX_RECRUITERS`. That cap now counts only recruiters who are not stands. A stand never gets other stands. Without stands it is the plain shortlist.
- `shortlist(me, pool, k)` keeps its public signature (the platform guard checks it) and its behaviour: no stands, kit recruiters capped by `MAX_RECRUITERS` as before. Stands exist only when Part 4 passes the event's stands to `shortlist_with_stands`.
- Cost: each candidate's run talks to every stand plus k others, so a fair with many stands means more conversations per run.
- Who decides: the judge proposes, the double yes decides. Reasons shown to people are public only (the writer never sees private items, and the leak filter runs on everything that leaves). Matching candidates with stands is recruitment: under the EU AI Act that is high-risk (Annex III 4(a)); validate with an expert before using it with real candidates.

## Production QA fixes (#267)

- F4 writer: write.v2 has no example names any more (the model copied them), keeps the `name:` given and writes `first_question` in the transcript's language; the judge replaces raw person ids with names, the default question follows the conversation's language, and the leak filter no longer drops a reason for a marker that is in the owner's own public card.
- F6 text interview: the code picks the next topic (one non-empty answer covers a topic, so none is asked twice in a row) and Haiku only writes the short reaction before the scripted question.
- #287 writer (write.v3, default; `PART3_WRITE_PROMPT=v2` switches back): company agents keep their whole "<Company> · <Team>" name, in a candidate-stand pair the first question goes from the candidate to the stand, `first_question` is only the question (any "X could ask Y:" prefix is stripped; the web adds "Ask <other>: "), and a candidate-stand brief uses the candidate's profile language (declared, latest interview, else CV and card text), never the transcript's.

## Pending for Álvaro (needs keys or accounts)

- #203: `python -m app.matching.cli judge R151 R153` and one pair that ends in "no", to check names, roles and the "no" reason on real output, then paste both into the PR.

If `ANTHROPIC_API_KEY` is set, run these with `PART3_MODEL=claude-haiku-5-5` first. A Haiku run is a smoke test only: Task 1 step 4 and the eval numbers must be repeated on Sonnet 5.5 before anything goes under Measured numbers.

- Task 1 step 4: one real call to confirm `messages.parse` with `anthropic==2.20.0` (a two-field schema; expect a parsed object and `stop_reason == "end_turn"`). The signature was checked from the installed source only.
- Task 4 step 4: `python -m app.matching.cli shortlist R153`.
- Task 5 step 4: `python -m app.matching.cli judge R151 R153`, plus per-pair cost and latency from `usage_log`, and `cli brief R153`.
- Task 6 step 4: `PYTHONPATH=backend python eval/persona_interview.py R153`.
- Task 7 steps 1, 2 and 5: create the LiveKit Cloud free project, get a Gemini key and the Live API price, take the spike measurements, do manual voice runs in ES and EN, record a backup. Ask Part 4 to pin `livekit-agents`, `livekit-plugins-google` and `livekit-api`.
- Task 7 spike: measure whether the last answer's transcript arrives before `end_interview` is called (else `can_end` undercounts), and whether input transcription is on by default.
- Task 8 step 4: `PYTHONPATH=backend python eval/run_eval.py --methods all`, then copy the table here.
- #154 gold: the three commands under "Gold eval", then paste the gold table here and in the PR.
- #154: v2 against v3 on `mediator_vault,full` with a new `--cache` folder (command under "Scorer prompt v3"), then fill its table and decide the default.
- A second teammate fills `label_blind` in `eval/pairs.json`.
