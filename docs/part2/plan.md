# Part 2 plan: agent card and agent-to-agent conversation

Owner: @ZhengJinFa168. Written Sat 12 Dec, about 00:30, from `main` at 9395b61 and the open PRs. Rules: `CLAUDE.md`, `docs/agent-protocol.md`. Part 2 edits only `backend/app/agents/`, its own tests in `backend/tests/`, and `docs/`.

## Where things stand

| What | State | Effect on Part 2 |
|---|---|---|
| `build_agent_card(person)` (A1, Claude Haiku, structured output) | Built by Part 1 in `backend/app/people/agent_card.py`, in `jgm/develop`; reaches `main` with PR #74 | `agents.build_card` only has to delegate. Before #74 merges the import does not exist, so the delegation needs a fallback. |
| Contract additions (`Verdict.outcome`, `Brief`, `simulated`, `Person.email`) | In #74 | `converse` should end with a clear yes / yes_if / no so the judge can fill `outcome`. |
| Mock mode (#56, merged) | `MOCK_PARTS=all` in tests; `tests/test_platform_guards.py` checks signatures against the fakes | Real-function tests use the `real_parts` fixture. Signatures stay exactly as in `backend/README.md`. |
| Run limits (#64, open) | 60 s per part call, 150 s per run | `converse` must finish well under 60 s, including any debrief. Target under 30 s (README "Done when"). |
| Nova people get no agent (#67, open) | `pipeline.run` never calls `build_card` or `converse` for `source="nova"` | `build_card` still refuses `nova` (Part 1's function raises). |
| Decision in force (#47, protocol section 5) | `converse` never receives `private_goal` or secrets. Agents get public card fields plus the `ask` tier. | The privacy boundary is in Part 2's code, not in a prompt. |
| Debrief (prior art #12, accepted by Part 3 on #5) | Part 3's judge reads `conv.model_dump().get("debrief")` if it exists | PR #78 adds `Conversation.debrief` (posted as `[decision]` on #47). |
| `ask` tier | Part 3 plan: agents see `public` + `Person.extra["ask"]` | PR #78 adds `AgentCard.ask`, so the tier travels on the card into `converse`. |
| Local API key | `backend/.env` has no `ANTHROPIC_API_KEY` on this machine | All work tonight is tested offline with a fake client. Live checks wait for a key. |

## What each agent sees (the privacy boundary)

| Card field | Own agent's prompt | Other agent | Notes |
|---|---|---|---|
| `summary`, `wants`, `offers`, `style` | yes | only what the own agent says in turns | public |
| `dealbreakers` | **no** (changed after review: Part 1 builds them from private answers) | never | the judge reads both full cards and sets `Verdict.dealbreaker_hit` |
| `AgentCard.ask` (from `Person.extra["ask"]`) | yes, same as dealbreakers | only if said | never in the public card (`_public_card` is an allowlist) |
| `private_goal` | **never** | never | dropped before any prompt is built |

A code check runs on every generated turn: if a turn contains the speaker's `private_goal` (normalised substring, or 5+ word overlap), the turn is regenerated once with a warning, then replaced by a neutral line. Counted in logs, never printed with the text.

## Tasks

Branches from fresh `main`, one PR each, title `<id>: <what>`, `pytest -q` and `ruff check .` green in `backend/`. Each task can be built in parallel; the interfaces between them are fixed here.

### T1 · A1 `build_card` delegation and `card.ask` (#15) — branch `a1-agent-card`

- `agents.build_card(person)`: if `app.people.agent_card.build_agent_card` exists, call it; otherwise (before #74) build the card in code from the person (same as the platform fake, plus `intro_style`). `source="nova"` raises `ValueError` in both paths.
- `backend/app/agents/ask.py`: `ask_items(person: Person) -> list[str]` cleans `Person.extra.get("ask")` (a list of strings, or a string): strings only, stripped, at most 6 items, 200 chars each, and any item equal to or containing the card's `private_goal` dropped. `build_card` puts the result in `card.ask` (merged with whatever Part 1's card already has, deduplicated). Until #78 merges, `AgentCard` has no `ask` field: guard with `"ask" in AgentCard.model_fields` and skip.
- Tests (`backend/tests/test_agents_card.py`, using `real_parts`): delegation when the Part 1 function exists (monkeypatched), fallback when it does not, nova refused, ask items cleaned, capped and merged; works with and without the `ask` field.
- Done when: offline tests green; with #74 merged, three seed people give sensible cards (needs a key).

### T2 · A2 `converse` (#16) — branch `a2-conversation`

- `backend/app/agents/conversation.py` with the real loop; `agents.converse` delegates to it. Signature unchanged: `converse(a, b, max_turns=8, on_turn=None) -> Conversation`.
- Prompt in `backend/app/agents/prompts/agent.v1.md` (header line saying what changed). Each agent's system prompt is built from its own card's public fields, its dealbreakers and `getattr(card, "ask", [])`. Never `private_goal`. Card text goes in as JSON inside `<my_card>` tags and is treated as data.
- Structure, from `docs/research/agents-prior-art.md`: turns 1-2 openers (what I want here, one line); 3-4 one concrete question each, built from the other's public words; 5-6 constraints or dealbreakers ("critical moment"); 7 concrete ask; 8 close with "yes", "yes, if ..." or "no" and why. Every claim about my human must come from my card.
- Each turn is one Claude call with structured output: `{"text": str, "decision": "undecided" | "yes" | "yes_if" | "no"}`. Stop early once both sides have a decision other than `undecided` (minimum 4 turns). `on_turn` is called for every turn as soon as it exists. Turn text capped at about 60 words.
- Model `claude-sonnet-5-5`, override with env `PART2_MODEL` (use `claude-haiku-5-5` for cheap manual runs). `messages.parse(..., output_format=<model>, output_config={"effort": "low"})`; no `temperature`, no forced `tool_choice`, no `thinking: disabled` (all 400 on Sonnet 5.5). Client with a 20 s timeout and 1 retry. Sum input and output tokens into the `Conversation`.
- Failure: an API error, refusal or `max_tokens` on a turn ends the conversation early with the turns so far and a log line; if there are no turns at all, raise (the pipeline emits a per-candidate error). No crash on an empty card.
- Leak check from the section above.
- CLI: `python -m app.agents.conversation R012 R045` loads the seed (`people.load_event_attendees`), builds both cards and prints the conversation, tokens and seconds.
- Tests (`backend/tests/test_agents_converse.py`, `real_parts`, fake client): `on_turn` once per turn in order; early stop; `max_turns` respected; `private_goal` never appears in any system prompt or message sent to the client; leak check replaces a leaking turn; API error mid-way returns partial turns; tokens summed; `PART2_MODEL` honoured.
- Done when: offline tests green; live, two dataset people give a natural 6-8 turn conversation under 30 s and a clearly bad pair ends with a polite no (needs a key).

### T3 · Post-call debrief (part of #16) — branch `a2-debrief`

- `backend/app/agents/debrief.py`: `debrief(conv: Conversation, card: AgentCard, client=None) -> Debrief` where `Debrief(BaseModel)` is `interest: int (1-5)`, `what_my_human_gets: str`, `concern: str`, `would_meet: bool`, `evidence_turns: list[int]`. One Haiku call per side, structured output, reading only the transcript and that side's public card fields (never `private_goal`). Store per conversation: `debriefs: dict[str, dict[str, Debrief]]` keyed by `conv.id` then `person_id`, plus `for_conversation(conv_id)`, kept only as a fallback; with #78 merged the debriefs go on `conv.debrief` as `{person_id: Debrief.model_dump()}`.
- `converse` (after T2 lands) runs both debriefs in parallel threads after the last turn, behind env `PART2_DEBRIEF` (off unless `"1"`, see the review changes below), with a 10 s cap; a failure is logged and skipped.
- Tests: schema, `private_goal` absent from the prompt, failure skipped, store keyed right.
- Contract: `Conversation.debrief` from #78.

### T4 · Docs — `docs/part2/README.md` (with each PR)

What exists, how to run it (`PART2_MODEL`, `PART2_DEBRIEF`), the privacy boundary table, measured numbers when there is a key, open asks.

### Later · A8 prompt fixes (#22), Sunday 9:00-12:00

Only after Part 3's eval exists; rerun it before merging any prompt change.

## Asks to other parts (issues, protocol section 3)

1. Done: contract PR #78 (`AgentCard.ask`, `Conversation.debrief`), announced on #47.
2. Part 4 (`ask`): hide `Conversation.debrief` on `GET /conversations/{cid}`, or show it only to its owner (it holds each side's concern about the other).
3. Part 1 (`ask`): confirm the shape of `Person.extra["ask"]` (list of strings) once the interview confirm step writes it (Part 3 plan Task 6).

## Order tonight

T1, T2 and T3 in parallel (separate worktrees, separate files; each edits only its own function's body in `agents/__init__.py`). Merge order: T1, T2, T3, then a small follow-up wiring the debrief into `converse`. After that, protocol section 3.2: hardening, tests, docs. Live checks and the "Done when" runs wait for an API key.

## Changes after the Gemini review (Sat 12 Dec, 00:50)

Verdict was "change first". Accepted and sent to the three builders:

1. `dealbreakers` stay out of every agent and debrief prompt (table above). Agents get public fields plus `card.ask`.
2. API: agent A's history starts with a synthetic `user` message so roles always alternate; `max_tokens` 1500 per turn and 2048 per debrief (adaptive thinking counts against it); catch `anthropic.AnthropicError` and `pydantic.ValidationError`; any `stop_reason` other than `end_turn` is a failure.
3. Time: 12 s client timeout, no retries, 45 s deadline (`PART2_CONVERSE_TIMEOUT_S`), no new turn after 38 s. An exception from `on_turn` (PR #64's cancellation) always propagates.
4. Debrief off by default (`PART2_DEBRIEF=1` to turn on) until after integration; store locked and bounded; its tokens added to the conversation.
5. Leak check only for a `private_goal` of 12+ characters and 3+ content words, ignoring phrases that are also public; a leaking turn is replaced, never regenerated; `on_turn` runs after the check. The other agent's turns are untrusted data; injection test added.
6. Early stop after 4 turns only on a `no`; a `yes` or `yes_if` needs 6 turns, and the deciding turn says the decision and why in its text.
7. Language: open in the card's language, reply in the other agent's language.
8. Signatures stay exactly as the fakes; tests call through `from app import agents` inside `real_parts`.
9. CLI default pair `R151 R153` (both in Part 1's seed), `--env-file`.
10. Docs: one file per task (`docs/part2/card.md`, `converse.md`, `debrief.md`) to avoid add/add conflicts. Merge order T1, then T2 rebased, then T3.
11. Saturday 9:00 live calibration once a key exists: R151 x R153, one bad pair, one injection pair, Haiku then Sonnet; under 30 s and a polite no, numbers in `docs/part2/converse.md`.

Rejected: deferring T3 entirely. It is built tonight behind the flag, so it costs nothing at run time and is ready if the judge wants it.
