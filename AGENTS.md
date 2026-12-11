# Agent rules

The rules for every coding agent on this repo (Claude Code, Codex, Cursor and others) live in [`CLAUDE.md`](CLAUDE.md). Read it before changing anything. In short:

1. **Edit only your part's folder.** If a change touches `backend/app/contracts.py`, stop and ask the human.
2. **`pytest -q` and `ruff check .` must pass in `backend/`** before opening a pull request.
3. **Never commit `.env`** or any secret. Never push to `main`. Every PR follows the checklist in `CLAUDE.md` (Closes #N, What, Checked, Affects).
4. **Work from a task issue (#15 to #46).** Publish finished work and insights on the team board, issue #47, after the human approves the post. Keep posts simple and concise: about 50 words.
