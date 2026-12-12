# To do: 30 people using the demo live

Goal: 30 people in the room sign up and run their agent on Sunday 13 Dec, without failed conversations.
Status, Saturday 12 Dec: proposal, nothing on Railway has been changed. Tick a line when it is done.

## Must do, before the event

- [ ] **Raise `MAX_RUNS` on Railway from the default 4 to 15** (Part 4). It restarts the service: not while people use it.
- [ ] **Check the API key's rate limits** in the Claude Console (key owner). Rough need with 15 runs at once: 2 to 4
      million input tokens a minute. If the limit is lower, use fewer runs or ask for more.
- [ ] **One real test: 15 profiles at once on the live app** (Part 4 and Part 2). About 5 to 8 USD. Look at `/metrics`
      (errors, run time) and at `end=` and `retries=` in the `converse` log lines.
- [ ] **Decide from the test:** failures, go down to 8; clean, try 30.

## Should do

- [ ] **Agents wait as long as the API asks before retrying** (Part 2). In the same pull request as this file.
- [ ] **Busy screen tries again by itself** (front). Today a refused person sees "Too many runs right now" and must press
      Retry. With 15 places, half of 30 people see it if everyone starts together.
- [ ] **Shared cap on conversations across all runs** (Part 4), only if the test shows rate limit errors:
      `PIPELINE_MAX_PARALLEL` (5) is per run, so 15 runs can open 75 conversations.

## On the day

- [ ] No backend merges or redeploys while people are using it: a restart cuts every run in progress.
- [ ] Let people in by groups (left side, then right side), not all at once.
- [ ] Text interview for the audience. Voice for 30 at once has not been tested.
- [ ] One profile with finished results ready as a backup.

## What was measured

Local copy of main, fake AI replies, everyone starting at the same moment (12 Dec):

| `MAX_RUNS` | People | Result |
|---|---|---|
| 4 (default) | 30 | 26 refused with 429 |
| 10 | 30 | 20 refused |
| 30 | 30 | all finished, other requests stayed fast, about 93 MB of memory |
| 45 | 45 | all finished, but other requests took about 4 s |

Why 45 is slow: every open run stream holds one of the server's 40 worker threads while it waits. Room screens and
sign-ups in progress use the same threads.

Not covered: Railway's own machine and network, real AI calls, voice.

Not needed for 30: a bigger machine or a new database. Do not add a second server or worker: runs in progress live in
one process's memory.
