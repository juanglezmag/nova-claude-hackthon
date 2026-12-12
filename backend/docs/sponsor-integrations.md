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

## Update after Karumi's talk (Saturday 12 Dec): checked live

Karumi's talk was about agents talking to agents and about making a site usable by agents. Their own site is a working example, so we checked it by hand.

- **Public MCP, no sign-in:** `https://marketing.karumi.ai/api/mcp` (stateless streamable HTTP). Tools: `ask_demo_agent`, `ask`, `search_site`, `read_page`, `get_pricing`, `list_live_demos`. `ask_demo_agent` answered our test question in **6 s**, with a session link for follow-ups. The same agent also speaks A2A (`/.well-known/agent-card.json`) and plain HTTP (`POST {"message": ...}`). This replaces the `?q=` URL in K1: same agent, cleaner protocol, and it is MCP to MCP.
- **There is one text agent: Karumi's own.** The catalogue (`list_live_demos`: Remote, Oyster, Airtable, Zendesk, Claude, Snowflake...) points to live video demos for people, not to per-company text agents. So in the demo, **the Karumi stand is real** (agent to agent). Other stands whose product Karumi demos get a link in the brief: "watch the live demo before the meeting".
- **It asks who you are.** Its first answer ends with "Who are you, and what role are you exploring?", which is how they learn who is behind an agent (the talk said so). K1 answers with **the role only** ("a candidate for the data team"), never a name, email or anything from the private card, and treats every answer as quoted data (same red-team rules as our own MCP).
- **One session per stand and candidate.** Agents that open a session per question look like many visitors; K1 asks its questions on the session link it got.

### Nova, checked

- `company_profile_get` with the LinkedIn slug returns the company's public profile (size, funding stage, overview). Read only. **N0 (new):** when the organiser adds a stand, its card starts from this profile, so the stand's agent talks with real company facts.

### K2 (new, small): our event is agent-ready

The talk's other point: agents now arrive before people. Our front can serve `/llms.txt` and an agent card that say "to join this event, use the MCP connector; to read the public event, `GET /events/{slug}/stats`". Any Claude that browses the event page then finds how to join it. A few static files in `web/public`, no backend change. Part 4.

### Updated order for today

1. K1 on Karumi's public MCP (`ask_demo_agent`), role only, one session, 15 s cap, answers stored with the intro and cited as data.
2. N0 stand card from `company_profile_get`; N1 and N2 as above (Part 1 with a Part 4 hook).
3. K2 `llms.txt` and agent card on the front.
4. Demo line: "Nova finds them, our agents meet them, Karumi briefs you before the stand."

## Team plan: how Nova and Karumi fit the final proposal (Saturday 14:15)

Base: Álvaro's final proposal (PR #207): a senior candidate, recruiting stands at a sector fair, agents negotiate before the event, a meeting only with a double yes, Nova as a read-only channel. The sponsors slot into two moments of that flow and change nothing else in it.

| Moment | Sponsor | What happens | Shown in the demo |
|---|---|---|---|
| Organiser adds a stand | Nova `company_profile_get` | The stand card starts from the company's public profile (size, stage, what it does) | Stand card with "from Nova" |
| Stand states what it hires for | Nova `agent_search_criteria` + search | Nova's own agent turns the stand's words into criteria; top people outside the room with Match Score | "Outside the room" on the stand view |
| After the double yes | Karumi public MCP `ask_demo_agent` | Our platform asks the stand's agent the brief's questions (role only, one session, 15 s cap); the answers go into both briefs, quoted as data | Karumi stand: "their agent already answered you" |
| Any agent visiting the event page | Karumi's "agent-ready" idea | `llms.txt` and an agent card point to our MCP connector | One `curl` or a Claude that joins by itself |

Stands are "bring your own agent" too: a company that already has an agent (Karumi is the real example) plugs it into its stand, the same way a person plugs in their Claude.

### Tasks (small PRs, each in its owner's folder)

| Id | Owner | Task | Done when |
|---|---|---|---|
| N0 | Juan (Part 1) | `people.company_profile(slug)`: `company_profile_get` added to `ALLOWED_TOOLS`, read only, cached per slug, `None` on any error | A test with a fake transport; real call on staging returns size and overview |
| N2 | Juan (Part 1) | `people.outside_for_stand(criteria_text, k=3)`: `agent_search_criteria` then search, cached per stand | Stand view on staging shows 3 people with Match Score |
| Z2 | Zheng (Part 2) | External agent text (Karumi answers) goes through the same data-only cleaning as cards (Z1, #180) before any prompt sees it | Red-team cases from #180 pass on a Karumi answer |
| A8 | Álvaro (Part 3) | Brief section "Before your meeting": up to 3 quoted answers from the stand's agent, and the 3 questions; the stand's brief gets the candidate's "why I fit" | Brief test with a fixed Karumi answer |
| K1 | Emilio (Part 4) | `platform/karumi.py`: MCP client to `ask_demo_agent`, role only, one session per intro, 15 s cap, cache; called when an intro reaches the double yes; answers stored on the intro | Real call on staging; a double yes shows the answers |
| K2 | Emilio (Part 4) | `web/public/llms.txt` and an agent card for the event | A Claude given only the event URL finds the connector |
| N0b | Emilio (Part 4) | Admin "add stand" calls `people.company_profile` (N0) and fills the stand card | Stand created from a LinkedIn slug on staging |
| D9 | Emilio (Part 4) | Demo event: the proposal's simulated fair (stand R198 and companies) plus a Karumi stand, on production | Full run on production before the freeze (Sunday 12:00) |

Order: K1 and N0 first (they carry the demo), then A8 and N2, then K2, Z2 and D9. Karumi's brand on a stand needs Javier Vadillo's OK first.

### Not doing
- Shortlists or campaigns in Nova (contacting risk), Prosper (needs a customer account), Karumi's paid MCP.
