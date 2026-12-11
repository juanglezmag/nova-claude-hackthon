# Backend v1: agents that network for you

**Goal for Saturday 12:00:** one preconfigured event (Claude Community x Nova Hackathon). A person joins with a CV, goals and consent; their agent talks to other attendees' agents; each conversation ends in yes, yes if... or no; the person gets a brief with the top 3 to 5 people, plus people outside the room worth inviting, found live on Nova Recruiter through its MCP.

`docs/build-plan.md` is the source of truth for the product; this README is the source of truth for who builds what.

```
cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --reload    # http://localhost:8000/docs
.venv/bin/pytest -q                        # must stay green after every merge (lane verify runs it)
```

The skeleton already runs end to end with stubs. Each part replaces only its own stubs and keeps the signatures in `app/contracts.py`. Nobody edits another part's folder; contract changes are announced to the team first.

## API (section 4 of the build plan)

The event slug is `nova-claude-hackathon`. Everything works in mock mode first, so the front builds against it now.

| Method | Path | Does |
|---|---|---|
| GET | `/health` | Liveness, model names (`models.fast`, `models.smart`), `mock_llm` flag |
| GET | `/events/{slug}` | Event info and `attendee_count` |
| GET | `/events/{slug}/attendees` | Public cards: name, headline, city, goals, source. Nova profiles are not attendees |
| POST | `/events/{slug}/profiles` | Multipart: `name`, `email` (required, validated; 422 if missing or invalid), `consent` (required, must be true), `goals`, `offers`, `links` (comma or line separated), `cv` (PDF) or `cv_text`. Returns `profile_id` and `agent` |
| POST | `/profiles/{id}/intro` | Multipart `media` (video or audio). Saves transcript and style, rebuilds the agent card |
| GET / PATCH | `/profiles/{id}/agent` | Read or edit the agent card (partial JSON: `summary`, `wants`, `offers`, `style`, `private_goal`, `dealbreakers`) |
| POST | `/profiles/{id}/runs` | Start matching in the background. Returns `run_id` |
| GET | `/runs/{run_id}/stream` | SSE: `shortlist`, `turn`, `verdict`, `result`, `brief`, `done` (or `error`). Replays from the start on reconnect |
| GET | `/profiles/{id}/brief` | `Brief`: `items` (top 5 by score, low scores included: score, why, first question, conversation id, is_match) and `outside` (Nova people to invite: no conversation, no score). 404 before the first run |
| GET | `/conversations/{id}` | Full agent trace |
| POST | `/matches/{id}/request` \| `accept` \| `decline` | Double yes. `request` moves `proposed` to `requested`, and answers 409 if the other person already has 4 pending requests. `accept` and `decline` only work on `requested` |
| DELETE | `/profiles/{id}` | Remove a live attendee with their card, conversations, matches and brief (seeded profiles: 403) |

**Email:** `Person.email` is set only for live sign-ups. When a run finishes the attendee will get their brief by email (sending is built in another lane, not here). The email is private: no endpoint returns it and it is never logged.

Match ids come from the `result` events and from `store.results`; each `MatchResult` carries `id` and `status`.

## Environment (Railway variables; local copy in `.env`, never committed)

| Variable | Use |
|---|---|
| `ANTHROPIC_API_KEY` | Claude calls (Parts 2 and 3). Only on Railway and in your local `.env` |
| `NOVA_MCP_URL` | Nova Recruiter MCP server URL (staging), used by `search_nova` |
| `NOVA_MCP_TOKEN` | Credential for that MCP server |
| `ALLOWED_ORIGINS` | CORS, comma separated (the front's URL) |
| `MOCK_LLM` | `1` (default) returns canned responses; `0` calls the real models |
| `MODEL_FAST`, `MODEL_SMART` | Optional overrides of `claude-haiku-5-5` and `claude-sonnet-5-5` |

## The four parts

| Part | Owner | Folder | Owns | Public functions (do not change the signatures) |
|---|---|---|---|---|
| 1. People data | @juanglezmag | `app/people/` | CV parsing, interests, dataset seed, **Nova MCP** | `parse_cv`, `person_from_upload`, `load_event_attendees`, `search_nova` |
| 2. Agents | @ZhengJinFa168 | `app/agents/` | Agent card from a person, agent-to-agent conversation | `build_card`, `converse` |
| 3. Matching and interview | @alvarotorro | `app/matching/`, `app/interview/` | Pre-filter, judge, match rule, eval set; video or audio interview | `shortlist`, `judge`, `decide`, `intro_from_media` |
| 4. Platform | @emiliomolinaroman | `app/main.py`, `app/platform/` | API, store, pipeline, streaming, deploy, CI | endpoints, `pipeline.run` |

Data flows one way: **Part 1** produces `Person` → **Part 2** produces `AgentCard` and `Conversation` → **Part 3** produces `Candidate`, `Verdict` (with `outcome`: yes, yes_if, no) and `MatchResult` → **Part 4** stores, orchestrates, builds the `Brief` and streams.

**Nova profiles (`source="nova"`) never get an agent card or a conversation.** They are real, anonymised people who did not consent to an agent talking for them. They only appear in `Brief.outside` as people worth inviting.

## Part 1. People data
- **Tonight:** connect the Nova MCP (staging account, Growth plan with the test card), list its tools, run one search by description, and write the returned fields in `docs/nova-mcp.md`. Find out how the backend can authenticate (token in the MCP URL, OAuth, or header).
- **Tonight:** `load_event_attendees`: the seed. About 30 people from `kit_hackathon_networking` for this event (Madrid, 25 to 44, go to events). Build `cv_text` from `trayectoria` and `historial_laboral`, `interests` from P10 and P11, `offers` from P22. Keep P12 and P25 in `extra` for Part 2.
- **Baseline for Nova:** at least 10 real (anonymised) profiles imported once through the MCP (`search_create`, `search_results`) from Claude Code, exported to JSON and loaded by the seed as `Person(source="nova")`. The pipeline never builds cards for them.
- **Saturday 9:00, live in the demo:** `search_nova(query, limit)` is called once per run with the person's goals; its result fills `Brief.outside`. Map each profile to `Person(source="nova")` and put a short reason in `extra["why"]`. Order of attempts: Python MCP client against `NOVA_MCP_URL` with `NOVA_MCP_TOKEN`; if auth blocks it, Claude Messages API with the MCP connector; last resort, search the imported JSON. Returning `[]` (or raising) is safe: the brief goes out without `outside`.
- **Never** call campaign or message tools on staging.
- **Done when:** `search_nova("senior product people in Madrid fintech")` returns real anonymised profiles, a live run shows them in `Brief.outside`, and a real CV PDF goes through `parse_cv`.

## Part 2. Agents
- **Tonight:** `build_card` with Claude (structured output into `AgentCard`). Fill `private_goal` and `dealbreakers` from the person's data; they are never shown to the other agent.
- **Saturday 9:00:** `converse(a, b, max_turns=8, on_turn)`: two agents, each with its own card as system prompt, alternate short turns, stop early when both have what they need. Call `on_turn` for every turn. Record model and tokens.
- **Design against:** polite agents agreeing on everything. Each agent must ask at least one concrete question and say no when a dealbreaker shows up.
- **Done when:** `converse` on two dataset people prints a natural 6 to 8 turn conversation in under 30 seconds, and a clearly bad pair ends with a polite no.

## Part 3. Matching
- **Tonight:** `judge(conv, a, b)` with Claude into `Verdict` (value for each side 0 to 5, dealbreaker hit, evidence quotes, first question, reasons, and `outcome`: `yes`, `yes_if` or `no`). Include one low-score example in the prompt.
- **Tonight:** label about 30 dataset pairs as match or no match in `eval/pairs.json` (ask someone from Part 1 or 4 to label too, blind).
- **Saturday 9:00:** `shortlist(me, pool, k)`: one cheap call over compact cards (or a scored heuristic) that returns k candidates with a reason. Tune `MATCH_THRESHOLD` and the rule in `decide` on the labelled pairs. `decide` stays plain code so it is testable.
- **Saturday 11:00:** `eval/run_eval.py` prints accuracy of: attribute match vs one call over both profiles vs agent conversation plus judge.
- **Interview (`app/interview/`):** `intro_from_media(media, mime)` turns a short video or audio intro into a transcript and a speaking style (`IntroResult`). The API already exposes `POST /profiles/{id}/intro`, which saves it on the person and rebuilds the agent card, so Part 2 only reads `intro_transcript` and `intro_style`. Keep it optional; budget about 5 EUR per interview. Priority after the judge and the match rule.
- **Done when:** the classifier gets most labelled pairs right and the eval prints its table, and a 30-second recording changes the agent card.

## Part 4. Platform
- **Tonight:** deploy this skeleton to Railway (root `backend/`, Dockerfile, env from `.env.example`), share the URL, add CI (pytest on pull requests).
- **Tonight:** run conversations in parallel in `pipeline.run` (thread pool or asyncio, at most 5 at a time) without changing the parts' signatures.
- **Saturday 9:00:** persistence (SQLite on a Railway volume, same `Store` interface), cache of seeded conversations, token and time logging per run. The routes, the run registry (`platform/runs.py`), the brief and the double yes with the cap of 4 already exist in memory.
- **Saturday 10:30:** integration: swap stubs for real parts one by one, `pytest` green after each.
- **Done when:** the deployed URL runs a full live run for a new profile and streams every event.

## Saturday morning integration

| Time | Step |
|---|---|
| 9:00 to 10:30 | Each part finishes its functions with its own tests, merged to `main` behind the same signatures |
| 10:30 | Part 4 runs `pipeline.run` with real Part 1 seed and real Part 2 cards |
| 11:00 | Real conversations and real judge for one live profile |
| 11:30 | Live Nova search fills `Brief.outside` in the run |
| 12:00 | Deployed: upload a CV, watch the agents talk, get the brief. Then the front connects |

## Rules
- Small pull requests into `main`, reviewed by someone from another part.
- Secrets only in Railway and in your local `.env`. Never commit `.env`.
- Prompts live in files inside your folder (`prompts/*.md`), so changes are visible in review.
- Models: `claude-haiku-5-5` for cards and shortlist, `claude-sonnet-5-5` for agents and judge, unless the eval says otherwise.
