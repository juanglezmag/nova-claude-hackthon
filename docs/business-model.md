# Beforehand at university job fairs

**Offer to test · €400 per stand per fair, before VAT.** Candidates join free. The employer pays to spend more recruiter time with people who meet the role's requirements. The organiser sells the add-on with the stand and keeps €120. Beforehand receives €280 before costs. The price, split and demand are unvalidated.

Start with **one Spanish careers service and four employers** hiring for specific openings. Ask each for a named recruiter, current requirements and staffed meeting times. Give the candidate a short list, the reason for each recommendation and a first question. Count attended meetings separately from software suggestions, reservations and human acceptances.

## What the buyer can already get

| Published evidence | What to test |
|---|---|
| [UPV 2025](https://www.upv.es/noticias-upv/noticia-15235-balance-del-fo-es.html) recorded 7,435 visitors and 41,798 CV submissions over two days. Wristbands already made sharing easier. | How many recruiter hours go to screening and scheduling after collection? The submission count alone tells us nothing about unread CVs. |
| [UC3M Forempleo 2025, pp. 2–3](https://forempleo.uc3m.es/visitantes2025/wp-content/uploads/sites/20/2025/04/Dossier_Forempleo_2025.pdf#page=3) charged €3,000 for a stand. Its €375 add-on included a room and CV collection. The company selected and invited candidates, with space for a group of 10–12. | Can an employer save enough work to buy our service? Can the organiser earn €120 alongside its existing offer without displacing room sales? |
| [Zaragoza expoTALENT 2025, p. 15](https://universa.unizar.es/sites/universa/files/archivos/expoTALENT25/web%20empresas%202025/dossier%20ExpoTALENT25%202025.pdf#page=15) priced stands from €700 to €1,500. | Our add-on increases the stand bill by 13–57% across these price examples. Start with employers who face costly screening. |
| [Swapcard](https://help.swapcard.com/en/articles/11985775-how-to-set-up-a-hosted-buyer-event) already schedules meetings based on mutual interest. | Does a dialogue about location, availability or evidence of work prevent wasted meetings? |

At an illustrative loaded labour cost of €50/hour the fee needs **eight recruiter hours saved** to pay for itself on time alone. Ask buyers for their actual costs and the value they place on an additional qualified interview.

## A pilot a buyer can evaluate

1. **Get a price decision.** Show the offer to three careers services and three employers. Ask who can sign, which existing spend would change and whether they will order at €400. Log signed orders separately from expressions of interest.
2. **Compare like with like.** For each participating role, agree the qualification checklist in advance. Randomly split consenting candidates between the existing process and Beforehand. Use the same roles, staffing hours and capacity. Both groups retain normal stand access. Record screening, scheduling and meeting time, including time lost to no-shows.
3. **Measure qualified meetings held per recruiter-hour** in each group. Count one candidate–employer pair once, after attendance and the recruiter’s checklist are recorded. Exclude synthetic profiles and automated bookings. Audit missed fits in a sample of rejected pairs. Track follow-up interviews within 14 days and actual repeat orders.
4. **Decide.** Expand only if productivity improves without a lower follow-up rate, each participating stand gets adequate coverage and a buyer will renew at a positive contribution after delivery costs. With four employers, report raw totals by stand and treat small differences cautiously.

## What one fair could earn

| Scenario | Paying stands | Employer spend | Organiser | Beforehand before costs |
|---|---:|---:|---:|---:|
| Four pilot orders | 4 | €1,600 | €480 | €1,120 |
| 25% of 120 stands | 30 | €12,000 | €3,600 | €8,400 |
| 50% of 120 stands | 60 | €24,000 | €7,200 | €16,800 |

**Scale assumption.** If Spain hosted 80 relevant fairs with 120 stands each, full take-up would mean €3.84 million in annual employer spend. Reaching all 80 at 50% take-up would leave Beforehand €1.344 million before costs. Neither input is a verified national average. [Navarra's 2025 report, pp. 3 and 6](https://www.unav.edu/documents/d/practicas-y-empleo/informe-feria-2025) shows why the event mix matters. It counted 98 in-person employers and roughly 900 attendees on site, with 1,293 active participants online.

**Coverage and cost.** The [pipeline](../backend/app/platform/pipeline.py) reserves up to four company slots, subject to eligibility, then [ranks additional profiles](../backend/app/matching/shortlisting.py). Measure completed conversations per paid stand and the share of eligible candidates reached. Offering each of 60 companies a conversation with 1,000 candidates would require 60,000 pairs.

| Illustrative workload for 1,000 candidates | Dialogues | Dialogue cost at $0.0168 each |
|---|---:|---:|
| 4 dialogues per candidate | 4,000 | $67.20 |
| 12 dialogues per candidate | 12,000 | $201.60 |
| 60 dialogues per candidate | 60,000 | $1,008.00 |

This example assumes six uncached Sonnet 5.5 turns per pair, each with 1,000 input and 80 output tokens. At [Anthropic's base prices](https://platform.claude.com/docs/en/about-claude/pricing), six times (1,000 × $2 + 80 × $10) per million gives $0.0168. Doubling the turns at fixed tokens per turn doubles the cost. Real histories can grow.

Before quoting a margin, use the [run summary](../backend/app/platform/runs.py) to separate cached work, errors and fresh usage. Reconcile by model against billing. Add profile creation, interviews, ranking, judging, briefs, retries, hosting, support and event staffing. Convert dollars at the invoiced rate. A margin above 95% on €16,800 would require **all direct costs below €840**.

## Does dialogue earn its cost?

The [internal test](https://github.com/juanglezmag/nova-claude-hackthon/pull/201#issuecomment-7650358164) found six of nine positives with two false positives in 30 pairs. The team [adjusted thresholds using its own labels](part3/README.md). Treat this as exploratory.

Pre-label fresh candidate–role pairs with two independent reviewers, including plausible mismatches. Freeze the model, allowed information, threshold and pairs. Use the [evaluation methods](../eval/README.md) to compare the same judge on cards alone (`mediator_vault`) and with a conversation (`full`). Keep a simple attribute rule as a reference. Report errors, correct and missed fits, false positives, cost and elapsed time by method. If dialogue helps only with ambiguous cases, test running it only there.

[Five-minute demo and three-minute Q&A](pitch/rehearsal.md)
