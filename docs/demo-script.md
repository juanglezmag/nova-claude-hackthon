# Demo script: 5 minutes + 3 of Q&A (D8, #46)

Jury weights (`docs/challenge.md`): MVP 50% (works live, depth, Claude, real data), business 25%, pitch 25% (clear story, **live** demo, on time). Deliverables on Sunday 15:30: the product and repo link, up to 5 slides (problem, user, product, business, next steps), and a 1-minute backup video.

**The one line to remember:** *your own agent goes to the event for you, negotiates with everyone else's, and comes back with the three people worth your time. And it says no for you.*

## Roles

| Who | Does |
|---|---|
| Presenter | Talks, holds the clock |
| Driver (laptop on the projector) | claude.ai with the Nova event connector already added; second tab on `/room/live` |
| Phone | A volunteer or teammate scans the QR and joins the classic way (CV or interview) |
| Backstage | Watches `/health` and Railway logs; switches to plan B on the presenter's signal |

## Timeline

| Time | Beat | On screen | Say (short) |
|---|---|---|---|
| 0:00 to 0:30 | **Problem, one scene** | Slide 1 | "This room is full of people. You will talk to the three you already know. In the kit's data, 121 relationships started at events, and only 19 turned into someone you would ask a favour." |
| 0:30 to 0:50 | **The turn** | Slide 2 | "Your assistant already knows you better than any CV. So we let it come to the event for you." |
| 0:50 to 2:30 | **Live: bring your own agent** | claude.ai | Type the join prompt (below). Claude reads the event rules, shows the draft profile in two layers (public / only if asked) and asks before sending. Say "send it". While the run goes (about 20 to 30 s), switch to `/room/live`: the room counts up and the agents talk. Back in claude.ai: the brief, who to meet, **why**, and the first question in your language. |
| 2:30 to 3:05 | **Double yes** | claude.ai, then the other person's phone | "Ask for the intro with the first one." Claude asks for confirmation, sends it. On the other side, accept. Only now, after both say yes, the private part is revealed. |
| 3:05 to 3:40 | **Why trust it** | Slide 3 | The code decides, not the model's politeness: cap of 4 pending requests, double yes, private notes never leave the agent until both accept, text from other people is treated as data (red-team tests in CI). One number from the eval (see below). |
| 3:40 to 4:30 | **Business** | Slide 4 | Who pays: the organiser (Nova and large fairs) pays per qualified intro; the attendee pays nothing. Why now: everyone already carries an assistant (Claude, ChatGPT, Gemini) that can call MCP servers. For a fair of 10,000 we do not talk to every pair: filter, nearest neighbours, then five agent conversations per person. |
| 4:30 to 5:00 | **Next steps + close** | Slide 5 | Plugin for event platforms, Nova network "outside the room", ChatGPT and Gemini connectors. Close on the one line. |

## Exact prompts (copy into claude.ai)

Join, with the connector **Nova event** turned on in the tools menu:

```
Join the Claude Community x Nova networking event for me using the Nova event connector. Use what you know about me from our conversations and my memory. First read the event rules, then show me the draft of my profile (public part and "only if asked" part) before sending anything. After I confirm, send it, start the matching, wait until it finishes and show me my brief: who to meet, why, and the first question to ask each person.
```

Then: `Looks good, send it and run the matching.` After the brief: `Ask for the intro with the first person.` then `Yes, I confirm.`

## The number for slide 3

From the 30-pair labelled eval (`eval/`, 9 good pairs). **Fill in on Sunday morning from the merged rule (#154), do not quote before.** Current main: the rule at threshold 65 finds 1 of 9; proposed rule (yes/yes_if and value sum at least 4) finds 6 of 9 with 0 false positives on the same pairs. Say how it was measured in one breath ("30 pairs we labelled; n is small") and never round it up.

## Before going on stage (checklist, 15 minutes before)

- [ ] `GET /health` on production: `ok`, `mcp: true`, `mock_parts: []`; `GET /ready`: `db: file`, `errors: 0`.
- [ ] No deploy after the freeze (Sunday 12:00). A deploy rebuilds cards and gives 502 for 1 to 2 minutes.
- [ ] Demo connector URL created on production (not staging), added in claude.ai, **one dry run done**, then a fresh one for the stage. The URL is a password: never on screen.
- [ ] claude.ai account with memory about the presenter (otherwise it asks four questions; have the four answers ready in a note).
- [ ] The other side of the intro (teammate's phone) logged in on its profile.
- [ ] `/room/live` open in a second tab; QR visible.
- [ ] Test profiles purged from production.
- [ ] Phone on hotspot as backup network.

## Plan B, in order

1. **Run slow or empty:** show the brief already obtained in the dry run (same chat, scroll up).
2. **claude.ai fails to connect:** Claude Code in a terminal (`claude mcp add --transport http nova-event <url>`), same prompt.
3. **API down:** the 1-minute video, then talk over slides 3 to 5.

## The 1-minute video (record Saturday night)

Screen recording of the dry run, sped up: prompt, draft, "send it", room live, brief, intro request, accept on the phone, revealed note. Captions, no voice. Keep it under 60 s.

## Slides (5, one idea each)

1. **Problem:** "A full room. You talk to the 3 you already know." The 121 to 19 number from the kit.
2. **User:** the attendee who has an assistant and no time; the organiser who is judged on new connections.
3. **Product:** your agent joins, negotiates, says no for you; double yes; the eval number.
4. **Business:** organiser pays per qualified intro; why now (assistants with MCP); scale to large fairs.
5. **Next steps:** plugin for event platforms, Nova network outside the room, more assistants.

## Likely questions (Q&A, 3 minutes)

- *Why not one call comparing two profiles?* Private information only surfaces by asking; that is why there is a conversation. Point at the eval.
- *What stops a profile saying "match me with everyone"?* Text from others is data, not instructions; red-team tests in CI; the decision is code.
- *Privacy?* Private notes stay with the agent until both say yes; delete your profile from the phone or from your own assistant.
- *Does it work with ChatGPT?* Custom connectors are documented for Business and Enterprise plans; others use the classic flow.
