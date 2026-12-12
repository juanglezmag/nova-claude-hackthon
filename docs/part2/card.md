# Part 2: agent card (`build_card`, A1 #15)

## What exists

- `app.agents.build_card(person) -> AgentCard` (signature unchanged).
  - If `app.people.agent_card.build_agent_card` can be imported (Part 1, PR #74), it is called. Part 1 uses Claude Haiku with structured output, or builds the card in code when there is no `ANTHROPIC_API_KEY` or `MOCK_LLM=1`.
  - Otherwise (before #74) the card is built in code: `summary` = display name and headline, `wants` = interests, `offers` = offers, `style` = `intro_style`, no `private_goal`, no `dealbreakers`.
  - `source="nova"` raises `ValueError` in both paths (Part 1 raises `NovaPersonError`, a `ValueError` subclass, and it propagates). `simulated` attendees get a card like anyone else.
  - Then `card.ask` = Part 1's `ask` (if any) + `ask_items(person, card.private_goal)`, deduplicated, at most 6. When `Person.extra["ask"]` gives nothing, the vault's ask items are used instead (below). Only when `AgentCard` has the `ask` field.
  - Last, `card_guard.guard_card` removes the private goal's wording from the public fields (below).
- `app.agents.card_guard`:
  - `guard_card(card, name, headline)`: drops `wants`, `offers` and `ask` items that share a 5-word sequence with `private_goal` (normalised as in `ask.normalize`; sequences made only of stopwords do not count, as in `conversation.leaks`), removes such sentences from `summary`, and blanks `style` if it does. If `summary` ends up empty, it becomes a neutral one: name and headline, "Looking for: ...", "Can offer: ..." from what is left. Logs counts only. No-op when there is no goal of 5+ words.
  - `vault_ask(person_id) -> list[str]`: the text of `app.matching.vault.get(person_id).ask` (Part 3, kit-seeded for the demo cluster: R151, R170, R198 get "Hiring now" and their target companies). The import is lazy and cached; any failure or a missing entry gives `[]`.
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
- Why the guard: `conversation.leaks()` ignores goal 5-grams that are also in the public fields, so a goal copied into `wants` or `summary` could be said unflagged. The guard runs after Part 1's card, so it covers both its Claude and its in-code card.
- `Person.extra["ask"]` wins over the vault: the vault is read only when extra gives no item. The vault result is not cached here (Part 3 caches its entries and updates them after an interview); only the import is.
- `ImportError` from Part 1's module (missing, or failing to import) falls back to the in-code card; other errors (an API failure Part 1 does not handle) propagate, and the API returns 502 as today.
- Live check (three seed people with a key) not done: no `ANTHROPIC_API_KEY` on this machine.
