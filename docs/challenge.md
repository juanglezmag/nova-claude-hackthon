# The Challenge · Claude Community × Nova Hackathon (Edition 02)

Source: `Nova_Hackathon_The_Challenge.pdf` (challenge presentation, 10 slides).

- **Title:** Reinventing Networking in the AI Era
- **Format:** 48-hour hackathon
- **When:** December 11-13, 2026
- **Where:** Nova House, Madrid
- **Organizers:** Claude Community × Nova, with Karumi and Prosper

## The challenge

> Build AI solutions that help people connect professionally.

## Start with the problem

Real problems presented by the organizers:

| Quote | Profile |
|---|---|
| "In architecture there are no job postings, there's 'knowing someone.'" | Architect, Seville |
| "I write thoughtful LinkedIn messages and nobody replies." | Product manager, Barcelona |
| "Back home I had a 15-year network. Here nobody knows who I am." | UX/UI designer, Málaga |
| "I don't know what to say or who to write to without being a pest." | Process engineer, Vigo |
| "At meetups it's always the same people, talking to each other." | Account executive, Madrid |
| "Changing jobs without my company finding out." | Solar energy engineer, Zaragoza |

## The data

The kit lives in [`kit_hackathon_networking/`](../kit_hackathon_networking/LEEME.md). It combines real, anonymized profiles of professionals in Spain with the networking problems Nova sees among its members.

| Figure | What it is |
|---|---|
| 200 | people answering 26 questions |
| 788 | stages of their work history |
| 655 | companies, all fictional |
| 415 | relationships: who knows whom |

How to use it, according to the organizers:

1. The kit comes from BuilderBase › Resources: an Excel file to read by hand, plus a CSV and a JSON per table for your agents.
2. Join the tables by id: each person's id (`R001`…) links `respuestas`, `historial_laboral` and `relaciones`. Companies join on `empresa_id`.
3. Work with Claude Code on the repo. You can also "interview" the 80 people with `P19 = "Sí"` using `prompt_entrevista.txt`.

Example prompts they suggest:

```text
> Read json/respuestas.json and group the P12 frustrations into 5 problems, with how many people mention each
> Who in R007's network knows someone inside the target companies in their P26?
> Play R129 using prompt_entrevista.txt: I'm going to interview you
```

The 5 tables: `respuestas` (one row per person), `historial_laboral` (work history), `empresas` (all fictional), `relaciones` (who knows whom) and `cuestionario` (what each column means).

## Suggested focus areas

They want a variety of projects:

1. LinkedIn is broken: AI social networks
2. New types of events with AI
3. New types of communities
4. Agents that connect, advise or manage
5. Mentoring
6. Networks within companies
7. Different ways of finding jobs (interns, blue collar)
8. Your own idea ("We also value creativity")

## What you submit (Sunday 13, 3:30 PM)

1. A working product, with a link to the repo.
2. Up to 5 slides: problem, user, product, business and next steps.
3. A 1-minute video, in case the live demo fails.

## How it's judged

| Weight | Criterion | What the jury looks at |
|---|---|---|
| 50% | MVP | Works live, technical depth, good use of Claude and real use of the data |
| 25% | Business | A clear problem and user, who pays and why, and why now |
| 25% | Pitch | A clear story, a live demo (not a video) and on time |

Demo: 5 min + 3 min Q&A.

Jury: Javier Vadillo (Karumi), Ramón (Nova), Eduardo (Claude Community Madrid) and Cristian (Nova).

## Schedule

| Day | Time | What |
|---|---|---|
| Fri 11 | 6:00 PM | Doors open |
| | 6:30 PM | Opening |
| | 7:00 PM | Claude brief and credits |
| | 7:15 PM | Challenge presentation |
| | **7:45 PM** | **Teams form, build starts** |
| | 9:00 PM | Dinner: pizza |
| | 11:00 PM | Office closes |
| Sat 12 | 9:00 AM | Doors open, breakfast |
| | 12:00 PM | Karumi talk |
| | 1:30 PM | Lunch: paella |
| | 3:30 PM | Cristian's talk |
| | 8:00 PM | Dinner: burgers |
| | 10:00 PM | Office closes |
| Sun 13 | 9:00 AM | Doors open |
| | 12:00 PM | Eduardo's talk |
| | 1:00 PM | Lunch: wraps |
| | **3:30 PM** | **Build stops, submit** |
| | 3:30 PM | Demos: 5 min + 3 min Q&A |
| | 6:00 PM | Jury deliberation |
| | **6:30 PM** | **Prizes and drinks** |
