# Agent rules for this repo

Four people run coding agents on this repo at the same time during a 48-hour hackathon. These rules keep the agents from stepping on each other. They apply to Claude Code and to any other agent (`AGENTS.md` points here).

Project: agents that network for you (Claude Community × Nova hackathon, Madrid). Plan: `docs/build-plan.md`. Backend parts and their done criteria: `backend/README.md`. Tasks: GitHub issues, one per build-plan task id (A1, B3, D4…), labelled by track and linked to its Part issue (#4 to #7).

## 1. Ownership: edit only your part's folder

Ask the human you are working with which part they own before you change code, unless they already said.

| Part | Owner | You may edit |
|---|---|---|
| 1. People data and Nova MCP | @juanglezmag | `backend/app/people/` |
| 2. Agents | @ZhengJinFa168 | `backend/app/agents/` |
| 3. Matching and interview | @alvarotorro | `backend/app/matching/`, `backend/app/interview/`, `eval/` |
| 4. Platform | @emiliomolinaroman | `backend/app/main.py`, `backend/app/platform/`, CI, Docker, Railway, requirements |
| Front (B tasks) | nobody yet | `web/`: ask the team before creating it |

- Outside your part's folder you may only add tests for your own functions in `backend/tests/` and notes in `docs/`.
- If the fix belongs in someone else's folder, do not make it. Tell the human what is needed and who owns it (`.github/CODEOWNERS`), so they can open an issue or message that person.
- Keep the public function signatures listed in `backend/README.md`. Replace your stubs; do not rename or re-shape them.

### If a change touches `backend/app/contracts.py`: stop and ask

Do not edit `contracts.py` on your own, even for a one-field change. Stop, explain to the human the change and why, and wait. Contract changes are announced to the team first, go in their own small PR, and need **two approvals** from the four of us. The same applies to this file, `AGENTS.md` and `.github/CODEOWNERS`.

## 2. Commands

Python 3.12 (`.python-version`). macOS's default `python3` is 3.9 and cannot install `mcp`.

```bash
cd backend
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt          # pinned runtime deps + pytest and ruff
cp .env.example .env                         # then fill in your own values
uvicorn app.main:app --reload --env-file .env   # http://localhost:8000/docs
pytest -q                                    # tests
ruff check .                                 # lint (real errors only, see ruff.toml)
```

**Before opening a pull request, `pytest -q` and `ruff check .` must both pass in `backend/`.** CI (`.github/workflows/ci.yml`) runs the same two plus a Docker build that calls `/health`; a red check blocks the merge.

- Tests run on stubs with no API key: never make a test call Claude or the Nova MCP.
- Read the dataset through `app.platform.paths` (`CSV_DIR`, `JSON_DIR`), never with `../` paths.
- Dependencies: pinned with `==`. Add one line per PR to `requirements.txt` (runtime) or `requirements-dev.txt` (dev only), keep it sorted, and say why in the PR.

## 3. Git: never commit `.env`

- **Never commit `.env` or any secret** (API keys, the Nova token, tokens in URLs). Secrets live in your local `.env` and in Railway or Vercel. The root `.gitignore` blocks `.env` and `.env.*`; never force-add them, and never paste a key into code, tests, docs, prompts or a PR.
- If a secret was committed or pushed, stop and tell the human at once: the key must be revoked, not only deleted.
- Before every commit, run `git status` and read the list. Stage files by name, not `git add -A` or `git add .`.
- Never push to `main`. One branch per task, named after its id (`a2-conversation`, `d4-ci`), and a small pull request that says how it was checked and links its issue (`Closes #N`).
