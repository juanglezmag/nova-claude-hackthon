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

`NEXT_PUBLIC_INSTINCT_WA_NUMBER` is Instinct's WhatsApp number (the same for everyone), international format without "+" (`34600000000`). The Instinct box on `/join` creates the profile and opens `https://wa.me/<number>?text=<message>` in the same tap, with the user's private agent page link (`/a/<token>` on the API): Safari iOS only opens a window from the tap itself, so the window is opened before the profile request and pointed at WhatsApp when it returns; if the browser blocks it, the waiting screen's "Open WhatsApp" button is a plain link. Without the number it opens `https://wa.me/?text=<message>` (WhatsApp's chat picker). Copying the message is the last resort, inside "See or copy the message". Read at build time. An optional icon for the button goes in `public/brands/instinct.png`; without it the button shows a text badge. Instinct is not a partner: use nothing of its brand beyond that icon.

`NEXT_PUBLIC_SHOW_CONVERSATIONS=0` hides every link to the agents' full conversation (results and requests pages). The brief stays complete without them: name, role, score, why and the first question. Read at build time.

`NEXT_PUBLIC_KARUMI_DEMO_URL` (an https karumi.ai link) adds a button to the run page while every agent is busy: Karumi's demo agent shows Beforehand live. Unset, no button. Read at build time: set it in Vercel before deploying.

## Where things are

- `lib/api.ts`: every backend call and its types. When the API routes change, change this file only.
- `app/`: routes. `/` event, `/join`, `/run/[pid]` live run (SSE), `/results/[pid]`, `/conversations/[cid]`.
- `components/`: the client views for each route.

The live run closes its EventSource on `done`. Left open, the browser would reconnect and start a new run.
