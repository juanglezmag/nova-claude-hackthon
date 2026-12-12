# Front walkthrough, for feedback

One person's path through the app, from the event page to a confirmed meeting. Taken on 12 December in headless Chrome at phone size (390 px), against a local backend with the real seed (82 attendees) and every part in mock mode.

**Not final:** the conversation lines are fixed, every match scores 80 and the reason says "fake". That is the mock mode of Parts 2 and 3, not the front. With the real key the text comes from Claude.

Built from `main` plus the open PRs #177, #179, #181, #183 and #184.

**How to give feedback:** comment on the PR that added this page, naming the screen number. For example: "4: the cards are too long on a phone".

| # | Screen | What it shows |
|---|---|---|
| 1 | Event | The idea as the headline, three steps, and the first 12 attendees with "Show all 82 people". |
| 2 | Join | Name, CV (PDF or pasted), what you look for, what you offer, consent. |
| 3 | Your agent | The agent card, an optional voice or video intro, "Send my agent to meet people". |
| 4 | Live run | One card per person: your agent on the right, theirs on the left, streaming. |
| 5 | Run done | Each conversation ends in "Worth meeting" or "Said no for you". |
| 6 | Results | The brief: who to find, the first question, why, and "Ask … for an intro". |
| 7 | Requests | After a double yes: the intro, the first question, "Set a time to meet". |
| 8 | Meetings | Agenda in Madrid time: a confirmed meeting with place, "Change", "Add to calendar". |
| 9 | Room | The QR to join, for the projector. Locally it warns that the QR points at localhost. |

## 1. Event
<img src="1-event.png" width="300">

## 2. Join
<img src="2-join.png" width="300">

## 3. Your agent
<img src="3-agent.png" width="300">

## 4. Live run
<img src="4-run-live.png" width="300">

## 5. Run done
<img src="5-run-done.png" width="300">

## 6. Results
<img src="6-results.png" width="300">

## 7. Requests
<img src="7-requests.png" width="300">

## 8. Meetings
<img src="8-meetings.png" width="300">

## 9. Room
<img src="9-room.png" width="300">
