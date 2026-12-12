<p align="center">
  <img src="web/app/icon.svg" alt="Beforehand logo" width="120">
</p>

<h1 align="center">Beforehand</h1>

<p align="center"><strong>Agents meet before you do.</strong></p>

<p align="center">
  <a href="https://github.com/juanglezmag/nova-claude-hackthon/actions/workflows/backend-ci.yml"><img src="https://github.com/juanglezmag/nova-claude-hackthon/actions/workflows/backend-ci.yml/badge.svg" alt="backend CI"></a>
  <a href="https://github.com/juanglezmag/nova-claude-hackthon/actions/workflows/web-ci.yml"><img src="https://github.com/juanglezmag/nova-claude-hackthon/actions/workflows/web-ci.yml/badge.svg" alt="web CI"></a>
  <a href="https://github.com/juanglezmag/nova-claude-hackthon/actions/workflows/ci.yml"><img src="https://github.com/juanglezmag/nova-claude-hackthon/actions/workflows/ci.yml/badge.svg" alt="docker CI"></a>
</p>

<p align="center">
  <a href="https://nova-agent-networking.vercel.app">Live web</a> ·
  <a href="https://api-production-710ac37b.up.railway.app/health">API health</a> ·
  <a href="docs/pitch/">Pitch slides</a>
</p>

---

## What it is

Beforehand is a job fair where your agent does the first round for you. Candidates join with a CV or by connecting their own AI assistant, and each company at the fair has a stand with its own agents (HR and the teams). Before the fair, your agent talks to every stand's agent. When both sides say yes, you get a reserved time at the stand and a short brief: why you fit and a first question to ask.

<p align="center">
  <img src="docs/e2e/b15-ui/fair-d.jpg" alt="The fair page: the three steps and the companies with a stand" width="720">
</p>

## How it works

1. **Join.** Upload a CV (PDF or text), or connect your own AI assistant to the platform through an MCP connector URL, so it can fill in your profile and follow your intros.
2. **Interview.** A short interview, by voice (Gemini Live over LiveKit, in a separate worker) or by text. Claude writes a card from what you said, with three tiers: **public**, **say if asked** and **private**. You review the card before it is saved.
3. **Agents talk first.** Your agent talks to each stand's agent. It speaks from your public items and may use the say-if-asked items when asked; it never sees your private items. At a company, the hiring agent can route you to the right team agent.
4. **A trusted mediator scores the fit.** Claude, as mediator, is the only reader of private items. One call reads them and returns numbers only; a second call writes the brief from public data only.
5. **Rules in code, not in the prompt.** A match needs no explicit "no" from the scorer, no dealbreaker hit, enough value for each side and a minimum score. An intro needs a double yes. Nobody receives more than 4 pending requests at once.
6. **Meet at the stand.** After the double yes the meeting gets a time and, for a company, its stand as the place.
7. **You choose what to reveal.** Once the meeting is confirmed, each person picks which private items, if any, to show the other.

```mermaid
flowchart LR
    J["Join: CV or own assistant"] --> I["Interview: voice or text"]
    I --> C["Card: public / say if asked / private"]
    C --> T["Agents talk (no private items)"]
    T --> M["Mediator (Claude) reads private items, scores"]
    M --> R{"Rules in code"}
    R -->|double yes| S["Meeting at the stand"]
    S --> V["Each side chooses what to reveal"]
    R -->|no or dealbreaker| X["No intro"]
```

## Use of Claude

| Where | Model | What it does |
|---|---|---|
| Agent conversation (`backend/app/agents/conversation.py`) | Sonnet (`claude-sonnet-5-5`) | One call per turn, structured output (text and decision) |
| Mediator scorer (`backend/app/matching/mediator.py`) | Sonnet | Reads private items, returns scores only |
| Brief writer (`mediator.py`) | Sonnet for matches, Haiku for a "no" | Writes reasons and a first question from public data |
| Shortlist (`backend/app/matching/shortlisting.py`) | Haiku (`claude-haiku-5-5`) | Picks who each agent should talk to, with a heuristic fallback |
| Interview card writer (`backend/app/interview/writer.py`) | Sonnet | Drafts the three-tier card from the interview |
| Text interview (`backend/app/interview/routes.py`) | Haiku | Short reaction to each answer |
| Debrief, agent card, organiser invites (`agents/debrief.py`, `people/agent_card.py`, `people/invites.py`) | Haiku | Small structured tasks |

`PART3_MODEL` overrides the matching and interview model for cheap runs.

How the code keeps it safe:

- **Structured outputs.** Every call goes through `messages.parse` with a Pydantic schema. A refusal, a cut by `max_tokens` or an unparseable answer is an error, never a guess (`backend/app/matching/claude_client.py`).
- **Code checks the model.** Card evidence must be a literal excerpt of what the person said, and anything sensitive is forced to the private tier (`backend/app/interview/card.py`).
- **Leak filter.** Any brief text that states a private item is dropped before it is shown (`backend/app/matching/leak.py`). Each agent turn is also checked against the speaker's private goal (`conversation.py`).
- **Prompt injection.** A card can be third-party text (a CV, or a profile written by someone's own assistant), so it is cleaned before the model sees it: lengths capped, prompt-like tags, role markers and instruction-like sentences removed (`backend/app/agents/card_guard.py`). The other agent's words arrive inside tags and are treated as data; data put in the mediator's prompts has its angle brackets neutralised. Named red-team attacks live in `backend/app/agents/redteam.py`.

## Architecture

- **Backend:** FastAPI, Python 3.12, on Railway (`backend/Dockerfile`, `railway.toml`).
- **Voice worker:** a second process with its own image (`backend/Dockerfile.worker`), Gemini Live on LiveKit. Setup: [`docs/part4-voice-worker.md`](docs/part4-voice-worker.md).
- **Web:** Next.js in `web/`, on Vercel.
- **People data:** Nova Recruiter MCP client in `backend/app/people/` ([`docs/nova-mcp.md`](docs/nova-mcp.md)).
- **Bring your own agent:** an MCP server in `backend/app/platform/mcp_server.py` ([`docs/part4-mcp-connector.md`](docs/part4-mcp-connector.md)).

| Part | Folder | Owner |
|---|---|---|
| 1. People data and Nova MCP | `backend/app/people/` | [juanglezmag](https://github.com/juanglezmag) |
| 2. Agents | `backend/app/agents/` | [ZhengJinFa168](https://github.com/ZhengJinFa168) |
| 3. Matching and interview | `backend/app/matching/`, `backend/app/interview/`, `eval/` | [alvarotorro](https://github.com/alvarotorro) |
| 4. Platform | `backend/app/main.py`, `backend/app/platform/`, CI, Docker, Railway | [emiliomolinaroman](https://github.com/emiliomolinaroman) |
| Web | `web/` | the team |

## Run locally

```bash
scripts/dev.sh           # backend :8000 + front :3000
scripts/dev.sh --mock    # force MOCK_PARTS=all (no API key needed)
```

The first run creates `backend/.venv` (python 3.12, with `uv` if installed, otherwise `pip`), installs `requirements-dev.txt` and runs `npm ci` in `web/`. If `backend/.env` exists it is passed to uvicorn (the script never reads or prints it); if not, the backend runs with `MOCK_PARTS=all`. The front gets `NEXT_PUBLIC_API_URL=http://localhost:8000`. When `/health` and the front answer, it prints both URLs. Ctrl-C stops both.

Environment variables, from `backend/.env.example` (copy it to `backend/.env` and fill in your own values; never commit it):

`ANTHROPIC_API_KEY`, `NOVA_MCP_URL`, `NOVA_MCP_TOKEN`, `ALLOWED_ORIGINS`, `MOCK_PARTS`, `DB_PATH`, `SEED_MODE`, `UNOWNED_ANSWER`, `PAIR_CACHE`, `REPLAY_TURN_DELAY_MS`, `MAX_TURNS`, `PAIR_CACHE_TTL_H`, `MCP_ALLOWED_HOSTS`, `MCP_ALLOWED_ORIGINS`, `PUBLIC_API_URL`.

The voice interview needs more (`LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`, `GOOGLE_API_KEY`, `WORKER_TOKEN`, `API_BASE_URL`): see [`docs/part4-voice-worker.md`](docs/part4-voice-worker.md). Without them the web falls back to the text interview.

Tests and lint, in `backend/`: `pytest -q` and `ruff check .`. Tests run on stubs and never call Claude or Nova.

## Evaluation

The matching eval (four methods, from attributes only up to the full pipeline, on a labelled set of pairs) is described in [`docs/part3/README.md`](docs/part3/README.md), with its caveats: small n, positives chosen by the team, labels by one person, and a threshold changed after measuring. The result tables there are still marked pending; we quote no numbers here.

## Team

Built for the Claude Community x Nova hackathon, Madrid, December 2026.

- [juanglezmag](https://github.com/juanglezmag): people data and Nova MCP
- [ZhengJinFa168](https://github.com/ZhengJinFa168): agents
- [alvarotorro](https://github.com/alvarotorro): matching and interview
- [emiliomolinaroman](https://github.com/emiliomolinaroman): platform

## More docs

- [`docs/build-plan.md`](docs/build-plan.md): the plan and task ids
- [`backend/README.md`](backend/README.md): backend parts and their done criteria
- [`docs/part3/README.md`](docs/part3/README.md): matching, interview and eval
- [`docs/pitch/`](docs/pitch/): pitch slides
- [`CLAUDE.md`](CLAUDE.md): rules for the coding agents on this repo
