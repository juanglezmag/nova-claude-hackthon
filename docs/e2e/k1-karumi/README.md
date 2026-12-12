# K1 end to end: a Karumi stand's agent answers before the meeting

Run on Saturday 12 Dec, 14:35, on a laptop: the API from this branch (people, cards, conversations and judge mocked, so it costs nothing) plus the built front. **Karumi was real**: its public MCP (`ask_demo_agent`), no sign-in. For the test every seeded attendee was marked as a Karumi stand (`KARUMI_STAND_IDS`).

1. Sign up with a pasted CV ([01_join.jpg](01_join.jpg)).
2. Send the agent; the brief lists 5 people ([04_results.jpg](04_results.jpg)).
3. Ask the first one for an intro. A seeded attendee answers at once, so this is the double yes.
4. On Requests the card says "Asking their agent…" ([06_prep_pending.jpg](06_prep_pending.jpg)).
5. About 25 s later it shows Karumi's three answers, quoted and attributed ([07_prep_done.jpg](07_prep_done.jpg)).

No console errors, no HTTP errors. Karumi was told only "I act for a job candidate who will meet your team at a job fair stand".
