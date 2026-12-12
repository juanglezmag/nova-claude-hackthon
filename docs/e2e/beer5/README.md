# BEER5 end to end: the 🍺 tab as a swipe deck (#352)

Run on Sunday 13 Dec on a laptop: the API from `beer5-swipe-deck` with the real seed, cards and shortlist, the conversations and the judge mocked, no model key (highlights from the public hobbies); the web in dev mode; headless Chromium at 393×852 (`-m`) and 1280×800 (`-d`).

Two live sign-ups sent their agents, 8 conversations each. Only the ones with a fun line show: 1 card for one of them, 8 for the other.

1. The deck: one big card, hobby emoji, hobbies as chips, the hero line, ✕ / undo / 🍻 ([01_deck-m.jpg](01_deck-m.jpg), [01_deck-d.jpg](01_deck-d.jpg)).
2. Dragging right tilts the card and shows the CHEERS stamp; the next card waits behind ([02_dragging-m.jpg](02_dragging-m.jpg)).
3. A seeded person says yes at once: "It's a Cheers!" with fireworks and the bar time ([03_its-a-cheers-m.jpg](03_its-a-cheers-m.jpg)); → on the keyboard does the same on desktop ([03_its-a-cheers-d.jpg](03_its-a-cheers-d.jpg)).
4. ← passes, undo brings the same person back; tapping the card opens the rest; "Your Cheers" lists the beers with their times ([04_expanded-m.jpg](04_expanded-m.jpg)).
5. `GET /profiles/{pid}/intros` never lists a Cheers still waiting for that person (blind); tests cover it.

No console errors, no HTTP errors. Not seen: highlights from the real model.
