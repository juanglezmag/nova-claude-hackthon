# Demo script (D8, #46)

Target: **3:00 on stage** (the issue's bar is under 5 minutes). One speaker, one laptop on the projector, one phone.
Numbers marked **[pending]** are not measured yet: fill them in or cut the line. Never say a number we did not measure.

## Before going on stage

- [ ] Production is up: `https://api-production-710ac37b.up.railway.app/health` says `ok`, and `mock_parts` is `[]`.
- [ ] The laptop shows `https://nova-agent-networking.vercel.app/room` (QR) in one tab and `/` in another.
- [ ] The demo phone has **no profile yet** (private window), so the jury sees the join screen.
- [ ] A CV is ready to paste on the phone (a teammate's, with consent). No real person's data otherwise.
- [ ] Backup video open in a third tab, muted, at 0:00.
- [ ] Wi-Fi tested from the stage. If it fails: play the video, keep talking over it.

## The 3 minutes

| Time | On screen | What we say |
|---|---|---|
| 0:00 to 0:20 | Event page | "At a Nova event there are 80 people. You talk to the three you already know. In Nova's own data, 121 relations started at events, and in only 19 would those people ask each other a favour. Events make contacts, not trust." |
| 0:20 to 0:40 | Phone: join | "This is [name]. CV, what they are looking for, what they offer, one tick. Two minutes, here twenty seconds." Paste, tick, **Create my agent**, then **Send my agent to meet people**. |
| 0:40 to 1:20 | Phone mirrored, or laptop: live run | "Their agent is now having the awkward first five minutes with the five most promising people, all at once. It asks what it needs to know, and it says no for them when there is no fit." Point at one **Said no for you**. |
| 1:20 to 1:40 | Results | "What arrives is a brief, not a score: who to find, why, and the first question to ask." Read one first question out loud. Tap **Ask … for an intro**. |
| 1:40 to 1:55 | Requests, then Meetings | "An intro only exists when both say yes, and nobody gets more than four requests." Show **You both said yes**, then set a time at a stand: it lands in the agenda. |
| 1:55 to 2:25 | Slide 3 | "Why it holds up: code decides the hard rules (vetoes, the cap, double yes), Claude reads and writes, and every reason quotes the profile. Other people's text is data, never instructions: we test that on every pull request." Eval line: **[pending: accuracy on 30 labelled pairs, conversation vs attribute match]**. |
| 2:25 to 2:45 | Slide 4 | "For Nova: about 80 events a quarter, each with a pre-event layer. The organiser pays per event; Nova is the first customer. It runs on Nova's graph through the Recruiter MCP, and Nova members outside the room show up as people worth inviting, never as agents." |
| 2:45 to 3:00 | Slide 5 | "Four of us built this in a weekend with Claude Code: one repo, rules for agents, subagents for review, hooks that block what must never happen. Next: real calendars, slots per company stand, and the organiser dashboard." |

## Five slides

1. **Title.** Your agent meets the room before you do. Team names.
2. **The gap.** 121 relations born at events, 19 with trust (Nova dataset, synthetic). One line, one number.
3. **How it holds up.** Code decides / Claude reads and writes / every reason quotes the profile / injection tests in CI. The eval number **[pending]**, whatever it is.
4. **For Nova.** 80 events a quarter, organiser pays, Recruiter MCP, Nova members as invite suggestions.
5. **Built with Claude Code, and what is next.** Calendars, stand slots, organiser dashboard, MCP gateway for companies.

## Backup video (1 minute, recorded by Sunday 12:00)

Same path as the live demo, phone screen only, no sound needed: join, live run, results, double yes, meeting. Record it on production with the real parts on, not in mock mode (mock text says "fake").

## Questions the jury will ask

| Question | Answer |
|---|---|
| Why a conversation and not one call? | Private information (real goal, dealbreakers, time) only comes out by asking. **[pending: ablation number]** |
| Who pays? | The organiser, per event. Later, companies for the gateway. Nova first. |
| How do you know a match is good? | Labelled pairs plus blind labels, and today the room's double yeses. |
| What stops spam? | Agents say no, a cap of 4 pending requests, an intro only with two yeses. |
| Privacy? | Consent at join, a delete button, Nova profiles never get an agent, other people's text is data. |
| Is this new? | Brella does event matchmaking, Boardy does double opt-in. Neither shows the negotiation, and neither says no for you. |

## Known risks for the demo

- **The demo event.** Production has a `pitch-demo` event (seeded, empty of real people), but the front still joins the default event: there is no `/e/{slug}` page yet. Demo on the default event, or build that page first (events plan, PR 4).
- **Speed.** A live run with the real parts takes up to about 90 seconds. Start it at 0:40 and keep talking; never wait in silence.
- **Mock mode.** If `/health` shows `mock_parts` not empty, every match says "fake": do not demo, play the video.

## Rehearsals

| When | Who | Time | Notes |
|---|---|---|---|
| Sat evening, 1 | | | |
| Sat evening, 2 | | | |
| Sun morning | | | |
