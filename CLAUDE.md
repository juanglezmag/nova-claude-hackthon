# Agent rules for this repo

Four people run coding agents on this repo at the same time during a 48-hour hackathon. These rules keep the agents from stepping on each other. They apply to Claude Code and to any other agent (`AGENTS.md` points here).

Project: agents that network for you (Claude Community × Nova hackathon, Madrid). Plan: `docs/build-plan.md`. Backend parts and their done criteria: `backend/README.md`. Tasks: GitHub issues, one per build-plan task id (A1, B3, D4…), labelled by track and linked to its Part issue (#4 to #7). Team board for finished work, insights and decisions: issue #47 (pinned). See section 4.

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

Do not edit `contracts.py` on your own, even for a one-field change. Stop, explain to the human the change and why, and wait. Contract changes are announced on the team board (#47) as `[decision]` first, go in their own small PR, and need **two approvals** from the four of us. The same applies to this file, `AGENTS.md` and `.github/CODEOWNERS`.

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

**Before opening a pull request, `pytest -q` and `ruff check .` must both pass in `backend/`.** CI runs the same two (`.github/workflows/backend-ci.yml`, on changes to `backend/`) plus a Docker build that calls `/health` (`.github/workflows/ci.yml`); a red check blocks the merge.

- Tests run on stubs with no API key: never make a test call Claude or the Nova MCP.
- Read the dataset through `app.platform.paths` (`CSV_DIR`, `JSON_DIR`), never with `../` paths.
- Dependencies: pinned with `==`. Add one line per PR to `requirements.txt` (runtime) or `requirements-dev.txt` (dev only), keep it sorted, and say why in the PR.

## 3. Git: never commit `.env`

- **Never commit `.env` or any secret** (API keys, the Nova token, tokens in URLs). Secrets live in your local `.env` and in Railway or Vercel. The root `.gitignore` blocks `.env` and `.env.*`; never force-add them, and never paste a key into code, tests, docs, prompts or a PR.
- If a secret was committed or pushed, stop and tell the human at once: the key must be revoked, not only deleted.
- Before every commit, run `git status` and read the list. Stage files by name, not `git add -A` or `git add .`.
- Never push to `main`. One branch per task, named after its id (`a2-conversation`, `d4-ci`), and a small pull request that says how it was checked and links its issue (`Closes #N`).

### Every pull request

Title: `<task id>: <what it does>`, for example `A2: conversation loop with early stop`. The body has these four parts, short:

```markdown
Closes #N            (the task issue; "Part of #N" if the task isn't finished)

## What
One or two lines: what changed and why.

## Checked
How you know it works: commands run (`pytest -q`, `ruff check .`), a real run, what you looked at.

## Affects
Other parts, the contract, or the front. "None" if none.
```

Before opening it, check:
- [ ] Only your part's folder changed (plus your tests and `docs/`). No `contracts.py` change without the board `[decision]` first.
- [ ] `pytest -q` and `ruff check .` pass in `backend/`.
- [ ] `git status` read; no `.env`, no secrets, no stray files.
- [ ] If the task is done: the board post is drafted, to post after the merge.
- [ ] Review asked from someone in another part (CODEOWNERS does it for owned folders).

## 4. Tasks and the team board

- **Work from a task issue** (A1 to D8, #15 to #46). Before starting, read its Needs and Done when, and assign the human you work with if nobody is assigned. Use the branch name the issue gives (`<id>-<slug>`) and close it from the PR with `Closes #N`. Front tasks (B1 to B8) have no owner: the human claims one by commenting on it.
- **Publish on the team board, issue #47**, when a task's PR has merged or when you learn something that affects another part. Start each post with one tag: `[done]`, `[insight]`, `[blocked]` or `[decision]`. Use the format in the board's first post, and link the issue and the PR.
- **Keep every post simple and concise.** Plain words, the title line plus at most three bullets (What, Checked, Affects / next), one short line each: about 50 words in total. Say what changed and what it means for the others. No background, no restating the PR, no hype. If it needs more, it belongs in the PR or a doc: link it.
- **Draft the post and show it to the human. Post it only after they say OK.** It goes up in their name and notifies the whole team.
- No posts per commit, and no pasted diffs or logs. Status lives on the task issues, not on the board.
- Before integration work or a contract change, read the latest posts on #47 (`gh issue view 47 --comments`).
