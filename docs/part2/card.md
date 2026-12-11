# Part 2: agent card (`build_card`, A1 #15)

## What exists

- `app.agents.build_card(person) -> AgentCard` (signature unchanged).
  - If `app.people.agent_card.build_agent_card` can be imported (Part 1, PR #74), it is called. Part 1 uses Claude Haiku with structured output, or builds the card in code when there is no `ANTHROPIC_API_KEY` or `MOCK_LLM=1`.
  - Otherwise (before #74) the card is built in code: `summary` = display name and headline, `wants` = interests, `offers` = offers, `style` = `intro_style`, no `private_goal`, no `dealbreakers`.
  - `source="nova"` raises `ValueError` in both paths (Part 1 raises `NovaPersonError`, a `ValueError` subclass, and it propagates). `simulated` attendees get a card like anyone else.
  - Then `card.ask` = Part 1's `ask` (if any) + `ask_items(person, card.private_goal)`, deduplicated, at most 6. Only when `AgentCard` has the `ask` field (contract PR #78); without it the card is returned as is.
- `app.agents.ask`:
  - `ask_items(person, private_goal="") -> list[str]` cleans `person.extra["ask"]`: a list, or a single string. Items can be strings, dicts with a `"text"` key, or objects with a `text` attribute (Part 3's interview confirm step). Anything else is ignored. Each item is stripped, whitespace collapsed, cut to 200 chars; empty ones dropped; deduplicated ignoring case, accents and punctuation; at most 6. An item that equals or contains `private_goal` (same normalization) is dropped.
  - `clean_items(items, private_goal="")` and `normalize(text)`: the same rules, reused by `build_card` for the merge.

## How to run

```bash
cd backend
.venv/bin/pytest -q tests/test_agents_card.py
```

Tests replace Part 1's module through `sys.modules` (a fake, or `None` to hide it), so they run the same before and after #74. A fixture swaps `app.agents.AgentCard` for a model with and without `ask`, so both branches are tested before and after #78. No network.

## Env vars

None in Part 2. Part 1's `build_agent_card` reads `ANTHROPIC_API_KEY` and `MOCK_LLM`.

## Decisions

- The `ask` tier never carries `private_goal`: items that contain it are dropped in code. Part 1's own `ask` items go through the same filter.
- Part 1's card comes first in the merge, so its items win the cap of 6.
- `ImportError` from Part 1's module (missing, or failing to import) falls back to the in-code card; other errors (an API failure Part 1 does not handle) propagate, and the API returns 502 as today.
- Live check (three seed people with a key) not done: no `ANTHROPIC_API_KEY` on this machine.
