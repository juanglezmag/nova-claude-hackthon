# BEER3 end to end: the 🍺 tab, Cheers and the bar booking (#337)

Run on Saturday 12 Dec, 23:40, on a laptop: the API from `jgm/develop` with `MOCK_PARTS=all` and `MOCK_LLM=1` (fixed highlights, no cost), the web in dev mode, headless Chromium (Playwright 1.57) at 393×852 (`-m`) and 1280×800 (`-d`).

Two live sign-ups, Lucía and Marco, each sent their agent. Lucía's agent talked with Marco and three seeded people.

1. Lucía's tab lists four conversations, newest first, with highlights and a Match badge ([01_tab-d.jpg](01_tab-d.jpg)).
2. Cheers to Ana (seeded) is accepted at once: "Bar tras el evento · 20:00". Cheers to Marco shows "Cheers sent · Waiting for Marco" ([02_after-cheers-m.jpg](02_after-cheers-m.jpg)).
3. Marco sees "Lucía said Cheers 🍻" with Cheers back and Not this time ([03_received-m.jpg](03_received-m.jpg)).
4. Cheers back books 20:30, 30 minutes after Lucía's beer with Ana ([04_accepted-d.jpg](04_accepted-d.jpg)).
5. In Meetings the beers sit under "After the event", marked Beer, apart from the agenda ([05_meetings-d.jpg](05_meetings-d.jpg), [06_meetings-lucia-m.jpg](06_meetings-lucia-m.jpg)).

No console errors, no HTTP errors. With mocks every card has the same three highlights; real ones need the Haiku call (BEER4).
