# Part 2 · A2 grounding check (#16)

Build plan §0 weak point: "Agents invent things: every claim must trace to the card". This checks each agent turn in code.

## What exists

- `backend/app/agents/grounding.py`
  - `claims(text) -> list[str]`: the checkable claims of one turn, conservative (precision over recall):
    - numbers with context: years (`8 años`, `10 years`), amounts with a currency or k/M (`500k€`, `$2M`, `2.000 euros`, `3 millones`), percentages (`20%`, `30 percent`), counts (`3 startups`, `12 engineers`). Bare numbers, times (`10:30`) and minutes/hours are ignored.
    - proper names: capitalised words, or runs of them joined by `de`/`del`/`of` (`Banco de España`), that are not the first word of a sentence and not in a small ES + EN common-word list (pronouns, greetings, yes/no, titles, CTO/CEO/MVP/SaaS style acronyms, LinkedIn/email). Days, months and cities are claims like any other.
  - `unsupported(text, card, context_texts) -> list[str]`: the claims backed neither by the speaker's public card fields (`summary`, `wants`, `offers`, `style`, `ask`), nor by `context_texts` (the other agent's earlier turns: repeating the other side is fine), nor by the event name and city (both are in the agent's prompt). Matching is on normalised text (lowercase, accents and punctuation stripped). A name is backed when every word of it is; a number when its value is (500k = 500000 = 500.000; `three` = 3; a card's `500k` also backs a plain `500`). `private_goal` and `dealbreakers` are never read: they are not in the prompt, so a claim only they back is unsupported.
  - `flags_for(conv_id) -> int`: unsupported claims left in the final turns of a conversation (0 if unknown or grounding was off). Thread-safe, bounded to the last 2000 conversations.
- `conversation.converse`: after the leak check and before `on_turn`, every own-agent turn is checked (a turn replaced by the neutral line is not). The per-conversation log line gains `grounding=<mode> grounding_flags=N grounding_regens=M`. No claim text is logged.
- `calibrate.py`: a `grounding` column (flags per conversation), no pass/fail target.
- `backend/tests/test_agents_grounding.py`: 28 offline tests (claims and unsupported in ES and EN, the three modes, the time guard, the store, calibrate alignment).

## Env vars

| Var | Default | Effect |
|---|---|---|
| `PART2_GROUNDING` | `flag` | `flag`: count only, no extra call. `regen`: a flagged turn is regenerated once (below). `off`: no check, nothing recorded. Unknown values mean `flag`. |

`regen`: only if at least 10 s of the conversation deadline remain. The same system prompt and messages are sent again with one extra line appended to the last user message (outside any `<other_agent>` block): `[grounding] Only state facts that are in your card; remove: <claims>. Rewrite your turn with the same intent.` The second result is kept (text and decision), goes through the leak check again, and what is still unsupported is counted. If the second call fails, the first version is kept. Tokens of both calls are summed. `on_turn` still runs once per final turn; the other agent only ever sees the final version.

## Run it

```bash
cd backend
.venv/bin/pytest -q tests/test_agents_grounding.py
PART2_GROUNDING=regen .venv/bin/python -m app.agents.conversation R151 R153 --env-file .env
.venv/bin/python -m app.agents.calibrate --env-file .env            # see the grounding column
```

## Decisions not in the plan

- The event name and city count as support: they are in every agent's system prompt.
- Claims that share a word with `private_goal` or a dealbreaker are left out of the regen instruction's list (they are still counted), and if none is left the line says "remove: anything that is not in your card". So no private text enters a prompt, retries included.
- `flags_for` counts claims, not turns; in `regen` it counts what remains after the second try.
- Default is `flag` (no extra cost or latency); switch the demo to `regen` after the Saturday calibration if the grounding column shows invented facts.
- `calibrate.RecordingClient` recognises a regen call by its marker and replaces the turn's entry (or ignores a failed regen), so its one-entry-per-turn analysis stays right.
