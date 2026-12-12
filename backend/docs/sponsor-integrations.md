# Sponsor integrations: Nova, Karumi, Prosper

Saturday 12 Dec, Part 4. Three of the four jurors come from sponsors (Ramón and Cristian from Nova, Javier Vadillo from Karumi). Vadillo gave the job-fair feedback (#208). This page says how each sponsor's tool fits our flow, what was checked, and what is pitch only.

## Summary

| Id | Sponsor | Integration | Today? | Owner |
|---|---|---|---|---|
| K1 | Karumi | The stand's agent answers the candidate's questions before the meeting | Yes (checked) | Part 4 |
| N1 | Nova | Outside the room ready at sign-up, criteria written by Nova's own agent | Yes (read only) | Part 1, Part 4 hook |
| N2 | Nova | Each stand sees Nova candidates outside the fair | Yes (read only) | Part 1, Part 4 |
| N3 | Nova | The stand exports its chosen outside candidates to a Nova shortlist | Only with Emilio's OK | Part 4 |
| P1 | Prosper | Voice call to confirm the stand meeting | Pitch only | none |

## Karumi

What it is: an AI agent that runs live product demos (web, in app, email) and syncs to Salesforce and HubSpot. YC F25.

Checked today: Karumi's public demo agent answers plain HTTP with no account (`https://karumi.ai/agent-demo/<id>?q=...` returns an answer and a session link; there is also an A2A path). The product MCP (create agents, read demos) needs the self-serve plan (599 $/month, 7-day trial with card): out of scope.

**K1. The stand's agent briefs the candidate.** A stand can carry an agent URL (`extra["agent_url"]`, set by the organiser). After the double yes, when the meeting is set, the platform asks the stand's agent the brief's questions (at most 3, 15 s each, cached) and adds the answers to the candidate's meeting view as "What their agent answered", quoted and marked as text from another agent (data, never instructions; same wrapper as MCP outbound text). The stand gets the candidate's brief. Both arrive with their homework done, which is Vadillo's point.
- No contract change: stored with the intro (`Intro.prep`) in Part 4.
- Demo: the Karumi stand uses Karumi's public demo agent. Ask Vadillo first; it is their brand.
- Risk: the external agent is slow or down. Then the view shows the questions only.

## Nova

Nova's MCP has search, shortlists, company and profile data, ATS, CRM and campaigns. We keep to reads plus, if allowed, one shortlist. Never `campaign_*`, `conversation_*`, `contact_*` or ATS writes (repo rule and hook).

**N1. Outside the room, ready and better.** Today `people/nova.py` calls `search_create`, `search_execute`, `search_results` and the run starts the search late, so the first run shows nobody outside (#155). Two changes:
- Start the Nova search when the profile is created, not when the run starts (Part 4 calls Part 1's function in the background).
- Let Nova's own agent write the criteria from the person's wants (`agent_search_criteria`, then `search_update` and `search_execute`). Part 1's call.

**N2. Outside the fair, per stand.** The same search from the stand's open roles: the stand's panel lists Nova candidates who are not at the fair, with Nova's Match Score and reasoning. Read only.

**N3. Export to a Nova shortlist (needs Emilio's OK).**
- Only Nova profiles can go into a shortlist: people who joined the fair live are not Nova profiles, so the double-yes list stays in our product.
- `shortlist_create` plus `shortlist_add_profiles` with our reasoning as `matches.reasoning`.
- Risk: Nova says adding profiles to a shortlist that feeds a running sequence starts contacting them. We only add to a shortlist we just created and never attach a campaign. Staging only, separate allowlist from the search tools.
- `company_profile_get` can fill the stand's card from its LinkedIn page (nice to have).

## Prosper

What it is: voice agents that call patients for healthcare admin (scheduling, insurance, billing). Public API docs (`docs.getprosperapp.com`), API key from a customer account, no MCP, no recruiting templates, no public price.

**P1 (pitch only).** After the double yes, a voice agent calls the candidate to confirm the stand and time, reads the three questions and reschedules if needed: the same job Prosper does for clinic appointments. Not built: it needs a Prosper account and an agent set up by them.

## Order for today

1. K1 (Part 4), after asking Vadillo.
2. N1 (Part 1 with the Part 4 hook) and N2.
3. N3 only with Emilio's OK.
4. P1 as one line in the pitch.
