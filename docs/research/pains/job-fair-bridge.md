# Job fair: what our research adds

The team's plan is backend/docs/events-admin-plan.md; this page only adds evidence to it.

Notes cited by file name live in `docs/research/pains/notes/`. Kit = simulated survey, real anonymised careers. [vendor] = vendor figure.

## 1. The pain is real on each side

**Student or candidate.** Talk: "por qué soy buen fit para ese puesto, qué tres cosas tengo que preguntar".
- In a study of one CS fair (n=86, US), 48.8% were "not at all" or "slightly" confident of any follow-up; median about 5 companies visited; "Didn't have enough time to prepare" ([arXiv 2509.10717](https://arxiv.org/html/2509.10717v1); dolor_candidatos.md).
- The recurring complaint is being told to "apply through our website" ([Daily Trojan, 2025](https://dailytrojan.com/?p=232070); dolor_candidatos.md).
- People from the teams, not only HR (talk: "gente que te salve el día de cada departamento"). In the kit, 5 of 6 senior profiles ask in P11 for insiders or people who made the move, 0 of 6 for recruiters (critica_valor_final.md, G1). R031 asks for in-house lawyers at funds and servicers (P11) and "personas que ya han hecho el cambio" (P17) (revision_final.md).

**Company at the stand.** Talk: "que no haya cada chaval que vaya al stand", without repeating the pitch.
- Recruiters face "stacks of resumes", are told to "pre-screen resumes", and spend face time with non-fit candidates ([HR Dive, 2019, US](https://www.hrdive.com/news/do-career-fairs-still-have-value/554107/)).
- In large Spanish companies, HR technicians staff the booth as a first filter ([Welcome to the Jungle](https://www.welcometothejungle.com/es/articles/feria-salon-empleo-consejos)).

**Organiser.** Fairs already run meetings by hand:
- Madrid disability fair: 120 companies, 8,115 visitors, 491 quick interviews in a dedicated area plus 577 at stands ([Comunidad de Madrid](https://www.comunidad.madrid/servicios/empleo/ferias-empleo)).
- Barcelona Activa marketplaces 2025: 8 marketplaces, 40+ companies, about 900 candidates interviewed ([Barcelona Activa](https://www.barcelonactiva.cat/en/-/the-2025-employment-fair-consolidates-barcelona-as-a-meeting-point-for-talent-and-job-opportunities/2.8)).
- UNAV 2024: 609 registered, 242 attended (search extract, [UNAV report](https://www.unav.edu/documents/17025494/29735178/informe-feria-empleo-2024.pdf)). Hypothesis: a "who to meet and why" brief raises attendance; untested.

## 2. Who pays, and price anchors

| Payer | Anchor | Source |
|---|---|---|
| Company stand | UC3M 2024 €2,950 + VAT; UB 2025 €550 / €700; Unizar 2025 €1,150-1,500 (search extracts) | [UC3M](https://forempleo.uc3m.es/empresas2024/wp-content/uploads/sites/18/2024/04/Solicitud-participacion-F2024_completo.pdf), [UB](https://ub.edu/CarreresProfessionalsFEE/web/wp-content/uploads/2024/09/Tarifes-FO-2025-cat-esp.pdf), [Unizar](https://universa.unizar.es/sites/universa/files/archivos/expoTALENT25/web%20empresas%202025/dossier%20ExpoTALENT25%202025.pdf) |
| "Encuentros con empresas" add-on | UC3M €375 + VAT per company | same UC3M form; quien_paga.md |
| Exhibitor meeting packages | Grip lets organisers sell price-per-meeting packages; claims up to 20% more event revenue [vendor] | [Skift](https://meetings.skift.com/?p=75049), [Grip](https://www.grip.events/news/80-increase-in-demand-for-events-featuring-meetings-as-the-economic-downturn-forces-organizers-to-deliver-greater-roi) |
| Organiser licence | Swapcard from ~$610/yr [vendor]; b2match €690/yr or ~€1,500 (aggregators conflict) | [Swapcard](https://www.swapcard.com/pricing-plans), [Software Advice](https://www.softwareadvice.com/virtual-event/b2match-profile/) |
| Manual marketplace | Barcelona Activa staff pre-select for the Saló de l'Ocupació; no price published | eventos_senior_y_stands.md |

Hypothesis: a shortlist-and-brief add-on priced near the €375 UC3M extra, or a fee per accepted double-yes meeting sold by the organiser to stands. LLM cost: about $550 per UC3M-sized fair (hypothesis; quien_paga.md §6).

Counter-evidence to be ready for:
- Public and 45+ fairs charge companies nothing (eventos_senior_y_stands.md).
- University career services are used to free tools: JobTeaser is "free to your institution" [vendor] ([JobTeaser](https://helpcenter.jobteaser.com/hc/en-gb/articles/24694078058140-JobTeaser-s-Premium-Offer-Evolving-to-meet-your-needs)).
- Kit: 29 of 32 hiring profiles would pay nothing or up to €30/month for a networking tool (P18, critica_valor_final.md); P18 asks about networking, not hiring.
- No survey of willingness to pay for pre-booked fair meetings, and no Spanish data on hires per fair (dolor_empresas.md).

## 3. Why agents

Latest eval (agent v2, scorer v3): `full` found 5-6 of 9 positives with 0-1 false positives, n=30, single runs ([PR #207 review](https://github.com/juanglezmag/nova-claude-hackthon/pull/207)). Caveats: the team chose the positives, there is no variance across runs, and the earlier scorer v2 found 0 of 9 (`docs/part3/README.md`).

What the conversation adds at a stand:
- The brief: why you fit and a first question, for both sides (PR #208). Three questions need Part 3.
- Agents ask what the cards do not say: "ask"-level items such as "Hiring now" come out only when asked (auditoria_encaje_codigo.md, row 34).
- The cap is a scarce signal: nobody receives more than 4 pending requests at once. Scarce signals raise acceptance: a dating "rose" raised it 3.3 points, about 20% ([NBER w17340](https://www.nber.org/papers/w17340); mecanismo_y_ia.md).

## 4. Competition and difference

- South Summit app: AI-recommended 1:1 investor meetings ([South Summit](https://www.southsummit.io/e/madrid)). Investors, not hiring; no brief.
- Brella: AI matching; most events reach 15-20% acceptance [vendor] ([report](https://www.brella.io/en-us/networkingreport2026)). We pre-screen by conversation and cap requests.
- Swapcard, Grip, b2match: profile ranking and meeting packages; no conversation, no brief.
- JobTeaser: registration layer for fairs (Talent EAE). No pre-booked slots or AI matching found (competencia.md).
- LinkedIn "Ask for a referral": a message to someone you already know ([TechCrunch, 2018](https://techcrunch.com/2018/03/19/linkedin-now-lets-job-seekers-ask-for-referrals-with-a-click-of-a-button)). We find the team member you don't know yet, with a double yes.
- LHH Career Studio: AI coaching for outplacement; no networking function found ([LHH](https://www.lhh.com/en-us/insights/career-studio-launch); critica_v4.md).

## 5. Demo fit

R153 (account executive who wants "un SaaS más tech con un ticket más alto") meets R151 (headhunting boutique for sales profiles) marked as a stand. It is a gold `mutual`, `strong` pair in `eval/gold_pairs.json`, and both are seeded (revision_final.md). Flow: double yes, then a meeting with `place` = the stand and `at` = a time. Optional: R031 has no fit in the room (no in-house fund lawyers among the 200), his agent says so, and a read-only Nova search looks for people outside the room. Prewarm Nova: it has timed out at 30 s.

| Piece | State |
|---|---|
| Agent conversation, up to 8 turns | Exists (`agents/conversation.py:58-63`) |
| Stand marked per event | In progress, #210 to #214 |
| Meeting only after double yes, with `at` and `place` | Exists, set by hand (`platform/intros.py:121-149`); screen in PR #181 |
| R151 accepts at once (seeded, no owner) | Exists: say "his agent accepts for him" |
| R151 on R153's shortlist | Guaranteed once #226 merges and Part 4 passes the event's stands; fallback `matching/cli.py judge R153 R151` |
| Reasons and one first question | Exists; three questions not built |
| Nova search for people outside the room | Exists (`Brief.outside`) |
| Slot grid, several staff per company, age guard | Not built |

## 6. Risks and lines for the jury

- AI Act: a stand's agent plus a judge deciding who gets a meeting is Annex III 4(a) high-risk today (PR #207 review). Line: "The human decides with the double yes; validate with a legal expert." Do not claim an age guard.
- Projector: QR and counts only, no names (plan, decision 3).
- The kit is not students. Seeded attendees are Madrid, 25-44, 16 of 30 employed and looking to change; the only recruiters are R151 and R198 (`backend/app/people/seed.py`). Say it: "the crowd is professionals; the engine is the same."

Likely jury questions:
1. "Why would a stand pay more?" Companies already pay €550-2,950 per stand and UC3M sells meetings at €375. We turn booth hours into pre-qualified meetings. The price is a hypothesis.
2. "What does the agent conversation add over a filter?" 5-6 of 9 expected pairs with 0-1 false positives on 30 pairs, single runs, positives chosen by us; and the brief, which a filter does not write.
3. "Isn't this high-risk AI?" Yes, Annex III 4(a). Agents only suggest; both humans say yes; the stand stays open to walk-ups. Validate with a legal expert.

## 7. What we tried and dropped

- Laid-off seniors paid for by outplacement: the seed has no 45+ and corrected kit counts weakened it (critica_v4.md).
- Discreet sector-event networking with sealed goals: its mechanisms were not built and the demo pair served neither side (critica_valor_final.md).
- More: [docs/research/pains/README.md](https://github.com/juanglezmag/nova-claude-hackthon/blob/main/docs/research/pains/README.md).
