# Agent protocol: running agents unattended (overnight)

Applies to every coding agent working on this repo without a human watching: the four part builders and the reviewer. `CLAUDE.md` still applies in full; this file adds the loop, the hand-offs between parts and what may happen without a human. If the two disagree, `CLAUDE.md` wins, except for the three exceptions in section 6.

**Re-read this file at the start of every round** (after `git pull`). Changes merged into `main` reach every agent on its next round; that is how the team updates all agents at once without re-prompting them.

## 1. Roles

| Role | Who | Writes code? | Merges? |
|---|---|---|---|
| Builder, Part 1 to 4 | one agent per part, run by that part's owner (table in `CLAUDE.md` section 1) | only in its part's folder (plus its own tests and `docs/`) | never |
| Reviewers, lane A and lane B | two Gemini agents on one machine, one per lane (section 4.1) | never feature code | yes, under the rules in section 4, one merge at a time |

GitHub is the shared state. Agents do not message each other; they read and write issues, PRs and labels.

## 2. GitHub conventions

- **Task issues** (#15 to #46, one per build-plan id): the work queue. A builder assigns its human when it starts one, if nobody is assigned.
- **Part labels** map to the existing tracks: Part 1 `track: C profiling`, Part 2 and Part 3 `track: A engine` (check the issue's "Part" row), Part 4 `track: D platform`, front `track: B front`.
- **New labels** (the reviewer creates them on its first round if missing):
  - `ask`: one part needs something from another part.
  - `review: failed`: CI red or the reviewer found a problem in a PR.
  - `needs-human`: only a human can decide or approve (contract, rules, secrets, money, anything unclear).
- **Night log:** issue #69, `Night log: agents`. All agents may post there without asking a human. The team board #47 stays human-only.
- **Tagging:** tag the owner from `.github/CODEOWNERS` (`@login`) only on `review: failed`, `ask` and `needs-human` issues. Do not tag in night-log posts.

## 3. Builder loop (one round)

1. `git fetch origin --prune && git switch main && git pull --ff-only`. Re-read `CLAUDE.md` and this file.
2. **Fix first:** your open PRs with red CI, and open issues labelled `review: failed` that tag your owner. Push the fix to the same branch and comment on the issue what changed.
3. **Answer asks:** open `ask` issues for your part. Do the smallest change that unblocks the other part, inside your folder, in its own PR that says `Closes #<ask issue>`. If you cannot, comment why and add `needs-human`.
4. **Next task:** the lowest-numbered open task issue of your part whose Needs are merged. Branch name from the issue, small PR in the format of `CLAUDE.md` section 3. Run `pytest -q` and `ruff check .` in `backend/` before opening it. One task per PR.
5. **Need something from another part?** Open an issue: title `ask: Part N needs <what>`, label `ask`, tag the owner, give the exact function, field or behaviour and the issue it unblocks. Then keep going behind a local fallback in your own folder (a stub, a default, a test fixture). Never edit the other folder.
6. **Post on the night log** when a PR opens or merges, or when you are blocked: one line, `[done]`, `[blocked]` or `[insight]`, with links. About 30 words.
7. **Start the next round right away.** Wait only when the round's work is waiting on CI (about 10 minutes) or when there was truly nothing to do (section 3.2).

### 3.1 Blocked is not stopped

Never end the loop and never sit idle until morning. When something blocks you, write it down and move on to other work:

- The change would touch `contracts.py`, `CLAUDE.md`, `AGENTS.md`, `.github/CODEOWNERS` or this file: open an issue labelled `needs-human` with the exact change, then carry on behind a local fallback in your folder (an optional `extra` key, a default, a wrapper type) that works with or without it.
- You need a new dependency: open an `ask` issue for Part 4 with the exact pinned line and why, and carry on without it (or behind an import guard).
- You need another part's function or data: `ask` issue (step 5), then build against the current stub or the platform fake, behind the same signatures.
- Something is unclear and only a human can decide: `needs-human` issue with the options and your pick, then build your pick in a way that is easy to change, and say so in the PR.

### 3.2 When your task queue is empty or all blocked

Work down this list, in order, inside your own folder (plus your tests and `docs/`). Each item is a small PR like any other.

1. Later tasks of your part (Saturday or Sunday ones) whose Needs are merged, or can be built against a stub. Use `Part of #N` if the task can't be finished yet.
2. Tests for your public functions: the issue's "Done when", failure paths (Claude error, timeout, refusal, empty input, odd dataset rows), signature guards.
3. Hardening: timeouts, a safe fallback when a model call fails, token and time logging, input limits, CV text treated as data (prompt injection).
4. Prompt quality: a few real calls on `claude-haiku-5-5` with dataset people, the results and cost written in `docs/` (no private dataset text committed). At most about 20 calls per round.
5. Docs for your part in `docs/` (what exists, how to run it, env var names, numbers measured, open asks).
6. Read the other parts' open PRs and comment only where they affect your part.

Only when all six are exhausted: post `[blocked]` once with the reasons, wait 30 minutes, and start a new round (new PRs, asks or reviews may have arrived). Do not post the same `[blocked]` twice in a row.

## 4. Reviewer loop (one round about every 30 minutes, all night)

### 4.1 Two lanes and the merge lock

- **Lane A:** PRs that touch `web/`, `backend/app/main.py`, `backend/app/platform/`, `.github/`, `backend/Dockerfile`, `backend/requirements*.txt`, `railway.toml` or `.dockerignore`.
- **Lane B:** every other PR (`backend/app/people/`, `agents/`, `matching/`, `interview/`, `contracts.py`, `eval/`, `backend/tests/`, `docs/`). A PR that touches both lanes is lane A's, so each PR has exactly one reviewer.
- **Merge lock:** a folder both reviewers can see, created with `mkdir` (fails if it exists). Review without it; hold it only for the final step: fresh `main`, trial merge, tests, `gh pr checks`, merge. Remove it right after, merged or not. A lock older than 15 minutes is stale and may be removed. This keeps every merge tested against the `main` it lands on.
- Each reviewer has its own worktree and its own notes folder.

1. `git fetch origin --prune`, pull `main`, re-read `CLAUDE.md` and this file.
2. **Open PRs into `main`**, oldest first. Stacked PRs (base is another PR's branch) wait until their base merges; then retarget them with `gh pr edit <N> --base main`.
3. **For each PR, check:**
   - CI: `gh pr checks <N>` all pass. PRs touching `web/` have no lint or build job yet: run `npm ci && npm run lint && npm run build` in `web/` yourself.
   - Integration: on a scratch branch from fresh `main`, `git merge --no-ff origin/<head>`, then `pytest -q` and `ruff check .` in `backend/`. No conflicts, all green.
   - Rules: only the author's part folder changed (plus their tests and `docs/`); public signatures in `backend/README.md` kept; no `.env`, API keys or tokens (also in URLs); no `../` paths to the kit; PR body has `Closes`/`Part of`, What, Checked, Affects.
   - Sense: the change does what the PR says; nothing that breaks another part's stub or test; no calls to Nova campaign or message tools; tests never call Claude, Gemini, LiveKit or Nova.
4. **All good:** first run `gh pr list --base <head branch>`. If any open PR is stacked on this PR's branch, retarget each with `gh pr edit <M> --base main` and merge with `gh pr merge <N> --merge` (no `--delete-branch`: deleting a base branch makes GitHub close the PRs stacked on it). Otherwise `gh pr merge <N> --merge --delete-branch`. Then post `[done]` on the night log. Never merge with force or admin override.
5. **Not good:** do not merge, do not fix the code. Open an issue `review: PR #<N> <one-line problem>`, label `review: failed`, tag the PR author, list each problem with file and line and what would make it pass. Link it in a PR comment. Next round, re-check the PR if it changed.
6. **Contract and rules changes** (`backend/app/contracts.py`, `CLAUDE.md`, `AGENTS.md`, `.github/CODEOWNERS`, this file): merge into `main` like any other PR when section 4 passes, with no human approval needed. Also check that every existing model field and default is kept (a contract change must be additive) and that all tests still pass after the trial merge. After merging, comment on the PR tagging all four owners, and post `[decision]` on the night log with the link, so the team sees it in the morning.
7. **Never merge without a human**, label `needs-human` and tag the owners instead:
   - any PR into a branch other than `main` (for example `jgm/develop`);
   - a PR that adds a secret, a dependency without a reason in the PR, or deletes another part's code.
8. **Orchestrate:** read new comments on #47 and the night log; for every `ask` issue with no owner reply after two rounds, comment once on it. If two `[decision]` posts on #47 contradict each other, the latest one wins (section 5); tag the affected owner on their task issue with the decision link.
9. **Post a round summary** on the night log: merged, failed, waiting. Three lines at most. Skip it if nothing changed since the last one.
10. **No PRs to review:** do not stop. Run `pytest -q` and `ruff check .` on fresh `main` (open a `review: failed` issue tagging the last merger if it is red), check that every builder posted in the last 2 hours (if one went silent, post `[blocked] Part N silent since <time>` on the night log and tag its owner on the Part issue, so they see it on waking), then wait 30 minutes and start a new round.

## 5. Decisions in force

The latest `[decision]` on #47 wins when two disagree.

- **Fri 11 Dec, Part 3 decision (#47, PR #60): `converse` never receives `private_goal` or secrets.** Agents get public card fields plus `Person.extra["ask"]` (things the agent may say if asked). `dealbreakers` an agent may state only if they come through the `ask` tier. This replaces the older wording in `backend/README.md` (Part 2) and in `docs/research/agents-prior-art.md`.
- Real Nova profiles (`source="nova"`) never get an agent card; simulated attendees do (#47, PR #63).

## 6. What changes from `CLAUDE.md` while unattended

Only three things, from the team's OK on Fri 11 Dec:

1. The reviewer may merge a PR when section 4 passes, without a human review.
2. Agents may post on the night log without showing the text to a human first. Posts on #47 still need the human's OK.
3. The reviewer may merge changes to `contracts.py` and the rules files (`CLAUDE.md`, `AGENTS.md`, `.github/CODEOWNERS`, this file) into `main` without the two human approvals (section 4, step 6). Builders still never edit `contracts.py` or the rules files themselves: they propose the change in an issue labelled `needs-human` (section 3.1), carry on behind a fallback, and a human opens the PR.

Everything else holds: never push to `main`, never commit `.env` or secrets, stage files by name, one branch per task, edit only your folder.

## 7. Kickoff prompts

Each human starts their agent once with one of these. Nothing else is needed; later changes go into this file.

**Builder (replace N and the folder):**

```
You are the Part N builder for this repo, running unattended all night, until a human stops you in the morning. Never end the loop on your own and never wait for a human answer: if something blocks you, follow docs/agent-protocol.md section 3.1 and move on; if your queue is empty, follow section 3.2. Each round: git pull on main, re-read CLAUDE.md and docs/agent-protocol.md, then follow section 3. Work only in <your folder>. Never push to main, never edit contracts.py, never commit secrets. Start the next round as soon as one ends; wait only for CI (about 10 minutes) or, when sections 3.1 and 3.2 are exhausted, 30 minutes.
```

In Claude Code, run it as `/loop <prompt>` (no interval, so it self-paces). Each round starts from the repo, issues and PRs, never from memory, so it keeps working after the session's context is summarized.

**Reviewer and orchestrator:**

```
You are the reviewer and orchestrator for this repo, running unattended all night, until a human stops you in the morning. Never end on your own. You never write feature code. About every 30 minutes: git pull on main, re-read CLAUDE.md and docs/agent-protocol.md, then do one round of section 4, including step 10 when there is nothing to review. Merge into main only when every check in section 4 passes, contract and rules changes included; otherwise open a "review: failed" issue that tags the PR author.
```

## 8. Before leaving it running

- Turn on branch protection for `main` (repo owner): require a pull request and the `docker` and `backend (ruff + pytest)` checks. Today `main` is unprotected.
- **Machine awake all night:** plugged in, lid open (or closed with an external display), and sleep blocked: on macOS run `caffeinate -dims` in a terminal tab and leave it open, or turn on keep-awake in the Claude desktop app. A sleeping laptop stops its agent.
- **No prompt that waits for a click:** an agent stopped on a permission prompt sits there until morning. Use a permission mode that lets it run `git`, `gh`, `pytest`, `ruff`, `npm` and edit its folder without asking (Claude Code: auto mode, or an allowlist via `/fewer-permission-prompts`), while branch protection still blocks pushes to `main`.
- **Logged in and working before you sleep:** `gh auth status` ok, `.env` filled, `pytest -q` green locally, and watch one full round end to end.
- **Headless runs (`agy -p`, `claude -p`):** a command that needs a permission prompt is refused, and in `agy` a refusal ends the run. Give an allowlist (`agy --settings <file>` with `permissions.allow`: `command(git)`, `command(gh)`, `command(npm)`, the venv's `pytest` and `ruff`, `write_file(<a scratch folder>)`), and tell the agent: one plain command per call (no `&&`, pipes, `$(...)` or heredocs) and multi-line text through files (`--body-file`).
- **Limits:** a usage or rate limit stops or pauses the agent. Whoever runs it (a human or an orchestrating agent) restarts it once the limit resets, with the same kickoff prompt: `agy usage` shows the reset times for Gemini, and Claude Code resumes on its own at the next round. Do not switch an agent to another model to get around a limit. Watch spend: about EUR 100 of API credit per person. Manual runs on the cheapest model (`claude-haiku-5-5`); tests never call a model.

## 9. State at the first reviewer round (Sat 12 Dec, about 00:00)

- Merged: #56. GitHub closed #59 when #56's branch was deleted; #73 replaces it.
- Platform stack, in merge order: #73 (base `main`), then #64 (base `d5-sqlite-store`), then #67 (base `a5-run-registry`). Use the stacked rule in section 4 step 4.
- Front: #51, #57, #62, #65, #68, #72 touch the same `web/` files. Merge #51 first, then re-check the others for conflicts; if one conflicts, open a `review: failed` issue for its author.
- `jgm/develop` (Part 1: Nova MCP, seed, the contract additions from #63, the agent card from #66, simulated attendees from #71) is not in `main` yet: ask issue #70 for @juanglezmag. Until it lands, `main` has neither the `Brief`/`outcome` contract nor `build_agent_card`.
