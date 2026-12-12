
## Tools (E2)

`submit_profile` (public items plus `ask`; no secrets are stored in this version), `start_matching` (with Nova; a busy server gives a retry message), `get_run(run_id)` (own runs only: someone else's id answers "run not found"), `get_my_brief` (own results, best first; text from other attendees is labelled as data). Flow: `get_event`, show the user the draft, `submit_profile`, `start_matching`, `get_run` until done, `get_my_brief`. When Part 1 ships `people.person_from_agent` (issue #162) the tool uses it; Part 3's `card_from_agent` (#161) is not wired yet. `POST /profiles/agent` and rotation answer with `Cache-Control: no-store`, retry a clashing id, and return 429 beyond 200 profiles that never sent a card.
