# Part 2: post-call debrief

After a conversation, each agent tells its own human, honestly, what the call was worth. Part 3's judge can read it as extra evidence (`conv.debrief`, PR #78).

## What exists

`backend/app/agents/debrief.py`, prompt `backend/app/agents/prompts/debrief.v1.md`, tests `backend/tests/test_agents_debrief.py`.

| Function | What it does |
|---|---|
| `Debrief` | `interest` (1-5), `what_my_human_gets`, `concern`, `would_meet`, `evidence_turns` (0-based indexes into `conv.turns`) |
| `debrief(conv, card, client=None) -> Debrief` | One Claude call for one side. Raises `DebriefError` on API error, refusal, `max_tokens`, no parsed output, or an empty conversation (no call made). |
| `run_for(conv, a, b, client=None) -> dict[str, dict]` | Both sides in parallel (2 threads), 10 s total cap. Returns `{person_id: Debrief.model_dump()}`. A side that fails or times out is left out. Never raises. |
| `for_conversation(conv_id) -> dict` | The last `run_for` result for that conversation, or `{}`. Fallback until `Conversation.debrief` is in main. |
| `last_usage(conv_id) -> (input_tokens, output_tokens)` | Summed over both debrief calls, so `converse` can add them to the conversation's totals. |
| `clear()` | Empties the store (tests). |

Not wired into `converse` yet: the follow-up after T2 calls `run_for` after the last turn and puts the result on `conv.debrief`.

## Env vars

| Var | Default | Effect |
|---|---|---|
| `PART2_DEBRIEF` | off | `run_for` runs only when it is exactly `"1"`; otherwise returns `{}` and makes no call. |
| `PART2_DEBRIEF_MODEL` | `claude-haiku-5-5` | Model for the debrief call. |

## What the model sees

- Own card, as JSON in `<my_card>`: `summary`, `wants`, `offers`, `style`, and `ask` (if the card has it). Never `private_goal`, never `dealbreakers`, never the other side's card. The card first goes through `card_guard.as_data` (README, "Card text is data").
- The transcript, as JSON in `<transcript>`: `turn`, `speaker` (`"me"` or `"them"`), `text`.
- Any `<my_card`, `</my_card`, `<transcript` or `</transcript` inside the data is written as `<...` (still valid JSON), so data cannot open or close a block.

## Decisions

- `PART2_DEBRIEF` is off by default (review change; the plan said on): it costs two extra calls per conversation and the 60 s part limit is tight.
- `dealbreakers` are not sent to the debrief (privacy decision from review), only the public fields and the `ask` tier.
- The model fills a model without bounds (`_Draft`); `interest` is clamped to 1-5 in code, because constrained decoding drops `ge`/`le`. Evidence turns outside the transcript, duplicates and beyond 5 are dropped. Free text is trimmed to 500 chars.
- `max_tokens` 2048, `effort` low, client with 20 s timeout and 1 retry. The 10 s cap in `run_for` returns early; a slow call keeps running in its thread until the client timeout ends it.
- Store: in-process, thread-safe, last 500 conversations. Not persisted.
- Logs: model, stop reason, tokens, seconds, counts. Never card or transcript text.

## Run the tests

```bash
cd backend
.venv/bin/pytest -q tests/test_agents_debrief.py
```

No live numbers yet (no API key on this machine).
