# Backend v1: agents that network for you

**Goal for Saturday 12:00:** one preconfigured event (Claude Community x Nova Hackathon). A person uploads a CV and interests; their agent talks to other attendees' agents; a match classifier says match or no match for each; at least one candidate comes from Nova Recruiter through its MCP.

```
cd backend
python3.12 -m venv .venv && source .venv/bin/activate   # Python 3.12; macOS's python3 (3.9) cannot install `mcp`
pip install -r requirements-dev.txt                      # runtime + pytest and ruff (pinned)
cp .env.example .env                                     # fill in your own key; never commit it
uvicorn app.main:app --reload --env-file .env            # http://localhost:8000/docs
pytest -q && ruff check .                                # CI runs both on every pull request
# Backend and front together, one command (from the repo root): scripts/dev.sh [--mock]
```

- **Dataset:** read it through `app.platform.paths` (`CSV_DIR`, `JSON_DIR`), never with `../` paths, so the same code works in the Docker image.
- **Docker** builds from the repo root so the image includes the kit: `docker build -f backend/Dockerfile -t api .`
- **Railway:** leave the service's Root Directory empty (repo root); `railway.toml` points it at `backend/Dockerfile` and `/health`.

The skeleton already runs end to end with stubs. Each part replaces only its own stubs and keeps the signatures in `app/contracts.py`. Nobody edits another part's folder; contract changes are announced on the team board (#47) first and need two approvals (see `CLAUDE.md`).

## The four parts

| Part | Owner | Folder | Owns | Public functions (do not change the signatures) |
|---|---|---|---|---|
| 1. People data | @juanglezmag | `app/people/` | CV parsing, interests, dataset seed, **Nova MCP** | `parse_cv`, `person_from_upload`, `load_event_attendees`, `search_nova` |
| 2. Agents | @ZhengJinFa168 | `app/agents/` | Agent card from a person, agent-to-agent conversation | `build_card`, `converse` |
| 3. Matching and interview | @alvarotorro | `app/matching/`, `app/interview/` | Pre-filter, judge, match rule, eval set; video or audio interview | `shortlist`, `judge`, `decide`, `intro_from_media` |
| 4. Platform | @emiliomolinaroman | `app/main.py`, `app/platform/` | API, store, pipeline, streaming, deploy, CI | endpoints, `pipeline.run` |

Data flows one way: **Part 1** produces `Person` → **Part 2** produces `AgentCard` and `Conversation` → **Part 3** produces `Candidate`, `Verdict` and `MatchResult` → **Part 4** stores, orchestrates and streams.

## Part 1. People data
- **Tonight:** connect the Nova MCP (staging account, Growth plan with the test card), list its tools, run one search by description, and write the returned fields in `docs/nova-mcp.md`. Find out how the backend can authenticate (token in the MCP URL, OAuth, or header).
- **Tonight:** `load_event_attendees`: pick about 30 people from `kit_hackathon_networking` for this event (Madrid, 25 to 44, go to events). Build `cv_text` from `trayectoria` and `historial_laboral`, `interests` from P10 and P11, `offers` from P22. Keep P12 and P25 in `extra` for Part 2.
- **Saturday 9:00:** `search_nova(query, limit)`: call the MCP (`search_create`, then `search_results`) and map each profile to `Person(source="nova")`. Order of attempts: Python MCP client against the server URL; if auth blocks it, Claude Messages API with the MCP connector; last resort, a JSON export made from Claude Code and loaded from file.
- **Never** call campaign or message tools on staging.
- **Done when:** `search_nova("senior product people in Madrid fintech")` returns real anonymised profiles, and a real CV PDF goes through `parse_cv`.

## Part 2. Agents
- **Tonight:** `build_card` with Claude (structured output into `AgentCard`). Fill `private_goal` and `dealbreakers` from the person's data; they are never shown to the other agent.
- **Saturday 9:00:** `converse(a, b, max_turns=8, on_turn)`: two agents, each with its own card as system prompt, alternate short turns, stop early when both have what they need. Call `on_turn` for every turn. Record model and tokens.
- **Design against:** polite agents agreeing on everything. Each agent must ask at least one concrete question and say no when a dealbreaker shows up.
- **Done when:** `converse` on two dataset people prints a natural 6 to 8 turn conversation in under 30 seconds, and a clearly bad pair ends with a polite no.

## Part 3. Matching
- **Tonight:** `judge(conv, a, b)` with Claude into `Verdict` (value for each side 0 to 5, dealbreaker hit, evidence quotes, first question, reasons). Include one low-score example in the prompt.
- **Tonight:** label about 30 dataset pairs as match or no match in `eval/pairs.json` (ask someone from Part 1 or 4 to label too, blind).
- **Saturday 9:00:** `shortlist(me, pool, k)`: one cheap call over compact cards (or a scored heuristic) that returns k candidates with a reason. Tune `MATCH_THRESHOLD` and the rule in `decide` on the labelled pairs. `decide` stays plain code so it is testable.
- **Saturday 11:00:** `eval/run_eval.py` prints accuracy of: attribute match vs one call over both profiles vs agent conversation plus judge.
- **Interview (`app/interview/`):** `intro_from_media(media, mime)` turns a short video or audio intro into a transcript and a speaking style (`IntroResult`). The API already exposes `POST /profiles/{id}/intro`, which saves it on the person and rebuilds the agent card, so Part 2 only reads `intro_transcript` and `intro_style`. Keep it optional; budget about 5 EUR per interview. Priority after the judge and the match rule.
- **Done when:** the classifier gets most labelled pairs right and the eval prints its table, and a 30-second recording changes the agent card.

## Part 4. Platform
- **Tonight:** deploy this skeleton to Railway (repo root, `railway.toml`, env from `.env.example`), share the URL. CI: ruff and pytest in `.github/workflows/backend-ci.yml`, Docker build and `/health` in `.github/workflows/ci.yml`.
- **Tonight:** run conversations in parallel in `pipeline.run` (thread pool or asyncio, at most 5 at a time) without changing the parts' signatures.
- **Saturday 9:00:** persistence (SQLite on a Railway volume, same `Store` interface), cache of seeded conversations, token and time logging per run, `/matches/{id}/request|accept|decline` with a cap of 4 pending per person.
- **Saturday 10:30:** integration: swap stubs for real parts one by one, `pytest` green after each.
- **Done when:** the deployed URL runs a full live run for a new profile and streams every event.

## Saturday morning integration

| Time | Step |
|---|---|
| 9:00 to 10:30 | Each part finishes its functions with its own tests, merged to `main` behind the same signatures |
| 10:30 | Part 4 runs `pipeline.run` with real Part 1 seed and real Part 2 cards |
| 11:00 | Real conversations and real judge for one live profile |
| 11:30 | Nova candidate included in the run |
| 12:00 | Deployed: upload a CV, watch the agents talk, get match or no match. Then the front connects |

## Rules
- Small pull requests into `main`, reviewed by someone from another part.
- Secrets only in Railway and in your local `.env`. Never commit `.env` (the root `.gitignore` blocks it).
- Dependencies: pinned with `==` in `requirements.txt` (runtime) and `requirements-dev.txt` (pytest, ruff). One new line per PR, sorted.
- Agent rules for Claude Code and other coding agents: root `CLAUDE.md`.
- Prompts live in files inside your folder (`prompts/*.md`), so changes are visible in review.
- Models: `claude-haiku-5-5` for cards and shortlist, `claude-sonnet-5-5` for agents and judge, unless the eval says otherwise.
