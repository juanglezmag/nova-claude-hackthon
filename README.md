# Agents that network for you

Claude Community x Nova hackathon, Madrid. Plan: `docs/build-plan.md`. Backend parts: `backend/README.md`. Agent rules: `CLAUDE.md`.

## Run locally

```bash
scripts/dev.sh           # backend :8000 + front :3000
scripts/dev.sh --mock    # force MOCK_PARTS=all (no API key needed)
```

The first run creates `backend/.venv` (python 3.12, with `uv` if installed, otherwise `pip`), installs `requirements-dev.txt` and runs `npm ci` in `web/`. If `backend/.env` exists it is passed to uvicorn (the script never reads or prints it); if not, the backend runs with `MOCK_PARTS=all`. The front gets `NEXT_PUBLIC_API_URL=http://localhost:8000`. When `/health` and the front answer, it prints both URLs. Ctrl-C stops both.
