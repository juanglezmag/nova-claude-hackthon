# Technical building blocks for a discreet job-move and warm-intro product (privacy, LLMs, 48h MVP)

Scope: privacy techniques, their reliability, how LLMs help or hurt, and a feasible 48h architecture with Claude. Research date 2026-12-11. Legal points must be validated with a human expert.

## 1. Re-identification risk of professional profiles (k-anonymity, quasi-identifiers, l-diversity)

### Takeaway
A handful of ordinary attributes is enough to single people out, and professional profiles (city + sector + role + years + employer) are far more specific than ZIP + birth date + sex. In the hackathon's own 200-person kit, every person is unique on city + sector + role + exact years, and even "area + seniority" alone leaves 17 of 200 unique. Generalization must be measured against a large reference population, never assumed.

### Cited Findings
- Sweeney: 87% (216 of 248 million) of the US population was likely unique on {5-digit ZIP, gender, date of birth}, based on 1990 census data ([Sweeney, "Simple Demographics Often Identify People Uniquely"](https://dataprivacylab.org/projects/identifiability/paper1.pdf); [CMU record](https://kilthub.cmu.edu/articles/journal_contribution/Simple_Demographics_Often_Identify_People_Uniquely/6625769)).
- Golle's replication on 2000 census data found the same triple uniquely identifies about 63% of the US population, lower than Sweeney's figure ([Golle, "Revisiting the Uniqueness of Simple Demographics in the US Population"](https://crypto.stanford.edu/~pgolle/papers/census.html)). Cite 87% only with its 1990 context.
- Narayanan & Shmatikov de-anonymized the Netflix Prize dataset (about 500,000 subscribers) with very little background knowledge, "as few as 5-10 attributes" for sparse data, and the attack is robust to imprecise background knowledge and to perturbation of the released data; auxiliary data came from public IMDb ratings ([IEEE S&P 2008, pp. 111-125, DBLP](https://dblp.uni-trier.de/rec/conf/sp/NarayananS08.html); [arXiv preprint](https://arxiv.org/abs/cs/0610105); [2019 retrospective](https://www.cs.princeton.edu/~arvindn/publications/de-anonymization-retrospective.pdf)).
- Rocher, Hendrickx & de Montjoye estimate with a generative (copula) model that 99.98% of Americans would be correctly re-identified in any dataset using 15 demographic attributes. This is a model estimate, not a measured attack rate ([Nature Communications 2019, DOI 10.1038/s41467-019-10933-3](https://link.springer.com/10.1038/s41467-019-10933-3); [PMC copy](https://pmc.ncbi.nlm.nih.gov/articles/PMC6650473)).
- l-diversity (Machanavajjhala, Gehrke, Kifer, Venkitasubramaniam, ICDE 2006) shows two failures of k-anonymity: groups with no variety in the sensitive value leak it (homogeneity), and attackers with background knowledge can still infer it ([ICDE 2006 record, DOI 10.1109/ICDE.2006.1](https://pure.psu.edu/en/publications/%E2%84%93-diversity-privacy-beyond-k-anonymity/); [full text](https://www.cs.rochester.edu/~muthuv/ldiversity.pdf)).
- The Spanish DPA (AEPD) published a technical note, "La K-anonimidad como medida de la privacidad" (2019), presenting k as a numeric gauge of re-identification exposure and stating that controllers must assess re-identification risk, including from later enrichment ([AEPD note, ES](https://www.aepd.es/guias/nota-tecnica-kanonimidad.pdf); [EN version](https://www.aepd.es/documento/nota-tecnica-kanonimidad-en.pdf)). The Article 29 WP Opinion 05/2014 (WP216) reviews k-anonymity, l-diversity, t-closeness and differential privacy and their residual risks ([WP216, ES](https://www.aepd.es/documento/wp216-es.pdf)).
- CV/LinkedIn-specific evidence is thin: an audit of AI hiring tools found that résumés containing a LinkedIn URL caused the tool to pull names, photos and employment history from LinkedIn that were absent from the résumé ([NSF PAR paper, "Resume Format, LinkedIn URLs and Other Unexpected Influences"](https://par.nsf.gov/servlets/purl/10352861)). A 2026 red-teaming method paper for research-data anonymization proposes red/blue teams to test re-identification ([Jansen et al., arXiv:2601.19575](https://arxiv.org/abs/2601.19575)); I could only verify its abstract, which reports the method, not attack outcomes.
- Own measurement on the hackathon kit (200 people, `kit_hackathon_networking/csv/respuestas.csv` + `historial_laboral.csv` + `empresas.csv`; aggregates only; the kit itself states names and companies are invented and dates shifted, see `kit_hackathon_networking/LEEME.md`):

| Quasi-identifier set | Unique (k=1) | k<5 | Median k |
|---|---|---|---|
| city + sector + role + exact years + current employer | 200/200 | 200/200 | 1 |
| city + sector + role + exact years | 200/200 | 200/200 | 1 |
| city + sector + area + seniority + years band | 182/200 | 200/200 | 1 |
| region (CCAA) + sector + area + seniority | 155/200 | 200/200 | 1 |
| region + area + seniority + employer size/type | 137/200 | 200/200 | 1 |
| area + seniority | 17/200 | 88/200 | 5 |

  Cardinalities: 30 cities, 15 regions, 117 free-text sectors, 15 areas, 6 seniority levels. Employer size buckets in `empresas.csv`: <50, 50-250, 250+, public sector, NGO, university.

### Inferences
- Free-text `sector` (117 values in 200 rows) is the biggest leak in the kit; it must be mapped to a closed taxonomy before any scoring.
- k computed inside a 200-person pool is meaningless as a privacy guarantee: the attacker (the current employer) knows its own staff list, which is a different and much smaller population. The relevant question is "how many people in my employer's world match this", not "how many in the platform".
- The real threat model is not a stranger with a public dataset; it is a motivated insider (manager, HR, colleague) who already knows the target's city, team, tenure and projects. That insider can resolve k=50 at national level down to k=1 inside one company. So the strongest control is "never show the profile to the employer at all" (blocklist), with generalization as a second layer.
- Homogeneity (l-diversity) shows up here as: if all 6 matching people work at the same company, k=6 still reveals the employer. Scoring should also check the number of distinct current employers among the matches.

### Gaps
- I found no peer-reviewed study that measures re-identification rates of anonymized CVs or job descriptions against LinkedIn. Treat any number in the pitch for "CV re-identification" as unavailable.
- Golle's figures are from 2000 data; I found no more recent replication.

## 2. LLMs as de-anonymizers and as anonymizers; adversarial testing

### Takeaway
LLMs make re-identification cheap: they infer personal attributes from unstructured text at near-human accuracy and, with web search, re-identify masked text in most cases. The same capability is the best available anonymizer when used in an adversarial loop (attacker model infers, rewriter removes the cues). Prompt-level "don't identify people" instructions do not stop retrieval.

### Cited Findings
- Staab, Vero, Balunović, Vechev, "Beyond Memorization: Violating Privacy Via Inference with Large Language Models" (ICLR 2024): on real Reddit profiles, LLMs infer attributes such as location, income and sex with up to 85% top-1 and 95% top-3 accuracy, at about 100x lower cost and 240x less time than humans; common text anonymization and model alignment were ineffective against this inference ([arXiv:2310.07298](https://arxiv.org/abs/2310.07298); [ICLR 2024 poster](https://iclr.cc/virtual/2024/poster/17964)).
- Staab, Vero, Balunović, Vechev, "Large Language Models are Advanced Anonymizers" (ICLR 2025 lists it as "Language Models are Advanced Anonymizers"): proposes adversarial anonymization, where one LLM infers attributes and another rewrites the text to remove them, in a feedback loop; it beats commercial anonymizers on both utility and privacy, even with smaller local models; tools like Presidio mainly remove structured identifiers and miss implied details; 50-person human study preferred the LLM-anonymized texts ([arXiv:2402.13846](https://arxiv.org/abs/2402.13846); [ICLR 2025 proceedings](https://proceedings.iclr.cc/paper_files/paper/2025/hash/f478b2e8ad9ff0756bf5b79fb31c330f-Abstract-Conference.html)).
- Wen & Li, "AgentDoxx: Agentic Re-identification of Anonymized Text with Web Search" (arXiv, Oct 2026): 822 synthetic interview transcripts based on real people; open-weight models without search identify 15-28%; once the target is retrieved, identification succeeds in over 88% of cases; under entity masking at least one attacker succeeds on 85.3% of a stratified sample; privacy instructions bring naming accuracy to 0% but the subject is still retrieved in up to 62% of transcripts ("suppress naming but not retrieval"); authors propose attack-informed anonymization using attack trajectories to locate identifying spans ([arXiv:2610.05586](https://arxiv.org/abs/2610.05586)). Verified from abstract only; preprint, not peer-reviewed.

### Inferences
- Adversarial test to build (directly adapted from 2402.13846 and 2610.05586):
  1. Rewriter (Sonnet) turns the raw profile into a generalized "teaser" (role family, region, company type/size, years band, achievements with numbers rounded and client names removed).
  2. Attacker (Opus, separate call, no access to the original) gets the teaser plus "you are an HR person at {employer}; list which of your employees this could be and which phrases gave it away", with the employer's staff slice from the kit as context. Also ask it to guess employer, city, exact title, and years.
  3. If the attacker names the person in its top-3, or guesses the employer, feed the cited phrases back to the rewriter and loop (max 3 rounds).
  4. Show the user a "risk report": which phrases leaked, what was generalized, final k.
- The attacker must be given the insider's knowledge (staff list), not just the text, otherwise the test underestimates risk. The kit's `historial_laboral.csv` makes this possible for the demo.
- Do not rely on a system prompt telling Claude "don't reveal identities" as a safeguard; the AgentDoxx result says instructions suppress naming but not retrieval. Enforce privacy in code (what data each call can see), not in prompts.
- Free text (achievements, "what I'm looking for") is the main leak channel; structured fields are easy to generalize, prose is not.

### Gaps
- No published benchmark specifically on professional profiles or CVs; the Reddit and interview-transcript results are the closest proxies.
- I did not verify the AgentDoxx model list or full methodology (abstract only).

## 3. Practical scoring: "how many people match this description" and generalization strategies

### Takeaway
Compute k as a count of matching records in a reference population, using a closed taxonomy for each quasi-identifier and a generalization ladder; report both k and the number of distinct employers among matches. Use the kit for the live demo and Nova Recruiter's search only as an optional "national population" estimate.

### Cited Findings
- AEPD frames k as the measure of how far subjects' anonymity is preserved, with higher k preferred, and asks controllers to assess risk from later data enrichment ([AEPD k-anonymity note](https://www.aepd.es/guias/nota-tecnica-kanonimidad.pdf)).
- ICO anonymisation guidance organizes effectiveness around identifiability, a "spectrum of identifiability" and the "motivated intruder" test; the guidance is flagged as under review after the UK Data (Use and Access) Act ([ICO: How do we ensure anonymisation is effective?](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/data-sharing/anonymisation/how-do-we-ensure-anonymisation-is-effective/)). I could only see the section headings, not the body text.
- Nova Recruiter: hackathon material describes it as an AI sourcing platform whose search covers more than 800M public profiles, with an MCP server that lets Claude search candidates and create lists; access is a staging account with Stripe test mode (repo `docs/recursos.md`, sourced from slide 05 of `Nova_Hackathon_The_Challenge.pdf`).
- Kit measurement above: going from exact attributes to region + area + seniority + company size still leaves 137/200 unique; only area + seniority gets median k=5 (own computation on `kit_hackathon_networking/csv`).

### Inferences
- Generalization ladder (apply in order until k_target is met; each step costs utility):

| Attribute | Level 0 | Level 1 | Level 2 |
|---|---|---|---|
| Location | city | region (CCAA) | "Spain" / remote |
| Current employer | name | type + size band (e.g. "fintech scale-up, 250+") | sector only |
| Title | exact title | role family (e.g. "Backend engineering") | area |
| Years | exact | band (0-2, 3-5, 6-10, 11-15, 16+) | junior/mid/senior |
| Sector | free text | closed taxonomy (~15 areas) | omitted |
| Achievements | verbatim | numbers rounded, clients/products removed | omitted |

- Two different k values matter and should both be shown: k_platform (matches in the kit, for the demo) and k_employer (matches among people at the current employer and its group). k_employer is what protects the user; for the demo it can be computed from `historial_laboral.csv` (people with the same `empresa_id`).
- Nova Recruiter as population oracle: query the MCP with the generalized description and read the result count, if the tool returns one [SPECULATION: I did not verify that Nova's MCP returns total counts rather than a page of results]. Risk: every query sends the generalized profile to a third party; send only the generalized teaser, never the raw profile. Treat it as optional; the demo should not depend on staging uptime.
- Practical algorithm for 48h: greedy generalization. Start at level 0, compute k with pandas group-by, pick the attribute whose next level raises k the most per unit of utility lost (or a fixed order: employer, title, location, years), stop at k>=k_target and distinct_employers>=2. This is a simplified Datafly-style approach; an LLM is not needed for the counting, only for mapping free text into the taxonomy.
- Suggested thresholds for the demo: k_target 10 within the platform, and "0 people at your employer can see it" enforced by blocklist. No source gives a recommended k for this use case; these are design choices.

### Gaps
- No verified information on Nova Recruiter MCP tool names, rate limits or whether it returns counts.
- No source found with a standard taxonomy mapping for Spanish job titles; the kit's `area` (15 values) is a usable proxy.

## 4. Double-blind / mutual opt-in matching and "do-not-show-to" blocklists

### Takeaway
For an MVP, server-side escrow (the platform holds identities and releases them only when both sides accept) is the right choice; private set intersection solves a stronger threat model (not trusting the platform) that a hackathon does not need. Employer-domain blocklists are necessary but leaky: recruiters, contractors, subsidiaries, ex-colleagues and clients all route around them. Even LinkedIn says it cannot guarantee its equivalent.

### Cited Findings
- LinkedIn's "Open to Work: Recruiters only" setting limits visibility to LinkedIn Recruiter users and tries to hide the status from recruiters at the user's current company, but LinkedIn states it cannot guarantee complete privacy ([LinkedIn Help 67405](https://www.linkedin.com/help/linkedin/answer/67405)). The exclusion depends on the current position being linked to the employer's company page, and recruiters contracted by the employer who do not list it are not excluded (secondary sources: [Jeff Bullas forum thread](https://www.jeffbullas.com/thread/how-can-i-use-open-to-work-without-my-employer-seeing/); [Online Tech Tips](https://www.online-tech-tips.com/best-linkedin-privacy-settings-for-job-seekers/)). These are not official and partly anecdotal.
- Private set intersection lets two parties learn only common elements, keeping the rest hidden ([NIST Privacy-Enhancing Cryptography: PSI](https://csrc.nist.gov/projects/pec/psi)). Threshold PSI for matchmaking reveals the intersection only if the overlap exceeds a threshold ([Zhao & Chow, "Can you find the one for me?", IACR ePrint 2018/184](https://eprint.iacr.org/2018/184)). A malicious-secure interest-matching protocol for mobile social networks exists from the University of Waterloo ([Xie & Hengartner, PST 2011](https://cs.uwaterloo.ca/~uhengart/publications/pst11.pdf)).

### Inferences
- MVP protocol (escrow, double opt-in):
  1. Talent publishes a teaser (pseudonym ID, generalized fields). Identity stays in a separate table.
  2. Hiring side (or intro target) expresses interest in teaser X, revealing its own identity to the talent first (asymmetry: the less exposed party reveals first).
  3. Talent sees who is interested and accepts or declines. Only on accept does the server release name/contact to that one counterparty, logged with timestamp.
  4. Revocation: talent can withdraw; already-revealed data cannot be unrevealed, so warn before step 3.
- Blocklist layers (each catches what the previous misses):
  - Current employer and its corporate group (parent, subsidiaries). In the kit, match on `empresa_id`; in reality needs a company-group database [SPECULATION: Nova's data may include company relationships; not verified].
  - Email domains of those companies (and aliases).
  - Recruiting agencies the employer uses (user-provided, since not public).
  - People: current colleagues and ex-colleagues with overlapping tenure (kit: same `empresa_id`, overlapping dates; the kit LEEME defines exactly this rule), plus clients/suppliers (kit relation type "Cliente o proveedor", 44 edges).
  - User-defined names.
- Honest limit to state in the pitch: blocklists cannot stop a non-blocked viewer from forwarding the teaser, which is why generalization (section 3) still matters.
- PSI could be shown as a "future work" slide (e.g. matching wish-lists of companies without revealing them), not built.

### Gaps
- I found no published protocol that combines PSI with an explicit consent step before reveal; the escrow design above is my own.
- No verified source on how often employers detect job searches through recruiter leaks; only anecdotes.

## 5. Leak through intermediaries in warm-intro graphs

### Takeaway
A warm intro is only safe if the introducer has no path back to the current employer that is shorter or stronger than their path to the target. This can be done with simple graph filtering on the kit's relations table; no special algorithm is needed.

### Cited Findings
- The kit's `relaciones.csv` has 415 edges among the 200 people, with relation type, context, since-date, last-contact date, closeness and "would ask for help" fields. Relation type counts: met at sector events/communities 121, city friends/acquaintances 93, online contact without real interaction 80, recruiter-candidate 44, client or supplier 44, ex-colleagues 20, study peers 11, current colleagues 2 (own computation; field semantics in `kit_hackathon_networking/LEEME.md`).
- The kit notes that the network only includes relations among these 200 people (`kit_hackathon_networking/LEEME.md`).

### Inferences
- Introducer filter (run in Python, explain with Claude):
  - Exclude anyone currently at the user's employer or its group (`historial_laboral.csv`, `actual = Sí`).
  - Exclude anyone with a direct edge to a current colleague of the user of type current/ex-colleague, client/supplier or recruiter, or with high closeness to them. This is the "1 hop to the employer" rule.
  - Prefer introducers whose edge to the user is high-trust (`confianza_para_pedir_ayuda`) and recent (`ultimo_contacto`), and whose edge to the target company is direct.
  - Score = trust(user, introducer) x strength(introducer, target) x (1 - leak(introducer, employer)), where leak is 1 for a direct tie to employer staff and decays with hop distance. Weights are design choices with no published basis.
- Show the excluded candidates and why ("excluded: was a client of your employer in 2024"). This is the most visual demo moment and makes the privacy logic legible to the jury.
- Recruiter edges deserve special handling: a recruiter who placed people at the user's employer is a classic leak path.
- The 200-person graph is small and sparse (415 edges), so many users will have zero safe introducers; the demo persona should be chosen in advance so the filter both removes someone and keeps someone.

### Gaps
- No academic source located on "leak-aware introducer selection"; the approach above is inference.

## 6. GDPR basics (validate with a human expert)

### Takeaway
Pseudonymised data is still personal data for the party that can re-identify it (the platform always can, since it holds the escrow). Generalized teasers might fall outside GDPR for a recipient with no reasonable means to re-identify, following EDPS v SRB, but the platform itself is fully in scope. Build as a GDPR controller from day one: minimization, purpose limitation, explicit consent for reveals, and a DPIA-style risk note. Validate with a human expert.

### Cited Findings
- EDPB adopted Guidelines 01/2025 on Pseudonymisation at its January 2025 plenary (press release dated 17 Jan; some commentators say 16 Jan); they cover the definition, advantages and technical safeguards of pseudonymisation; public consultation closed (deadline sources differ, 28 Feb vs 14 Mar 2025) ([EDPB press release](https://www.edpb.europa.eu/news/edpb-adopts-pseudonymisation-guidelines-and-paves-the-way-to-improve-cooperation-with_en); [EDPB consultation page](https://www.edpb.europa.eu/our-work-tools/documents/public-consultations/2025/guidelines-012025-pseudonymisation_en); [IAPP](https://iapp.org/news/a/-what-s-in-a-name-edpb-publishes-draft-guidelines-on-pseudonymization)). I did not confirm whether a final post-consultation version has been published.
- CJEU, Case C-413/23 P, EDPS v SRB, judgment of 4 September 2025 (ECLI:EU:C:2025:645): pseudonymised data is not automatically personal data for every recipient; whether it is depends on whether that recipient has means reasonably likely to re-identify. The judgment also confirmed that opinions can be personal data. Commentators disagree on who "won" (EDPS on the procedural point, SRB on the broader test) ([EUR-Lex case page](https://eur-lex.europa.eu/case/EN/C_413_23_P); [Official Journal C/2025/5551](https://eur-lex.europa.eu/eli/C/2025/5551/oj/eng); [Covington Inside Privacy](https://www.insideprivacy.com/eu-data-protection/eu-court-of-justice-clarifies-the-concept-of-personal-data-in-the-context-of-a-transfer-of-pseudonymized-data-to-third-parties/)).
- GDPR Recital 26: identifiability is assessed taking into account all means reasonably likely to be used, such as singling out, considering cost, time and available technology; anonymous information is outside the Regulation; pseudonymised data that could be attributed with additional information remains personal data ([GDPR, Regulation (EU) 2016/679, EUR-Lex](https://eur-lex.europa.eu/eli/reg/2016/679/oj)).
- AEPD: data is anonymous only when there is no reasonable likelihood anyone could identify the person, and controllers must assess re-identification risk under accountability ([AEPD k-anonymity note](https://www.aepd.es/guias/nota-tecnica-kanonimidad.pdf); [AEPD blog: Anonimización y seudonimización](https://www.aepd.es/prensa-y-comunicacion/blog/anonimizacion-y-seudonimizacion)).
- ICO's anonymisation guidance includes a case study on pseudonymising employee data for recruitment analytics ([ICO case study](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/data-sharing/anonymisation/case-studies-on-pseudonymisation-and-anonymisation-techniques/case-study-pseudonymising-employee-data-for-recruitment-analytics/)); UK guidance, under review, not EU law.

### Inferences (validate with a human expert)
- Recital 26's "reasonably likely" test plus the LLM findings in section 2 point the same way: as LLM-plus-search re-identification gets cheaper, fewer generalized profiles will count as anonymous. Do not market teasers as "anonymous"; say "pseudonymous, with measured re-identification risk".
- Job-search intent is not a GDPR special category (Art. 9) [SPECULATION: based on the Art. 9 list; confirm], but disclosure could cause employment harm, so treat it with special-category-level care.
- Minimization in the MVP: store only fields used for matching; keep identity and teaser in separate tables with separate keys; log every reveal; delete on withdrawal.
- Sending profile text to the Claude API and Nova's MCP is processing by a processor/third party; for the hackathon use the synthetic kit only, never real CVs.
- Lawful basis would most likely be consent (for reveals) plus contract (for the service) [SPECULATION; validate with a human expert].

### Gaps
- No Spanish AEPD guidance found specifically on recruitment platforms or confidential job search.
- Final text of EDPB Guidelines 01/2025 after consultation not verified.

## 7. Concrete 48h architecture with Claude

### Takeaway
Build the privacy pipeline for real (taxonomy mapping, k-scoring, adversarial rewrite loop, blocklist, safe-introducer graph filter, escrow reveal) on top of the kit; fake the counterparties, email delivery and Nova integration if it is flaky. Python + FastAPI (or Streamlit for speed) + SQLite/pandas + Claude API with tool use is enough. Keep privacy enforcement in code, not prompts.

### Cited Findings
- Anthropic's model docs list `claude-sonnet-5-5` (described as the best combination of speed and intelligence) and `claude-haiku-5-5` (high-volume work) as current API model IDs ([Claude models overview](https://platform.claude.com/docs/en/about-claude/models.md); [models overview table](https://platform.claude.com/docs/claude/models-overview)). Third-party sources conflict on context sizes and prices; check the official page before quoting.
- LLM adversarial anonymization (attacker + rewriter loop) outperforms commercial anonymizers ([arXiv:2402.13846](https://arxiv.org/abs/2402.13846)), which justifies using two separate Claude roles.
- Hackathon constraints: 48h, demo Sunday 13 Dec 15:30, jury weights MVP 50% (works live, technical depth, good use of Claude, real use of the data), business 25%, pitch 25%; each participant has 100 USD of Claude API credit; API key via `ANTHROPIC_API_KEY` env var (repo `README.md`, `docs/recursos.md`).

### Inferences
- Model roles:

| Step | Model | Why |
|---|---|---|
| Free-text to taxonomy (sector, title to role family, achievements to generalized) | claude-haiku-5-5 | Cheap, many calls, structured JSON output |
| Teaser rewriter | claude-sonnet-5-5 | Quality prose under constraints |
| Adversarial attacker (insider simulation) | claude-opus-5-5 | Strongest inference = most honest test; few calls |
| Intro message drafting, explaining excluded introducers | claude-sonnet-5-5 | User-facing text |

- Tools exposed to Claude (tool use), all implemented in Python and deterministic:
  - `count_matches(generalized_profile) -> {k_platform, k_employer, distinct_employers}`
  - `generalize(field, level)` returning the next ladder level
  - `get_blocklist(user_id)` and `is_visible_to(viewer_id, teaser_id)`
  - `find_safe_introducers(user_id, target_company_id) -> [{id, score, excluded_reasons}]`
  - optional `nova_population_estimate(teaser)` via the Nova Recruiter MCP
- Data flow: raw profile (kit row) -> Haiku normalizes -> greedy generalizer with `count_matches` until k>=10 and distinct_employers>=2 -> Sonnet writes teaser -> Opus attacker with employer staff list -> loop max 3 -> publish teaser -> matching against kit companies/people (excluding blocklist) -> double opt-in escrow -> safe-introducer graph -> Sonnet drafts intro request.
- Build vs fake:

| Build for real | Fake or stub |
|---|---|
| k-scoring on the kit (pandas) | Company-group / subsidiary resolution (hardcode 2-3 groups) |
| Adversarial rewrite loop with visible risk report | Recruiter/employer side UI (seed 2-3 "interested" events) |
| Blocklist by employer, colleagues, ex-colleagues, clients | Email/notification delivery |
| Safe-introducer filter with excluded reasons | Auth (single demo persona switcher) |
| Escrow reveal with audit log | Nova MCP population count if staging is slow (cache one response) |

- Demo script (3 minutes): pick a persona from the kit; show "your raw profile is unique among 200 (k=1) and an insider at your company would spot you"; run the loop live and show k rising and the attacker failing; show a company expressing interest; accept, reveal; show the intro path with one introducer excluded because of a tie to the employer.
- Cost: an Opus attacker call per loop iteration, max 3 per demo profile; 100 USD credit is ample for a demo [SPECULATION: no per-token prices verified; check the pricing page].
- Alternative (tradeoff): skip the Opus attacker and rely only on k-scoring. Faster to build and deterministic, but loses the most differentiating "Claude as red team" moment and ignores free-text leaks, which the literature says are the main channel.
- Main risk: the attacker prompt asks Claude to identify a person; with synthetic kit data this is legitimate testing, but per AgentDoxx the model may refuse or behave inconsistently. Frame it as "which of these N employees best matches, and which phrases indicate it" with the candidate list provided, so it is a ranking task, not open-ended doxxing.

### Gaps
- Official tool-use doc URL and current per-model pricing not fetched in this session; check [platform.claude.com docs](https://platform.claude.com/docs/en/about-claude/models.md) before quoting numbers.
- Nova Recruiter MCP tool schema not verified.
