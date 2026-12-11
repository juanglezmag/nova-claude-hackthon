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
| 8 (A7) | `decide` on outcome, four-method eval, final-review fixes for matching | #101 | open, base `main` |
| 6 (C4) | text interview API and card writer | #90 | open, base `main` |
| 7 (C4) | live voice interview, LiveKit + Gemini Live worker, final-review fixes for the interview | #99 | open, base `c4-voice-intro` |

Still to merge: #101 and #90 (base `main`), then #99 (stacked on #90; GitHub retargets it to `main` once #90 merges). Both chains already contain `origin/main` and pass on top of it. A trial merge of `main` plus both chains: 501 passed, ruff clean. The only conflict is this file, `docs/part3/README.md`, which both chains edit: keep both sides.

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
- 2026-12-12: the snapshot file (`PART3_STATE`) is one JSON object with sections. `vault.py` will expose `save_section(name, data)` and `load_section(name)` (read-merge-write); the vault will use section `vault`, the interview router `interviews`. Why: two writers, one file, no clobbering.
- 2026-12-12: `livekit` is not installed, so it will be imported lazily inside functions and tests will inject fakes. Why: Dockerfile and requirements belong to Part 4.
- 2026-12-12: SDK check, `anthropic==2.20.0`: `Messages.parse` accepts `output_format` and `output_config`; `OutputConfigParam` has `effort` (`low` to `max`) and `format`; `ParsedMessage` has `parsed_output` and `stop_reason`. Read from the installed source, not from a real call. So the fallback to `messages.create` with a JSON schema is not needed.
- 2026-12-12: the people seed (Part 1) does not exist on `main` (`people/__init__.py` has 3 stub fixtures), so the vault's default seed ids are the demo cluster plus `R023`, a fallback. Revisit when Part 1 lands a seed list. Why: the brief says "every id in the people seed" and there is none to read.
- 2026-12-12: if the scorer fails (`LLMError`) the verdict is the conservative one (zeros, outcome `no`). If only the writer fails after a positive score, the score is kept, `reasons` and `evidence` are empty and `first_question` is the default. Why: a real score is more useful to `decide` than a zeroed pair, and empty text cannot leak.
- 2026-12-12: when `outcome == "no"` the writer is skipped and `first_question` is empty; when the outcome is positive but there is no public topic, `reasons` is empty and the default question is used.
- 2026-12-12: while `Verdict` has no `outcome` field, a scorer "no" caps both values at 2 (below decide's minimum side value of 3) so `decide` cannot match a rejected pair. Remove the cap once #48 lands.
- 2026-12-12: the empty `first_question` for outcome "no" mirrors the conservative verdict. Reasons are capped at 3 and evidence at 3 in code; the topic is scrubbed on its own, so `reasons[0]` is the topic only if it survived. With `use_vault=False` the scorer also gets no `ask` items (clean ablation for the eval). Prompt data has `<` and `>` replaced so a card or transcript cannot fake a tag.
- 2026-12-12: `Conversation.debrief` (Part 2, PR #78) goes to the scorer only and never to the writer. Why: it is each agent's private post-call opinion (`concern` can be about the other person), so it must not surface in reasons or the first question shown to the other side. Absent field is fine.

## Open asks to other parts

| To | Ask | Where |
|---|---|---|
| Part 4 | Fake judge must set `outcome="yes"` once #48 lands, or `decide` rejects every fake pair | #40 |
| Part 4 | Expose the owner check (`_owner`) as an importable function | Part 4 issue |
| Part 4 | Pin `livekit-agents`, `livekit-plugins-google`, `livekit-api` in requirements | Part 4 issue |
| Part 2 | Agents never verbalise `private_goal` or `dealbreakers` (the leak filter only covers vault markers) | Part 2 issue |
| Front / Part 4 | Tolerate empty `Verdict.reasons` | Part 4 issue |
| Part 4 | Point `PART3_STATE` at the Railway volume | persistence across redeploys |

## Task 1: Claude helper

`backend/app/matching/claude_client.py`.

- `HAIKU = "claude-haiku-5-5"`, `SONNET = "claude-sonnet-5-5"`, `LLMError`.
- `ask(model, system, user, schema, max_tokens=8000) -> schema instance`. Calls `client.messages.parse(..., output_format=schema, output_config={"effort": "low"})`. No `temperature`, no forced `tool_choice`, no `thinking` (all 400 on Sonnet 5.5).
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
- Snapshot: `save_section(name, data)` / `load_section(name)` read-merge-write one JSON object at `PART3_STATE` (unset means no-op), atomic via temp file and `os.replace`, under the vault lock. The vault uses section `vault` (`save()` / `load()`); the interview router will use `interviews`. If a `vault` section exists at first use it is the full state (no re-seed), so a deleted person stays deleted after a restart. A corrupt file falls back to the seed. `put_card`, `record_reveal` and `delete` save. Ask for Part 4: point `PART3_STATE` at the Railway volume.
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

`judge` is a two-call mediator (code in `backend/app/matching/mediator.py`, entry point `app.matching.judge`).

- Scorer call (`score_pair`, Sonnet, `prompts/score.v2.md` (v1 kept)): reads both cards (public fields plus the `ask` items), both people's private notes (`private_goal`, `dealbreakers`, vault secrets, `do_not_tell`) and the transcript. Returns numbers and flags only (`Score`).
- Writer call (`write_pair`, Sonnet, `prompts/write.v1.md`): only runs if `has_public_topic` and `outcome != "no"`. Its input is built by `writer_input(public_a, public_b, transcript)`, which takes strings only, so no vault object, secret, `private_goal` or dealbreaker can reach it. A test captures the prompt and checks this.
- After the writer: `reasons = scrub([topic] + reasons)`, `evidence` keeps only quotes found verbatim in a turn (normalized, word boundaries) and then scrubbed, `first_question` is scrubbed, with `"What are you focusing on this quarter?"` as fallback. Scrub uses the vault entries of both people that exist. A pair with no vault entry runs on public data.
- `outcome` is set on `Verdict` only if the field exists. If the conversation has a `debrief` field (`person_id` to answers), it goes to the scorer only, as `person_id: key=value` lines in its own tag.
- Cards and transcript are fenced in tags and the prompts say they are data, not instructions.
- Run (needs a key, not run yet): `PART3_MODEL=claude-haiku-5-5 python -m app.matching.cli judge R151 R153` prints the verdict, call count, tokens and seconds from `usage_log`. `python -m app.matching.cli brief R153` runs shortlist, Part 2's `converse`, `judge` and `decide` over the demo cluster and prints name | topic | first question for each match. Cards come from `people.load_event_attendees` plus `agents.build_card`; a person not found there gets a card from the vault's `public_text`. `cli.py` uses argparse subcommands; the `shortlist` subcommand comes from another branch and must be merged in.
- Measured cost and latency per pair: not measured yet (see Pending).

## Task 6: Text interview

Not built yet.

## Task 7: Voice worker

Not built yet.

## Task 8: decide and eval

Not built yet.

## Pending for Álvaro (needs keys or accounts)

If `ANTHROPIC_API_KEY` is set, run these with `PART3_MODEL=claude-haiku-5-5` first. A Haiku run is a smoke test only: Task 1 step 4 and the eval numbers must be repeated on Sonnet 5.5 before anything goes under Measured numbers.

- Task 1 step 4: one real call to confirm `messages.parse` with `anthropic==2.20.0` (a two-field schema; expect a parsed object and `stop_reason == "end_turn"`). The signature was checked from the installed source only.
- Task 4 step 4: `python -m app.matching.cli shortlist R153`.
- Task 5 step 4: `python -m app.matching.cli judge R151 R153`, plus per-pair cost and latency from `usage_log`, and `cli brief R153`.
- Task 6 step 4: `PYTHONPATH=backend python eval/persona_interview.py R153`.
- Task 7 steps 1, 2 and 5: create the LiveKit Cloud free project, get a Gemini key and the Live API price, take the spike measurements, do manual voice runs in ES and EN, record a backup. Ask Part 4 to pin `livekit-agents`, `livekit-plugins-google` and `livekit-api`.
- Task 8 step 4: `PYTHONPATH=backend python eval/run_eval.py --methods all`, then copy the table here.
- A second teammate fills `label_blind` in `eval/pairs.json`.
