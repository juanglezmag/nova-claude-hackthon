# MCP connector URL (Part 4, E1)

The user's own assistant (claude.ai, Claude Code, ChatGPT) joins the event through an MCP server at
`/mcp/a/<token>`.

**Connector URL.** The URL is the credential: whoever holds it can use the MCP tools of that profile, and nothing else
(it is not the edit token and opens no edit endpoint). The app never logs the path, but an edge or proxy in front of it
(Railway, a CDN) may record it in its own logs, so treat the URL like a password and do not paste it in public places.

- Issue: `POST /profiles/agent` with `{"consent": true}` creates a profile shell (no card yet) and returns
  `{profile_id, edit_token, connector_url}`. Without consent it answers 422.
- Rotate: `POST /profiles/{pid}/connector` with `X-Edit-Token` (owner only) replaces the URL; the old one answers 404
  at once. Only one connector token is live per profile, and the new URL is shown only in that response.
- Paste fallback (assistants without MCP): `POST /profiles/{pid}/agent-profile` with `X-Edit-Token` (owner only) and the
  `submit_profile` body; same validation, clipping and storage (`mcp_server.save_profile`). Errors: 403 not owner, 422 bad
  body, 429 cooldown or profile cap, 503 card build failed.
- It dies with the profile: `DELETE /profiles/{pid}` removes the token and the URL answers 404.
- Base of the URL: env `PUBLIC_API_URL`, else the request's base URL with the scheme from `X-Forwarded-Proto`.

Env: `MCP_ALLOWED_HOSTS` and `MCP_ALLOWED_ORIGINS` (comma lists) switch on DNS rebinding protection; with
`MCP_ALLOWED_HOSTS` unset a warning is logged at startup. `/health` reports `"mcp": true|false`.

## MCP tools (E2)

Flow: `get_event`, show the user the draft, `submit_profile`, `start_matching`, `get_run` until it is done, `get_my_brief`.

- `submit_profile`: public items plus `ask`; no secrets are stored in this version. Names, headlines and style are one line with control characters removed; the summary keeps line breaks. Once every 10 s per profile. Beyond `MAX_AGENT_PROFILES` (env, default 300) agent profiles with a card, new ones are refused.
- `start_matching`: also searches Nova's network (`openWorldHint`), so the brief can list people outside the room. Once every 30 s per profile; "the event is warming up" while the seed is not done; a busy server gives a retry message.
- `get_run(run_id)`: own runs only (someone else's id answers "run not found"). Status `running`, `done` or `error` (then call `start_matching` again); counts only conversations (results and errors that name the other person).
- `get_my_brief`: own results best first, plus the outside list when the run produced one. The note that the text is data comes first; the list is labelled as written by other attendees or their agents; every outgoing field is one line and clipped (name 80, headline 160, each reason and the first question 300). An empty brief says why (no run yet, last run failed, no fits).
- Shells: `POST /profiles/agent` returns 429 beyond 200 shells without a card; before answering 429 it erases the shells older than 1 h (their tokens). It and rotation answer with `Cache-Control: no-store` and retry a clashing id.
- When Part 1 ships `people.person_from_agent` (issue #162) the tool calls it with keyword arguments and keeps its `extra`; Part 3's `card_from_agent` (#161) is not wired yet.

## Intros and delete over MCP (E4)

Flow, only when the user asks: `request_intro`, `list_intros`, `respond_intro`, `delete_my_profile`. They call the same
code as the web (`app.platform.intros`, `app.main._row`, `app.platform.erase`), so the cap of 4 pending requests, the
double yes, the owner checks and the tombstone are the same rules, not copies. The connector token stands in for the edit
token: each tool acts only as the profile the URL belongs to.

- `request_intro(match_id, user_confirmed)`: `match_id` is the `match_id` that `get_my_brief` gives for each person with `match: true`. `user_confirmed` has no default: unless it is true nothing happens and the error says the user must ask in this chat. The user's own match only (someone else's is refused, as `not_party` on the web). Once every 5 s per profile; a refused call gives the slot back. If the other side already asked, it is the double yes. Description: "Call only after the user asked for this intro in this conversation."

Every output of `request_intro` and `respond_intro` starts with the same `note` and `list_label` as `list_intros`.
- `list_intros()`: sent and received, with the other person's name, headline (accepted only), status, first question, meeting and what each side revealed. The note that the text is data comes first, the list is labelled as written by others, and every field is one line and clipped (name 80, headline 160, other text 300). It leaves out the other person's internal id.
- `respond_intro(intro_id, accept, user_confirmed)`: `user_confirmed` as above, `destructiveHint` true (a decline is final, an accept opens the reveal). Only intros addressed to this user (the requester or a stranger gets "Only the person who received the request can answer it"). A decline is final. After a double yes the result is the accepted row, with `revealed_by_you` and `revealed_by_them` when any. Revealing stays on the web (`POST /intros/{id}/reveal`).
- `delete_my_profile(confirm)`: refuses unless `confirm` is true; then the same erase as `DELETE /profiles/{pid}`. `destructiveHint` is true. The connector URL answers 404 right after. If the erase fails half way the profile is already tombstoned, so the connector URL is dead and the call cannot be repeated over MCP: the error says to finish on the web with the edit token (`DELETE /profiles/{id}`, which ignores the tombstone).
