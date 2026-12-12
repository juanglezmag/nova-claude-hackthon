# Research: real pains, customer and value proposition

Research done on 12 Dec 2026 with a research, think and validate loop (four rounds). Notes are in English or Spanish; every figure cites its source. Kit counts come from the 200-person kit (survey simulated, careers real anonymised).

| Folder / file | What it is |
|---|---|
| `reports/Agentes personales y nicho networking.md` | Does the agent idea solve the problem; bring-your-own-agent via MCP; niche |
| `reports/Eventos y búsqueda discreta nicho.md`, `reports/Búsqueda de empleo discreta.md` | Earlier reports (events niche, discreet job search) |
| `notes/Foros de empleo dolor y propuesta/propuesta_v1.md` … `propuesta_v4.md` | The four proposals, one per round |
| `notes/Foros de empleo dolor y propuesta/critica_v1.md` … | The validator's critique of each round |
| `notes/Foros de empleo dolor y propuesta/*.md` (rest) | Research notes: candidate and employer pains, who pays, competition, kit analysis, premium meeting programs, regular attendees, fresh-eyes pains, LinkedIn, sector events |
| `notes/Agentes personales y nicho networking/` | Notes behind the agents report |
| `notes/Entrevistas simuladas ideas/` | Simulated interviews of 80 kit personas (role-play, not evidence) |

Outcome of round 4: the winning pain is people laid off in a collective dismissal who must reactivate their network, paid for by the mandatory outplacement plan (art. 51.10 ET, RD 1483/2012; validate with a legal expert). Runner-up: migrants and returnees rebuilding a network. See `propuesta_v4.md` and `critica_v4.md`.

**Final validator verdict (critica_v4.md): ready with caveats, 0 fatal, 5 serious.** The 52% "found a job through contacts" figure is from LHH 2019; LHH's 2026 report (2025 data) gives 30% via network vs 40% via digital tools, higher for senior profiles. Corrected kit counts drop the outplacement pain to about 15/30, below migrants (22) and over-45s (20). Strongest option: merge pains 1 and 3 into "senior professional in transition" (28 kit profiles). Ministry data: 37,372 people affected by collective dismissals in 2024. Why AI is still untested: run the ablation or say so on stage.

## Final proposal (round 5, after the team meeting of 12 Dec)

`propuesta_final.md`, validated by `critica_v5.md` (ready with caveats, 0 fatal). It keeps the team's model (`decisiones_reunion.md`): free for candidates, recruiting stands pay, the organiser profits.

- Target: experienced professional (45+) still employed, with the exit in the air, who attends sector events (kit funnel 112 → 28 → 13 → 6). Stand: recruiters with an unfilled experienced profile. Demo pair R141 × R198.
- Where: talent zones of sector fairs (WORKinn at BIEMH, Talent Arena at MWC); 45+ public encounters only as the channel for the unemployed. Demo event with a fictional name.
- Money (hypotheses): organiser fee per event first; per accepted meeting where stands already pay.
- Mechanism: the agent-to-agent negotiation is central (ask tier with conditional reveal, sealed check fits / does not fit / no data, judge with an age guard, double yes that creates a meeting; the conditional reveal, the sealed check and the age guard are not built). The ablation measures how much the conversation adds; it does not decide whether to cut it.

## Final review (supersedes parts of the final proposal)

`revision_final.md`, from a code audit (`auditoria_encaje_codigo.md`) and a value critique (`critica_valor_final.md`). The 45+ persona is not in the product (the seed only takes Madrid attendees aged 25-44), and the demo pair R141 × R198 helped neither side. Revised: Madrid professionals who are employed and want to change jobs without their company finding out (16 of 30 seeded attendees), demo pair R153 × R151 (gold, mutual, strong). Measured since (#154, #201): agent v2 + scorer v3, `full`: 5-6 of 9 positives, 0-1 false positives (n = 30, team-chosen positives, single runs). With scorer v2, `full` found 0 of 9.
