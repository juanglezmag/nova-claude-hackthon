# Company agents: person to company

Status 12 Dec, 19:00. Person-to-person agents work. This adds the other side of the job fair: each partner stand is
the **company's agent** (its hiring team and one team), built only from the company's own public pages, so a
candidate's agent talks to "Prosper AI · Hiring" about real roles, requirements and ways of working.

## What each company looks for (their own pages, read today)

| Company | Ways of working | Who they hire | Open roles near us | Source |
|---|---|---|---|---|
| Karumi (YC F25) | In person, founders next to you, ship in week one; do things that don't scale, ego is the enemy, hard opinions loosely held | People who ship, go deep, own it end to end; a link beats a cover letter | Product Engineer (Madrid), AI/ML Harness Engineer (Madrid/NY, new grads ok), FDE, Customer Success, Marketing | karumi.ai/careers.md, YC jobs |
| Prosper AI | Founder mindset: ownership and hard work; ex-MIT/HBS/Bain, olympiad medalists; $35M raised | Rigorous technical degree; 2+ years end to end (AI Engineer), more for senior roles; product, ops or consulting for PMs | AI Product Manager (Madrid, Barcelona), AI Engineer, Product Engineer, FDE (Barcelona office; FDE 3-4 days) | jobs.ashbyhq.com/prosper-ai |
| Nova | 12 principles: members first, humble top performers, bar raisers, true owners, critical challengers, lean | On merit, the same assessment for everyone | None open today (LinkedIn first) | novatalent.com/careers |
| Claude Community | A community, not an employer; Anthropic's principle "do the simple thing that works" | Builders with Claude; Anthropic values what you can do, not where you learned it | None (Anthropic roles only on anthropic.com/careers) | anthropic.com/careers; the community's own offer is written by us, marked in the JSON |

Not used: the LinkedIn job pulled for "Nova" (Senior Electrical Engineer, Fremont) belongs to another company.

## How it works (no contract change)

- `docs/company-agents/company_agents.json`: two agents per company (hiring, team), each a profile in the fields of
  the bring-your-own-agent tool: `summary`, `wants` (the profiles they hire, with requirements), `offers` (roles,
  process, culture), `ask` (said only if asked: salary bands, office days), `style` ("speak as the team, we, never as
  one person").
- `backend/scripts/company_agents.py` puts them on the event's stand profiles through
  `POST /profiles/{pid}/agent-profile` (owner token), the same path as a connected agent. Part 2 builds the card.
- Company route (#214, decided by the captain): at the fair a candidate talks only to each company's hiring agent (one
  per company, at most 4). Who is hiring and who is a team, and the company, come only from the organiser's StandInfo
  (`role`, `company`); `scripts/company_agents.py --event SLUG` sets them from this JSON. The hiring agent's `style` says
  it names one team when it closes. The meeting (C10) goes to the single team named in its closing turn, or to the
  company's only team; the reason shown to the candidate is the judge's public reason (<=120 characters). A company
  whose hiring agent has no card is fronted by its team agent; one with no agent card is skipped with a log. One meeting
  per person and company, direct or routed. Only a run by a person someone owns books (not seeded warm-up runs).
- Applied to production at 18:50: the stands now read "Karumi · Hiring", "Prosper AI · Engineering", etc.

## Checked on production (two candidates through the real UI, deleted after; run on the first version of the data, before the review corrections)

- **Fits:** physics degree, 3 years MBB operations in hospitals, product owner at a health-tech startup, wants an AI PM
  role in Madrid or Barcelona. Top match **Prosper AI · Hiring, 90/100**, why: "Prosper busca AI Product Managers en
  Madrid o Barcelona con título técnico… encaja con el dominio". First question about the hybrid 3-4 days in Barcelona.
- **Does not fit:** primary school teacher, no programming, wants a part-time community role. Prosper and Karumi said
  no; **Nova · Talent 30/100** ("no open roles"); one match, **Claude Community · Madrid 60/100** (help organise meetups).
- Runs: 14 conversations in ~40 s each.

## What is left, by owner

| # | Owner | Task | Why |
|---|---|---|---|
| 1 | Álvaro (Part 3) | First question direction and name: "Prosper podría preguntar a Laura" should be the candidate asking the company; "Marta podría preguntar a Claude" takes the first word of "Claude Community · Madrid" as a first name. Use the whole name when `display_name` contains " · ". | Seen on both runs |
| 2 | Álvaro + Zheng (Parts 3, 2) | One language per brief, the user's (English UI and CV gave a Spanish brief; reported on #6) | Demo with an English profile |
| 3 | Juan (Part 1) | Optional: refresh each company's facts from Nova's `company_profile_get` (size, sector) | Uses the Nova MCP on the company side |
| 4 | Emilio (Part 4) | Front: on each company card, "Talk to their agent" shows what the company agent wants (from the stand row) | Makes the company agent visible before the run |
| 5 | All | Demo script: one candidate who fits Prosper (above) and one who does not; show the honest "no" | The jury sees the agent saying no |

Vision, not for Sunday: the company writes and owns its agent from the organiser panel (one per department, with
time slots), instead of us building it from public pages.
