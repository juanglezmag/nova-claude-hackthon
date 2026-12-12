# Part 2: agent card (`build_card`, A1 #15)

## What exists

- `app.agents.build_card(person) -> AgentCard` (signature unchanged).
  - If `app.people.agent_card.build_agent_card` can be imported (Part 1, PR #74), it is called. Part 1 uses Claude Haiku with structured output, or builds the card in code when there is no `ANTHROPIC_API_KEY` or `MOCK_LLM=1`.
  - Otherwise (before #74) the card is built in code: `summary` = display name and headline, `wants` = interests, `offers` = offers, `style` = `intro_style`, no `private_goal`, no `dealbreakers`.
  - `source="nova"` raises `ValueError` in both paths (Part 1 raises `NovaPersonError`, a `ValueError` subclass, and it propagates). `simulated` attendees get a card like anyone else.
  - Then `card.ask` = Part 1's `ask` (if any) + `ask_items(person, card.private_goal)`, deduplicated, at most 6. Only when `AgentCard` has the `ask` field. `build_card` never reads the vault: the stored card carries no vault data.
  - Last, `card_guard.guard_card` removes the private goal's wording from the public fields (below).
- `app.agents.card_guard`:
  - `guard_card(card, name, headline)`: drops `wants`, `offers` and `ask` items that share a 5-word sequence with `private_goal` (normalised as in `ask.normalize`; sequences made only of stopwords do not count, as in `conversation.leaks`), removes such sentences from `summary`, and blanks `style` if it does. Then `drop_boundary_grams` joins the fields in `conversation._public_text`'s order (summary, style, wants, offers, ask, single spaces) and, while a goal 5-gram spans two fields, drops the last field it touches (an item, or `style` blanked). If `summary` ends up empty, it becomes a neutral one: name and headline, then "Looking for: ... Can offer: ..." or, for a Spanish card, "Busca: ... Ofrece: ..." (`language()`: more Spanish-only than English-only stopwords in headline, style, wants, offers; a tie is English). Logs counts only. No-op when there is no goal of 5+ words.
  - `vault_ask(person_id, private_goal="", wants=()) -> list[str]`: the text of `app.matching.vault.get(person_id).ask` (Part 3, kit-seeded for the demo cluster), minus items that can hint at one of the entry's secrets: not of the `ask` tier, same category as a secret, a `goal` item when the entry has a `job_change` or any `goal` secret (target companies would show the job search), or text carrying a secret's marker. Also minus `goal` items when the card's own `private_goal` or one of its `wants` points to a job or employer change (`points_to_job_change`: whole-word, multi-word ES+EN phrases on the normalised text, `JOB_CHANGE_PHRASES`, e.g. cambiar de trabajo/sector, nuevo empleo, otra empresa, saltar a, dar el salto, moverme a, entrevista(s), buscar trabajo, dejar mi empresa, new job, switch/change jobs, move to another company, interview(s), leave my employer). This phrase check is skipped when the vault entry `is_recruiter` (interviews and job offers are a recruiter's work); a `job_change` secret still drops goal items for anyone. Neither text is logged. On the seed: R151, R170, R198 keep "Hiring now" and their target companies, also when a model-written card says "entrevistas con candidatos" or "cubrir ofertas de empleo"; R153 and R171 (job_change) get nothing; R152 (no secret) gets nothing once its card says it wants interview prep with an insider; R153's real goal ("Saltar a un SaaS más tech...") matches on its own; R172 and R023 (hiring secret) keep their target companies. The import is lazy and cached; any failure or a missing entry gives `[]`.
  - `with_vault_ask(card)`: a copy (`model_copy`) for the conversation. If the card's `ask` is empty, it is filled from `vault_ask(card.person_id, card.private_goal, card.wants)`, minus items with the goal's wording or forming a goal 5-gram with the public fields. Other fields unchanged. The card passed in is never changed.
- `app.agents.converse(a, b, max_turns, on_turn)` (signature unchanged) hands `as_data(with_vault_ask(card))` of each card to `conversation.converse` (`as_data`: see the README, "Card text is data"). `calibrate.run_pair` and `redteam.run_attack` do the same, so calibration and red-team runs test the cards production uses. So vault ask items reach only each agent's own prompt; the stored and cached card (Part 4), the mediator (Part 3, `_ask_texts` with `use_vault=False`) and the eval see the card as before #125.
- `app.agents.ask`:
  - `ask_items(person, private_goal="") -> list[str]` cleans `person.extra["ask"]`: a list, or a single string. Items can be strings, dicts with a `"text"` key, or objects with a `text` attribute (Part 3's interview confirm step). Anything else is ignored. Each item is stripped, whitespace collapsed, cut to 200 chars; empty ones dropped; deduplicated ignoring case, accents and punctuation; at most 6. An item that equals or contains `private_goal` (same normalization) is dropped.
  - `clean_items(items, private_goal="")` and `normalize(text)`: the same rules, reused by `build_card` for the merge.

## How to run

```bash
cd backend
.venv/bin/pytest -q tests/test_agents_card.py tests/test_agents_vault_ask.py
```

Tests replace Part 1's module through `sys.modules` (a fake, or `None` to hide it), so they run the same before and after #74. A fixture swaps `app.agents.AgentCard` for a model with and without `ask`, so both branches are tested before and after #78. No network.

## Env vars

None in Part 2. Part 1's `build_agent_card` reads `ANTHROPIC_API_KEY` and `MOCK_LLM`.

## Decisions

- The `ask` tier never carries `private_goal`: items that contain it are dropped in code. Part 1's own `ask` items go through the same filter.
- Part 1's card comes first in the merge, so its items win the cap of 6.
- Why the guard: `conversation.leaks()` ignores goal 5-grams that are also in the public fields, so a goal copied into `wants` or `summary` could be said unflagged. The guard runs after Part 1's card, so it covers both its Claude and its in-code card.
- Vault ask items live only in the conversation copies, not in `build_card` (#125 put them in the stored card: R153's target companies reached its prompt and could reveal its job search to recruiter R151; `leaks()` only checks `private_goal`; the mediator's no-vault baseline and Part 4's card cache, keyed without the vault, saw them).
- A non-empty card `ask` (Person.extra or Part 1) wins over the vault: the vault is read only when it is empty. The vault result is not cached here (Part 3 caches its entries and updates them after an interview); only the import is.
- A vault item is dropped when in doubt (any of the four hint rules). The marker rule is an extra over the review's two rules: cheap and it catches free-text ask items from the interview.
- `ImportError` from Part 1's module (missing, or failing to import) falls back to the in-code card; other errors (an API failure Part 1 does not handle) propagate, and the API returns 502 as today.
- Live check (three seed people with a key) not done: no `ANTHROPIC_API_KEY` on this machine.
- The job-change check also reads the card's `wants`, not only `private_goal`: offline (Part 1's mock card) R152's private goal is its p09 answer, which names no job change, while its wants carry "Preparar entrevistas con alguien de dentro". A want that says so plus target companies shows the search as much as a private goal would. The phrase list errs on dropping: a founder who wants "customer interviews" also loses goal items. "entrevistar" (a recruiter's verb) does not match. Recruiters (`VaultEntry.is_recruiter`) skip the phrase check, so their own wording never costs them their target companies; the cost is that a recruiter who names a job change of their own in the card keeps them (offline R198's mock card lists "Cambiar de trabajo" among its wants; its vault has no `job_change` secret). Only multi-word phrases are listed, so "salto" or "mover" alone do not match; "moverme a" and "otra empresa" can still catch a relocation or a cross-company want, and that errs on dropping too.
