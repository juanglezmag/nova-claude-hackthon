# web

Minimal front for the agent networking MVP: event page, join form, live run and results.
Next.js (App Router, TypeScript, Tailwind). Mobile first.

## Run locally

```bash
# API, from the repo root (stubs work without a key)
cd backend && .venv/bin/uvicorn app.main:app --port 8765

# Front
cd web && npm install && npm run dev   # http://localhost:3000
```

`NEXT_PUBLIC_API_URL` points at the API (default `http://localhost:8765`).

## Where things are

- `lib/api.ts`: every backend call and its types. When the API routes change, change this file only.
- `app/`: routes. `/` event, `/join`, `/run/[pid]` live run (SSE), `/results/[pid]`, `/conversations/[cid]`.
- `components/`: the client views for each route.

The live run closes its EventSource on `done`. Left open, the browser would reconnect and start a new run.
