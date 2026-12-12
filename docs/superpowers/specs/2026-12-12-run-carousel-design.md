# Live run as a carousel: steps on top, one conversation in focus

Date: 2026-12-12. Screen: `/run/{pid}` (`web/components/run-view.tsx`). Clickable prototype: `2026-12-12-run-carousel-prototype.html` in this folder (tab A4).

## Why

After the interview, the run screen shows every conversation in full, in a two-column grid. With six conversations of six messages the page is very long: you scroll to find what is happening, and nothing says what the agents are doing or why. People who see it for the first time do not understand that their agent is speaking for them to the other attendees' agents.

## Goals

- See two or three conversations at once, with one in focus that reads comfortably.
- Say what is happening in plain words: where the run is, and what the conversation in focus is doing now.
- Read any conversation in full without leaving the screen.

## Non-goals

- No change to the run's data flow: the SSE stream, reconnect, resume and the reducer stay as they are (PR #205 changes them; this work must not conflict).
- No backend or contract change.
- No change to `/conversations/[cid]` or the results page.

## Anti-goals

- Nothing moves on its own. The focus changes only when the person acts (NN/g: do not auto-advance on mobile).
- No guided tour or overlay. Help is on demand.

## Approaches considered

| Approach | Trade-off | Decision |
|---|---|---|
| A1: three equal cards in a row | Three at once, but narrow cards; late conversations end up out of view | Not chosen |
| A2: focus card with the two neighbours beside it, plus a narrator line | Best at explaining; on a phone it is one card with edges | Chosen, combined with the steps |
| A3: live conversations sorted first, grid for many | Scales, but cards change place while you read | Not chosen |
| Stories (full-bleed, one message at a time) | Most spectacular, least readable | Dropped in round one |

Picked by Álvaro after two rounds of prototypes: **A4 = the three steps + the A2 focus carousel, circular**.

## Design

1. **Steps on top (kept as prototyped).** Three cards: "Picked N people for you" (done once the shortlist arrives), "Your agent talks to their agents" (active while running, sub-line "x of N finished · y talking now"), "You see who's worth meeting" (active when done). On a phone they stack and only the active one shows its sub-line.
2. **"What's happening here?"**: a `<details>` under the subtitle with four short lines. Closed by default.
3. **Narrator line** (ink background) under the steps, only while conversations are going (decided by Álvaro: not while connecting, not when the connection drops, not when done): one sentence about the conversation in focus and a second line "x of N finished · y more talking now". When the conversation in focus has finished and another one is talking, it offers a button "Next: {name} is talking →". It disappears when the run is done, because the title and step 3 already say it.
4. **Focus carousel, circular.** The conversation in focus in the centre (about 46% of the width, max 500px on desktop; 80% on a phone), the previous and next ones beside it, smaller and still readable. Circular: left of the first is the last, so no side is ever empty (with 2 conversations both sides show the other one: show only the right side; with 1, no sides). Click a side card or use the arrows, swipe or the left and right keys to move. Cards slide; with `prefers-reduced-motion` they jump.
5. **Card.** Header (avatar, name, headline), a status line under it, the last messages (fixed height, older ones fade at the top), footer "x of y messages · Read all →".
   Status line copy, by stage: waiting "Up next. Your agent will talk to {first}'s agent."; talking "Your agent is writing to {first}'s agent." or "{first}'s agent is answering for {first}." (next speaker = the one who did not speak last); judging "Your agent is deciding from the whole conversation."; match "Worth meeting. {reasons[0]}." on the cobalt wash; no match "Said no for you. {reasons[0]}."; failed "This conversation could not finish."
   The first message of each side is labelled "Your agent · speaks for you" / "{first}'s agent · speaks for {first}".
6. **Faces instead of dots.** Under the carousel, one button per conversation: avatar with a status dot, first name, short state ("Talking", "Deciding", "Worth meeting", "Said no", "Up next", "Failed"). The one in focus is highlighted. Replaces the segment bar. Plus "x of N · {name}".
7. **Read all.** Opens a sheet (right side on desktop, bottom sheet on a phone) with the whole conversation, live, the status line, the verdict and all its reasons, and ← → to go to the previous or next conversation without closing it. Esc or the scrim closes it. The `/conversations/[cid]` link stays for the finished ones.
8. **Everything else stays**: title and subtitle logic, the "See who to meet" button, error boxes, the empty state, "Outside the room".

Colours follow the Beforehand brand on `main`: ink and cobalt, `bg-wash` for a match, never mint.

## Constraints

- Ownership (`CLAUDE.md`): `web/` has no owner in the table and Emilio is the one editing it. Agree with him before the PR.
- PR #205 edits `run-view.tsx` (the effect and run memory). Keep the effect and reducer untouched; put the new UI in new files and only swap the JSX in `run-view.tsx`.
- `NEXT_PUBLIC_SHOW_CONVERSATIONS=0` hides links to full conversations; the sheet must respect it (hide "Read all").

## Left to the builder

- Exact component split and file names.
- How to measure widths (container measurement in a hook vs CSS only).
- Swipe threshold and keyboard focus handling inside the sheet.

## Open

- Per-conversation topic ("checking whether Sara wants to co-found") would need the stream to send what the agent is checking. Not in this work; a Part 2/3 follow-up if wanted.
- The "No one is introduced unless both of you say yes" line in the help: confirm against the intros flow before shipping.
