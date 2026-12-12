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
  <a href="https://getbeforehand.vercel.app">Live web</a> ·
  <a href="https://api-production-710ac37b.up.railway.app/health">API health</a> ·
  <a href="docs/pitch/">Pitch slides</a>
</p>

---

## What it is

Beforehand helps candidates decide where to spend their time at a job fair. Your agent checks roles with selected stands, explains the fit and suggests a first question. You choose whether to request a meeting. A recruiter at a staffed stand confirms the time.

The hackathon includes [simulated stands](docs/company-agents/plan.md) based on public company information. The fair lists newly joined candidates separately from preloaded demo profiles. Neither count measures attendance or paying customers.

<p align="center">
  <img src="docs/e2e/b15-ui/fair-d.jpg" alt="Earlier fair page showing the three steps and participating companies" width="720">
  <br><em>Earlier prototype. The current flow distinguishes a meeting preview from a confirmed time.</em>
</p>

## How it works

1. **Join.** Use a short form, a CV (PDF or text), Instinct or your own assistant. Review what will be public. Organisers can read agent conversations.
2. **Review the optional interview.** Answer by voice or text. Claude drafts a card. Your agent can discuss **Public** items. **Reserved** (`ask`) and **Private** (`secret`) items stay out of conversations and public briefs. If you restrict or remove an item, the reviewed public answers replace the earlier CV details used for the card.
3. **Check the shortlist.** The pipeline prioritises up to four eligible companies alongside other selected profiles. A hiring agent can route you to a team. Routing alone does not mean you spoke to the team.
4. **Score the fit.** A Claude mediator can use restricted information to assess compatibility. A separate writer prepares public reasons and a first question.
5. **Apply the decision rules.** A recommendation requires sufficient value for both sides, a minimum combined score, no dealbreaker and no rejection from the scorer. The score is a fit assessment. It carries no employer approval.
6. **Request a time.** A candidate asks for a slot at a staffed stand. A [recruiter with a company code](docs/recruiter-login.md) can confirm or decline. Stands without a code show a preview only. A preview saves no booking and contributes no confirmed meetings.
7. **Choose what to reveal.** Where sharing is available after confirmation, you select any details you want to disclose to that person. Attendance still needs to be measured at the fair.

```mermaid
flowchart LR
    J["Join"] --> C["Profile and optional interview"]
    C -->|Public| T["Shortlisted agents talk"]
    C -->|Restricted context| M["Claude assesses fit"]
    T --> M
    M --> R{"Recommendation rules"}
    R -->|No fit| X["Reason to skip"]
    R -->|Fit| B["Brief and first question"]
    B -->|Demo stand| D["Preview only"]
    B -->|Candidate requests time| Q{"Recruiter responds"}
    Q -->|Confirms| S["Meeting at the stand"]
    Q -->|Declines| N["No meeting"]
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

### Data handling

- **Structured outputs.** The matching client validates responses against a Pydantic schema and handles refusals, truncation and parsing errors (`backend/app/matching/claude_client.py`).
- **Card review.** Interview evidence must come from the speaker's answer. The server checks evidence and can restrict the visibility of items (`backend/app/interview/card.py`).
- **Disclosure controls.** Matching checks public explanations for private information (`backend/app/matching/leak.py`). Agent turns are checked against the speaker's private goal (`conversation.py`). Avoid putting sensitive information into public fields.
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

- [Five-minute rehearsal and jury questions](docs/pitch/rehearsal.md)
- [Business model and pilot assumptions](docs/business-model.md)
- [Company access and recruiter workflow](docs/recruiter-login.md)
- [`docs/build-plan.md`](docs/build-plan.md): the plan and task ids
- [`backend/README.md`](backend/README.md): backend parts and their done criteria
- [`docs/part3/README.md`](docs/part3/README.md): matching, interview and eval
- [`docs/pitch/`](docs/pitch/): pitch slides
- [`CLAUDE.md`](CLAUDE.md): rules for the coding agents on this repo
