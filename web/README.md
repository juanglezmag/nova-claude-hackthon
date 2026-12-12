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

`NEXT_PUBLIC_SITE_URL` is the public address of this site (`https://nova.example.com`; a value without a scheme is read as https). `/room` builds its QR from it. Without it the QR uses the address of the page, and the page warns when that is localhost or a private IP, which phones in the room cannot open. Set it on Vercel for the venue screen.

`NEXT_PUBLIC_INSTINCT_WA_NUMBER` is Instinct's WhatsApp number, international format without "+" (`34600000000`). `/join/instinct` opens `https://wa.me/<number>?text=<message>` with the user's private agent page link (`/a/<token>` on the API). Without it the page shows the message with a copy button. Read at build time. An optional icon for the button goes in `public/brands/instinct.svg`; without it the button shows a text badge. Instinct is not a partner: use nothing of its brand beyond that icon.

`NEXT_PUBLIC_SHOW_CONVERSATIONS=0` hides every link to the agents' full conversation (results and requests pages). The brief stays complete without them: name, role, score, why and the first question. Read at build time.

## Where things are

- `lib/api.ts`: every backend call and its types. When the API routes change, change this file only.
- `app/`: routes. `/` event, `/join`, `/run/[pid]` live run (SSE), `/results/[pid]`, `/conversations/[cid]`.
- `components/`: the client views for each route.

The live run closes its EventSource on `done`. Left open, the browser would reconnect and start a new run.
