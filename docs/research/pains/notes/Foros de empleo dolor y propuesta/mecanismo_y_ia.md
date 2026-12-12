# Mechanism design and AI in job matching at hiring events: what works, and is an agent needed?

Scope: evidence for the job-fair engine (per-person agent, shortlist, 6-8 turn agent-to-agent conversation, judge, brief, sealed mediator, double opt-in, cap of 4 pending requests). Research cut-off: 12 Dec 2026. Tool budget limited to ~16 calls, so several items are flagged as gaps rather than guessed.

## 1. Market design evidence: signaling, scheduling, centralised vs decentralised matching

### Takeaway
Scarce, credible preference signals are the best-evidenced lever: in residency (ERAS/NRMP) they are the strongest predictor of interview invitation and rank-list placement, in the AEA economics market they raise interview odds, and in a Korean dating field experiment a scarce "rose" raised acceptance by about 20% without crowding out other offers. The effect depends on scarcity (credibility), not on the message text.

### Cited Findings
- Coles, Kushnir & Niederle formalise preference signaling: adding a signaling mechanism increases worker welfare and the number of matches; firm welfare effect is ambiguous; value is highest in balanced markets. Signals only work if credible, because cheap declarations of interest carry almost no information. AEJ: Micro 5(2) 2013, 99-134. [NBER w16185](https://www.nber.org/system/files/working_papers/w16185/w16185.pdf); [RePEc](https://econpapers.repec.org/RePEc:aea:aejmic:v:5:y:2013:i:2:p:99-134)
- AEA job market signal: each applicant may send a signal of particular interest to at most two employers, in a fixed window (10 Nov to 1 Dec). [AEA signaling guide](https://ftp.aeaweb.org/joe/signal/signaling.pdf)
- Secondary summary: sending an AEA signal "appears to increase the likelihood of getting an interview by about 7 percent" (units, percent vs percentage points, not verified against the JEP tables). [Richmond Fed Econ Focus 2015](https://www.richmondfed.org/publications/research/econ_focus/2015/q4/profession); primary paper: Coles et al., "The Job Market for New Economists: A Market Design Perspective", JEP 24(4) 2010. [core.ac.uk PDF](https://core.ac.uk/download/28937976.pdf)
- Lee, Niederle, Kim & Kim, Korean online dating field experiment (613 participants): attaching a scarce "virtual rose" raised acceptance by 3.3 percentage points, about a 20% increase; not explained by attention or hidden quality; roses increased the total number of dates rather than crowding out unroseed offers. Published in Experimental Economics 18(4) 2015 (published figures not re-checked against working paper). [NBER w17340](https://www.nber.org/papers/w17340); [Cambridge](https://core-cms.cambridgecore.org/core/journals/experimental-economics/article/propose-with-a-rose-signaling-in-internet-dating-markets/290AAE39D01B06D28169C646242F2788)
- Residency signaling (NRMP conference slides, Nov 2025): in Anesthesiology and Internal Medicine data, applicants who signaled got more interview invitations, better rank-list placement and better match outcomes; for 2025 Internal Medicine signals were "the strongest predictor of interview invitation and placement on ROL". Slides note not all variables modelled. [NRMP slides](https://www.nrmp.org/wp-content/uploads/2025/11/NRMP-conference-program-signaling-for-dissemination.pdf)
- AAMC, 2025 ERAS cycle (21 specialties): signaling did not guarantee an interview; not signaling greatly decreased the odds but did not completely preclude an invitation. [AAMC](https://www.aamc.org/media/81251/download)
- Orthopaedic surgery 2023-24 (retrospective, single specialty): signaled programs supplied ~79% of interview offers; 90% of matched applicants matched at a program they had signaled. [PMC12366994](https://pmc.ncbi.nlm.nih.gov/articles/PMC12366994)
- NRMP published its first report on program signaling and outcomes beyond interview selection (Sept 2026), covering rank-list placement and Match outcomes across cycles and specialties; figures not extracted here. [NRMP news](https://www.nrmp.org/about/news/2026/09/nrmp-publishes-first-ever-report-on-program-signaling/); [report PDF](https://www.nrmp.org/wp-content/uploads/2026/09/Program-Signaling-Tech-Report.pdf)
- Online labor market field experiment: letting employers state how much they value experience (cheap talk, searchable) raised platform transaction volume ~3%, via better match quality rather than more matches. [NBER w29445](https://www.nber.org/system/files/working_papers/w29445/revisions/w29445.rev0.pdf)
- Costly applicant signals on a platform (MIT IDE): an "Available Now" badge for ~$0.30/week was rented by nearly 40% of active workers; renters were already stronger performers and two years later still got ~50% more employer invites (selection, not purely causal). [MIT IDE](https://ide.mit.edu/?p=47337)
- Callback rates conflate employer interest with expected acceptance; Kessler, Low & Sullivan propose incentivised resume rating. [NBER w25800](https://nber.org/system/files/working_papers/w25800/w25800.pdf)

### Inferences
- The cap of 4 pending requests is a scarce signal in the Coles/roses sense; this is the part of the design with the strongest external evidence. Keep it, make the scarcity visible to the receiver ("this is 1 of their 4"), and consider a smaller "priority" tier (1-2 super-signals, like AEA's 2 or the single rose). [SPECULATION on exact number]
- Signal value comes from scarcity, not from eloquence; an LLM-written pitch attached to the request does not add credibility and may subtract it (see earlier finding on AI-written messages). [SPECULATION]
- Evidence is about interview/acceptance rates, not long-run job performance or retention.

### Gaps
- No primary, verified effect size for AEA signals (JEP tables not read).
- No peer-reviewed evidence found on Korean job platforms with signals (only the Korean dating experiment); not searched in depth.
- No evidence found comparing centralised (deferred-acceptance style) vs decentralised scheduling specifically at job fairs.

## 2. What a pre-screen should ask: structured interviews and work samples

### Takeaway
After Sackett et al. (2022) corrected range-restriction overcorrection, structured interviews top the validity ranking (r = .42), followed by job knowledge (.40), empirically keyed biodata (.38), work samples (.33) and cognitive ability (.31). A pre-screen should therefore be structured (same job-related questions, anchored scoring), not free chat.

### Cited Findings
- Sackett, Zhang, Berry & Lievens (2022), J. Applied Psychology 107, 2040-2068: prior meta-analyses overcorrected for range restriction; most predictors keep their rank but mean validities drop by .10-.20. [SMU record](https://ink.library.smu.edu.sg/lkcsb_research/6894)
- Revised operational validities: structured interview .42, job knowledge .40, empirically keyed biodata .38, work sample .33, cognitive ability .31, interests .24 (vs .10 in Schmidt & Hunter 1998); contextualised personality much stronger than general personality. [SIOP TIP](https://www.siop.org/tip-article/is-cognitive-ability-the-best-predictor-of-job-performance)
- Contested: commentary argues the "cognitive ability dethroned" reading is an overreading and the "horse race" framing should end; another argues the revised estimates rest on assumptions. [Cambridge IOP commentary](https://cambridge.org/core/services/aop-cambridge-core/content/view/E0A71A70C4C860B324399076B774F46F/S1754942623000275a.pdf/interpreting-validity-evidence-it-is-time-to-end-the-horse-race.pdf); [Sackett et al. focal article](https://resolve.cambridge.org/core/services/aop-cambridge-core/content/view/A20984B138319E3D432E643978BF026D/S175494262300024Xa.pdf/revisiting-the-design-of-selection-systems-in-light-of-new-findings-regarding-the-validity-of-widely-used-predictors.pdf)

### Inferences
- The agent conversation's defensible role is to run a structured interview: fixed job-relevant questions, follow-ups only to disambiguate, scoring rubric anchored before the conversation. Free-form agent "chemistry" talk resembles an unstructured interview, the weaker predictor. [SPECULATION, unstructured validity not retrieved]
- For a fair, the pre-screen should ask: must-haves (location, availability, salary band, work permit; as private fields via the mediator), 2-3 job-knowledge/behavioural questions tied to the role, and one work-sample-like prompt ("how would you approach X") whose answer becomes the "first question" in the brief.

### Gaps
- Unstructured interview validity value in Sackett 2022 not retrieved.
- No evidence on validity of an AI simulating the candidate (as opposed to interviewing the real candidate).

## 3. LLM screening and AI interviews: accuracy, bias, legal, acceptance

### Takeaway
AI interviewing the real candidate has the best field evidence (Jabarian & Henkel: +12% offers, ~17% better 30-day retention, 78% chose AI when offered). LLM screening of documents shows large name bias and strong self-preference for LLM-written text. Candidate trust is low (26%). Employment AI is high-risk under the EU AI Act, with Annex III obligations now applying from 2 Dec 2027 after the Digital Omnibus. Validar con un experto humano.

### Cited Findings
- Jabarian & Henkel natural field experiment (working paper, not peer reviewed), ~70,000 applicants for customer-service jobs at PSG Global Solutions, randomised to human recruiter, AI voice agent, or choice; humans made all hiring decisions. Offers 9.73% (AI) vs 8.70% (human), ~12% higher; 30-day retention reported as +17% (abstract) or +16% (Booth write-up); 78% chose AI when given the choice; AI interviews rated less natural but overall satisfaction similar; gains attributed to more structured, consistent interviews that still used follow-ups; ~60% of recruiters predicted AI would be worse; ~7% technical issues. [Marginal Revolution](https://marginalrevolution.com/marginalrevolution/2025/09/ai-led-job-interviews.html); [Chicago Booth Review](https://chicagobooth.edu/review/2026/march/does-ai-beat-humans-recruiting)
- Wilson & Caliskan (AIES 2024): across 550+ resumes and embedding-based retrieval models, white-associated names favoured in 85.1% of cases, female-associated in 11.1%; Black male names never favoured over white male names. [arXiv 2407.20371](https://arxiv.org/abs/2407.20371); [UW News](https://www.washington.edu/news/2024-10-31/ai-bias-resume-screening-race-gender)
- Xu, Li & Jiang (AIES/EAAMO 2025): LLMs prefer LLM-written resumes over human-written ones (self-preference 67-82% in arXiv v3; 68-92% in proceedings abstract); in simulated pipelines over 24 occupations, candidates using the same LLM as the evaluator were 23-60% more likely to be shortlisted; simple self-recognition interventions cut bias by over 60%. [arXiv 2509.00462](https://arxiv.org/abs/2509.00462); [AIES](https://ojs.aaai.org/index.php/AIES/article/view/36755)
- Gartner (press release 31 Jul 2025): only 26% of applicants trust AI to evaluate them fairly, while 52% believe AI screens their applications; 32% fear AI could wrongly reject them; 25% say trust in the employer declines when AI is part of evaluation; 39% used AI in their own applications (4Q24, n=3,290). [Gartner](https://www.gartner.com/en/newsroom/press-releases/2025-07-31-gartner-survey-shows-just-26-percent-of-job-applicants-trust-ai-will-fairly-evaluate-them)
- EU AI Act: employment is in Annex III (high-risk). The Digital Omnibus on AI (Regulation (EU) 2026/1744, 8 Jul 2026; Council final approval 29 Jun 2026) moves stand-alone Annex III obligations to 2 Dec 2027 (Annex I embedded systems 2 Aug 2028); Art. 50(2) AI-generated content marking for systems placed on market before 2 Aug 2026 due 2 Dec 2026; proposal to drop registration of self-assessed non-high-risk Annex III systems was not adopted. [EP legislative train](https://www.europarl.europa.eu/legislative-train/package-digital-package/file-digital-omnibus-on-ai); [AKOS FAQ](https://www.akos-rs.si/en/umetna-inteligenca/explore/frequently-asked-questions-and-answers/digital-omnibus-on-artificial-intelligence); [Lewis Silkin](https://lewissilkin.com/insights/2026/07/09/council-of-the-eu-gives-ai-omnibus-final-green-light-102nbb1); [DLA Piper](https://www.dlapiper.com/en/insights/publications/law-in-tech/2026/digital-omnibus-on-ai). Validar con un experto humano.

### Inferences
- A system that ranks or filters candidates for recruitment (shortlist + judge score) is very likely Annex III high-risk; for a hackathon demo this is fine, but a real deployment at a fair needs risk management, human oversight, logging and transparency by Dec 2027. [SPECULATION, validar con un experto humano]
- Design implications: strip names/photos/protected attributes before the judge; never let the judge read LLM-polished text from one side and raw text from the other (self-preference); the human always decides (double opt-in already does this); tell candidates clearly that AI is involved (trust is low).
- The strongest AI evidence is for "AI interviews the real person, structured", not for "AI twin speaks for the person". The engine's interview-to-build-the-profile step is the evidence-backed part.

### Gaps
- Pew 2023/2025 data on AI in hiring not retrieved this round.
- No study found on acceptance of agent-to-agent pre-screening specifically.

## 4. Feedback and ghosting reduction

### Takeaway
Ghosting is common (about half of US candidates report it in Greenhouse surveys) but I found no rigorous causal evidence that guaranteed-reply mechanisms improve hiring outcomes; the evidence is vendor survey data.

### Cited Findings
- [VENDOR] Greenhouse 2024 Candidate Experience Report: 52% of candidates report being ghosted, down from 67% the year before (also reported by Axios). [Axios](https://www.axios.com/2024/09/24/greenhouse-job-ghosting-hiring-rejection-email); [Greenhouse](https://greenhouse.com/uk/blog/key-learnings-from-the-2022-greenhouse-candidate-experience-report)
- [VENDOR] Greenhouse 2024 State of Job Hunting: 61% ghosted after interviews; 18-22% of jobs posted on Greenhouse in any quarter classed as ghost jobs. [Greenhouse](https://www.greenhouse.com/blog/greenhouse-2024-state-of-job-hunting-report); [PR Newswire](https://prnewswire.com/news-releases/anxious-yet-undeterred-48-of-us-workers-surveyed-say-they-are-on-the-job-hunt-despite-hurdles-like-phantom-jobs-ghosting-bias-and-ai-bot-vs-bot-market-302327722.html)

### Inferences
- A guaranteed close-out (every request gets accept/decline within N hours, with a one-line reason chosen from a list) is cheap to build and directly targets the measured pain; the cap of 4 pending requests creates the pressure for receivers to answer to free slots. [SPECULATION, no causal evidence found]

### Gaps
- No peer-reviewed evidence on effect of candidate feedback on employer brand or re-application.

## 5. Does pre-event scheduling raise meetings held at fairs?

### Takeaway
No vendor publishes a meetings-held vs meetings-scheduled rate; available numbers are acceptance rates and unverified benchmarks. Treat any "pre-scheduling raises meetings" claim as unproven.

### Cited Findings
- [VENDOR] Brella: 2 in 5 meeting requests are accepted at in-person events (2022 trends page); its metrics track acceptance and pre-engagement, not whether meetings happened. [Brella trends](https://www.brella.io/event-networking-trends); [Brella help](https://help.brella.io/what-do-the-pre-engagement-metrics-mean)
- [VENDOR] Converve suggests a kept-meeting rate target of 80%+ and cites 80-90% show rates for pre-booked meetings with reminders and 35-50% overall trade-show no-show; underlying reports unverified. [Converve](https://converve.com/event-networking-blog/kpi-framework-b2b-event-matchmaking)
- [VENDOR] Jublia: ~40% of pre-scheduled meetings fail to materialise (own analysis, methodology not public). [Jublia](https://www.jublia.com/blog/why-meeting-fulfillment-is-the-metric-that-actually-matters-from-your-b2b-event)
- [VENDOR] PheedLoop: one in five registered attendees does not show up. [PheedLoop](https://pheedloop.com/blog/event-data-lab-report-5)

### Inferences
- Concrete slots + reminders + mutual opt-in are the levers vendors cite; the team should measure kept-meeting rate itself at the demo (meetings held / meetings accepted), since that number is missing in the market. [SPECULATION]

### Gaps
- No controlled evidence on pre-scheduling vs walk-in at job fairs specifically.

## 6. Single structured LLM call vs multi-turn agent dialogue

### Takeaway
Evidence says multi-turn dialogue adds value when it elicits information that is not yet written down (interactive elicitation beats written prompts; AI interviews beat humans via structured follow-ups). Evidence that two AI twins talking to each other predicts real-world fit is weak: the 2611.28692 preprint finds a modest signal (rho 0.277; partial rho 0.16 beyond questionnaires) and the main pre-registered contrast crosses zero. Agent marketplaces show strong first-proposal bias. So: the agent earns its place on elicitation from the human, not on twin-to-twin chat.

### Cited Findings
- Ye et al., "Can Your AI Twin Meet People for You?..." arXiv 2611.28692 (v1 21 Nov 2026, v2 1 Dec 2026; unreviewed): 710 twins from CANDOR conversations, 5,680 simulated first conversations, 355 held-out pairs. Twin conversation predicts real liking rho = 0.277; adds information beyond questionnaires and rating history (partial rho 0.16 [0.05, 0.26]); signal comes from the conversation, not the persona text; twin-conversation reader 0.321 vs real conversation; voice-matching hurt (-0.183); giving twins past ratings did not help (anchoring); a learned appraisal head added +0.059 [0.001, 0.115] (exploratory); pre-specified primary contrast +0.056 [-0.001, 0.111] crosses zero. Domain is social liking, not hiring. [arXiv](https://arxiv.org/abs/2611.28692)
- Li, Tamkin, Goodman & Andreas, GATE (ICLR 2025): LMs that interactively question users produce more informative preference specifications than user-written prompts or examples in content recommendation and email validation; match baselines in moral reasoning; users report less effort and surfacing of considerations they had not anticipated. [arXiv 2310.11589](https://arxiv.org/abs/2310.11589); [ICLR](https://iclr.cc/virtual/2025/poster/29967)
- Microsoft Magentic Marketplace (arXiv 2510.25779, Oct 2025): agent buyers show strong first-proposal bias (first proposals selected 60-100% vs near zero for third; 10-30x advantage for first responders); frontier models approach optimal welfare only under ideal search; under poorer search they contact few businesses. [arXiv](https://arxiv.org/abs/2510.25779)
- Jabarian & Henkel (see section 3): gains attributed to structured interviews with follow-up questions, i.e. multi-turn elicitation with the real person. [Chicago Booth Review](https://chicagobooth.edu/review/2026/march/does-ai-beat-humans-recruiting)

### Inferences
Comparison for the "why agents?" feedback:

| Design | What it can do | What it cannot do | Evidence |
|---|---|---|---|
| (a) Form + attribute matching | Hard filters (location, salary band, permit, stack); explainable; cheap; low bias surface | Capture tacit preferences, trade-offs, "what I actually want" | GATE: written specs are less informative than elicited ones |
| (b) One LLM call over both profiles | Semantic fit, reasons, first question; deterministic-ish, auditable, 1 call per pair | Ask the missing question; probe private fields; resolve ambiguity | Self-preference and name bias risks apply equally |
| (c) Agent-to-agent dialogue (current) | Asks questions only the other side cares about; private info surfaces only if asked (mediator) | Strong evidence it predicts real fit; risk of first-proposal bias, anchoring, cost x N pairs | 2611.28692: modest, partly non-significant; Magentic: biases |
| (d) Agent interviews the human (structured), then (a)+(b) | Elicits tacit preferences and structured-interview data from the real person | Simulate the other side | Jabarian & Henkel; GATE; Sackett (structured interview .42) |

- Recommended answer to "why agents if you already know what you want?": you often do not know, or have not written it down; the agent's job is elicitation (asking the candidate and the recruiter the 3-5 questions a form misses), which is evidence-backed. Matching itself can be (a) hard filters + (b) one structured LLM call, which is cheaper and more auditable. Keep agent-to-agent dialogue only as a narrow "clarification round" when (b) flags an unknown that blocks the decision (e.g. salary band vs private expectation via the sealed mediator), capped to 2-3 turns. [SPECULATION on exact split]
- Run an ablation in the demo if time allows: same pairs scored by (b) vs (c); if (c) does not change the shortlist or brief in a meaningful share of cases, drop it. [SPECULATION]
- Mitigate known agent biases: randomise order of candidates shown to the judge (first-proposal bias), anonymise, and score all pairs with the same rubric.

### Gaps
- No hiring-specific study comparing single-call vs multi-turn agent matching quality against real outcomes.
- 2611.28692 is a dating/liking context and unreviewed; transfer to hiring unknown.
