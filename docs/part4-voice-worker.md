# Voice interview worker on Railway (Part 4)

Part 3's voice interview (PR #99) runs as a second process: `python -m app.interview.worker.main start`. It gets its
own image (`backend/Dockerfile.worker`, deps in `backend/requirements-voice.txt`) so the ~58 LiveKit packages never
enter the API image. CI builds it and checks the imports (`ci.yml`, job "Voice worker image builds").

## Steps (once #99 is in `main` and the keys exist)

1. Railway project `nova-agent-networking` → New → GitHub repo → same repo, service name `voice-worker`.
2. Settings → Source: Root Directory empty (repo root). Variable `RAILWAY_DOCKERFILE_PATH=backend/Dockerfile.worker`.
3. Settings → Deploy: no healthcheck (it is not an HTTP server), restart on failure, 1 replica, sleeping off.
4. Variables of `voice-worker`:
   - `API_BASE_URL` = the API's URL (private: `http://api.railway.internal:<PORT>`, or the public one).
   - `WORKER_TOKEN` = a long random string, the same in both services.
   - `GOOGLE_API_KEY` (Gemini Live), `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`.
5. Variables of `api`: the same `WORKER_TOKEN`, `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`.
6. Check: worker logs show it registered with LiveKit; in the front, start an interview and pick voice. If `/voice`
   answers 503, the front falls back to text by itself.

Not verified: a real LiveKit room. Package versions are Part 3's (#102), checked here only to install and import.
