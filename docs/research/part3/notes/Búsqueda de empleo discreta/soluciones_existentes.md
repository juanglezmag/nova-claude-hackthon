# Existing solutions for confidential job search / anonymous professional matching (competitive map)

Research date: 2026-12-11. Method: web search and fetch, about 25 tool calls. Several summaries came from search snippets. Each item says whether the primary page was opened ("fetched") or only seen through search results ("via search"). Items marked [SPECULATION] are inferences, not facts.

## Summary map (for the report writer)

| Product | What is hidden / from whom | When identity is revealed | Employer blocking | Model | Status (as of 2026-12) |
|---|---|---|---|---|---|
| LinkedIn Open to Work "Recruiters only" | Job-seeking signal hidden from non-Recruiter users and (best effort) from Recruiter seats at the current employer | Profile is never anonymous; only the signal is hidden | Automatic, based on the current position on your profile; "can't guarantee complete privacy" | Recruiter seat licences | Live |
| Hired (US/EU, reverse marketplace) | Profile hidden from the current employer plus a manual block list | When the talent accepts an interview request | Auto-hides the current employer; "Blocked Companies" covers only firms already on Hired | Fee charged to companies | Dead as a standalone product: folded into LHH (Adecco) on 14 Jun 2024 |
| Honeypot (DE, reverse marketplace for developers) | n/a | n/a | n/a | Paid by companies | Wound down by New Work SE (XING) in 2024 |
| talent.io (FR, reverse marketplace) | n/a | n/a | n/a | Two-sided, engineers set their own salaries | Taken over through the Paris commercial court (reported Apr 2025) |
| Otta (UK) | n/a | n/a | n/a | n/a | Acquired by Welcome to the Jungle in Jan 2024 and rebranded |
| Wellfound (ex-AngelList Talent) | Jobs Profile hidden from the company linked as "current" | Talent applies or replies | Current employer only, "if set up correctly"; public profile still visible | Paid by employers | Live |
| cord (UK) | Profile hidden from the block list | When the talent replies to a message | Current employer added to the block list automatically (since Jun 2023) by fuzzy name match | Paid by employers | Live (help docs from 2023) |
| OfferZen, hackajob, Underdog.io, Indeed | Block lists | Varies | Manual lists (Indeed allows up to 100) | n/a | Live |
| Manfred (ES, tech) | Not documented on the site | Not documented | Not documented | 15% of first-year gross salary, paid only on hire | Live; claims about 129k candidates and 700+ companies |
| InfoJobs (ES) | CV visibility toggle; block specific companies | When the talent applies | Reportedly at most 3 companies, desktop only (third-party blog) | Paid by companies | Live |
| Blind | Posts anonymous; membership verified by work email | Never (by design) | n/a | Ads, recruiting, premium | Live; 2018 data exposure |
| Glassdoor / Fishbowl | "Anonymous" reviews; Fishbowl verification required name, title and employer | 2024: real names added to profiles without consent | n/a | n/a | Glassdoor absorbed into Indeed (Jul 2025) |
| Lunchclub (AI double opt-in intros) | n/a | Both sides opt in | n/a | VC-funded, free | Stagnant; reportedly pivoted to "Lighter" (unverified) |
| Retained executive search | Headhunter brokers both sides confidentially | Under the headhunter's control | Done manually by the headhunter | 25-35% of first-year compensation | Incumbent |

## LinkedIn "Open to Work – Recruiters only": mechanics, leaks and limits

### Takeaway
LinkedIn hides the signal only from Recruiter-licence users at the company you have marked as your current employer, and it says in its own help page that it cannot guarantee privacy. The protection relies on self-declared data, ignores agencies and peers, and leaves the profile itself fully identified.

### Cited Findings
- The "Recruiters only" setting shows your Open to Work status only to "People using LinkedIn Recruiter" — [LinkedIn Help 67405](https://www.linkedin.com/help/linkedin/answer/67405) (fetched)
- LinkedIn: "we take steps to prevent LinkedIn Recruiter users who work at your current company from seeing your shared career interests … we can't guarantee complete privacy." It identifies your employer from the position you mark as current on your profile — [LinkedIn Help 67405](https://www.linkedin.com/help/linkedin/answer/67405) (fetched)
- The feature launched in Oct 2016 as "Open Candidates," a way to "quietly signal" that you are job hunting — [TechCrunch 2016](https://techcrunch.com/2016/10/06/linkedin-will-now-let-you-quietly-signal-when-youre-looking-for-a-job/amp) (via search)
- A Coursera guide reports anecdotes of recruiters asking contacts at other organisations to check who at their own company is looking. This is anecdotal and secondary — [Coursera](https://www.coursera.org/articles/how-to-let-recruiters-know-youre-open-on-linkedin) (via search)
- The public #OpenToWork photo frame is a separate, fully public option. Fortune covered recruiter stigma around it in 2024 — [Fortune 2024](https://fortune.com/2024/09/05/linkedin-opentowork-badge-recruiters-job-search/) (via search; article body not read)

### Inferences
- Gaps in the exclusion: Recruiter users at a sister company or parent group, at agencies working for your employer, or at a company you have not marked as current (for example after a recent move) are not excluded. [SPECULATION, derived from how LinkedIn describes the mechanism]
- Identity is never hidden. Only the "I am looking" bit is hidden. In a small sector, any Recruiter user who knows you can see the signal.

### Gaps
- I found no documented technical leak or incident report in which a current employer saw a "Recruiters only" status. The evidence is anecdotal only.

## Reverse / anonymous marketplaces (companies apply to candidates) and employer blocking

### Takeaway
The reverse-marketplace model (Hired, Honeypot, talent.io, Otta) has largely collapsed or been absorbed since 2024. Survivors mostly protect talent through name-matched block lists of the current employer, which are fuzzy, self-declared and limited to companies already on the platform. Coverage is almost entirely tech.

### Cited Findings
- **Hired**: the Adecco Group folded Hired into LHH Recruitment Solutions effective 14 Jun 2024, and hired.com now redirects to LHH — [Hired blog notice](https://hired.com/blog/employers/company-update-hired-lhh-recruitment-solutions/); [Staffing Industry Analysts](https://www.staffingindustry.com/Editorial/Daily-News/Adecco-incorporating-Hired-into-LHH-business-69249); [LHH](https://lhh.com/uk/en/hired) (via search). Earlier, Vettery (Adecco) acquired Hired in Nov 2020 — [TechCrunch 2020](https://techcrunch.com/2020/11/23/vettery-acquires-hired/)
- Hired automatically hid a profile from the current employer listed in work experience, and offered a "Blocked Companies" setting. Only companies already on Hired could be blocked, so a company joining later could slip through. Hired advised rechecking the list periodically — [Hired candidate help](https://candidatehelp.hired.com/en/support/solutions/articles/12000081153-how-to-block-companies) (via search)
- Blind users still ask for "another Hired.com" after its shutdown, which signals unmet demand — [Blind thread](https://www.teamblind.com/post/can-someone-please-go-build-another-hiredcom-2ojqzrey) (via search; title only)
- **Honeypot** (Berlin, developers): XING bought it in 2019 for up to $64M, as it rebranded to New Work — [TechCrunch 2019](https://techcrunch.com/2019/04/01/german-linkedin-rival-xing-is-rebranding-as-new-work-acquires-recruitment-platform-honeypot-for-up-to-64m). New Work's H1 2024 results cited the "planned termination of the Honeypot offering" — [leadersnet](https://www.leadersnet.at/news/81555,muttergesellschaft-von-xing-und-kununu-new-work-se-legt.html) (via search)
- **talent.io** (Paris): raised $8.8M in 2017 — [TechCrunch 2017](https://techcrunch.com/2017/05/15/talentio-grabs-88-million-for-its-recruitment-platform/). A news item dated 30 Apr 2025 refers to a "reprise à la barre du tribunal de commerce" (court-supervised takeover) — [CB Insights](https://www.cbinsights.com/company/talentio) (via search). The buyer and current status are unknown.
- **Otta**: acquired by Welcome to the Jungle on 22 Jan 2024 and rebranded — [Tech.eu](https://tech.eu/2024/01/22/welcome-to-the-jungle-acquires-job-search-platform-otta/); [WTTJ press](https://press.welcometothejungle.com/news/uk-recruitment-platform-otta-acquired-by-welcome-to-the-jungle) (via search)
- **Wellfound**: hides the Jobs Profile from the company linked to a work-experience entry marked "I currently work here"; it "should not be seen by the linked company." This "will not prevent them from seeing a public profile," and it works "if set up correctly." The article was last updated 23 Feb 2023 — [Wellfound help](https://help.wellfound.com/article/761-how-can-i-prevent-a-current-employer-from-seeing-that-i-am-looking-for-a-new-job) (fetched)
- **cord**: since Jun 2023, "when a candidate joins cord, their current employer is automatically added to the block list." Blocking works by **name matching**: lowercase, strip non-alphanumerics, wildcard at the end. Without wildcards, false negatives were 38% worse. cord explicitly prioritises avoiding false negatives and accepts over-blocking — [cord release note](https://cordproduct.helpkit.so/releases/oc1LsPRergfLZa5YNYQLXQ/%F0%9F%A5%B7-candidate-profile-automatically-hidden-from-current-employer/5Yte1AFC2Me9KSYXSx8SmA) (fetched). Specific companies can also be hidden by hand — [cord help](https://cordpeople.helpkit.so/account/u4mK345NjPtfvSyk6zAWeH/hide-your-profile-from-specific-companies/fbx8QVPaGnGgWRf5rEc6be) (via search)
- OfferZen lets developers block current and past employers — [OfferZen docs](https://docs.offerzen.com/en/articles/704350-will-my-profile-be-visible-to-my-current-employer-on-offerzen). hackajob has a block list — [hackajob help](https://help.hackajob.com/talent/how-do-i-block-employers-from-seeing-my-profile-1). Underdog.io advertises blocking current and past employers by default with alias-based profiles (vendor claim) — [Underdog.io](https://underdog.io/confidential-job-search-for-engineers). Indeed allows blocking up to 100 employers — [Indeed help](https://support.indeed.com/hc/en-us/articles/27110153886093-What-Is-New-on-Indeed) (all via search)
- **Manfred** (Spain, tech only): charges companies "a one-off commission of 15% of the candidate's gross salary for the first year," only if the candidate accepts an offer through Manfred — [Manfred companies page](https://getmanfred.com/en/companies-form) (via search). Its homepage claims 129,265 potential candidates, 700+ companies, a 72% "success rate" (undefined) and 1,082+ posted offers. The homepage says nothing about anonymity or employer blocking — [getmanfred.com/en](https://www.getmanfred.com/en) (fetched)
- **InfoJobs** (Spain, Adevinta): a "Visibilidad del CV" setting controls whether the CV appears in the company database, and the CV can be hidden from specific companies — [Sanxenxo municipal guide (PDF)](https://sanxenxo.es/attachments/article/827/2678_2_5consejos.pdf) (via search). A third-party tutorial says blocking is limited to **3 companies, desktop only** — [El Grupo Informático](https://www.elgrupoinformatico.com/tutoriales/como-bloquear-empresas-infojobs-t79507.html) (via search; unverified with InfoJobs)
- **Talent Hackers** (Spain): a third-party profile describes it as Catenon-owned, Madrid-based, founded 2020, mixing data-driven recruiting with paid referrals. This is a low-reliability, auto-generated profile — [Simplify](https://simplify.jobs/c/Talent-Hackers) (via search)
- **Circular** (Spain): El Referente headline "Circular, la red para contratar talento tecnológico, levanta 6,9M€" — [El Referente](https://elreferente.es/?p=79271). The page returned 403, so I have the headline only, without the date or mechanism.

### Inferences
- Blocking is a weak primitive. It depends on (a) self-declared current employer data, (b) string matching of company names (cord publishes measurable false negatives), and (c) the company already being on the platform (Hired). None of the mechanisms found covers agencies or headhunters working for the employer, group companies, or colleagues who move to a client company.
- The anonymity in these marketplaces is "pseudonymous profile + rich detail," which still re-identifies talent in small pools (see the last section).
- The model has not survived as standalone businesses in Europe: Honeypot and talent.io failed and Otta and Hired were absorbed between 2024 and 2025. The likely causes are thin liquidity outside tech and the 2023-2024 tech hiring slump. New Work explicitly cited the weak labour market. [SPECULATION for the broader causal claim]

### Gaps
- Landing.jobs, Malt, Jobandtalent and Circular: I found no documentation of anonymity or blocking mechanics. Malt and Jobandtalent are freelance and staffing marketplaces where confidentiality is not the value proposition [SPECULATION].
- I found no traction figures for cord, Wellfound or InfoJobs privacy-feature usage, and no shutdown date for Honeypot.

## Blind (TeamBlind): verified-anonymous professional network

### Takeaway
Blind verifies employment with a work email and claims to store that email unlinkably from the account, backed by a patent. A 2018 exposure contradicted that claim. Its sister model (Glassdoor/Fishbowl) attached real names to profiles in 2024, and courts have ordered anonymous reviewers to be unmasked. "Verified + anonymous" is a fragile promise.

### Cited Findings
- Blind's claim: the encrypted email and the account are stored "in completely separate databases" with no identifiers to match them. It cites US Patent 9,439,072 (email hashed, salted and encrypted). The help centre says "We don't store your email," while a newer post says the email is "encrypted into a non-public value and securely stored," which is internally inconsistent — [Blind: How we protect anonymity](https://www.teamblind.com/blog/how-we-protect-anonymity); [Blind help](https://help.teamblind.com/article/96-how-blind-protect-anonimity) (via search)
- Dec 2018: a password-less server exposed a real-time stream of logins, posts, comments and **work email addresses**, plus MD5-hashed passwords and access tokens, from 1 Nov to 19 Dec 2018. TechCrunch said this "appears to falsify" Blind's claim that emails were never linked to member IDs. Blind disputed parts of the report — [TechCrunch 2018](https://techcrunch.com/2018/12/20/blind-anonymous-app-data-exposure/). Blind estimated about 10% of users were affected — [Gizmodo](https://gizmodo.com/blind-says-security-lapse-that-exposed-user-data-was-ou-1831248966)
- Glassdoor/Fishbowl, Mar 2024: after integrating Fishbowl (which requires name, title and employer), Glassdoor added real names to user profiles without consent — [Fortune 2024](https://fortune.com/2024/03/21/glassdoor-180-users-real-names-accounts-employers-trashed-them/); [Engadget](https://www.engadget.com/glassdoor-reportedly-attaches-real-names-to-anonymous-accounts-120058183.html) (via search)
- Jul 2022: a US court ordered Glassdoor to reveal anonymous reviewers to the employer Zuru — [Fortune 2022](https://fortune.com/2022/07/19/glassdoor-court-order-reveal-employees-behind-anonymous-reviews/) (via search)
- Glassdoor's operations were absorbed into Indeed (Recruit) in Jul 2025 — [Glassdoor About](https://www.glassdoor.com/about/) (via search; date from search summary)

### Inferences
- Blind's anonymity is crowd anonymity: it works when your company has thousands of members. In a 30-person team, a post's content re-identifies the author. Blind also covers employees talking among themselves, not matching an employed person with an outside company.

### Gaps
- I found no public re-audit of Blind after 2018, and no current Blind user numbers from a primary source. Fishbowl's status after the Indeed merger is unknown.

## Double opt-in intros, warm intros, and executive search as the incumbent

### Takeaway
AI double opt-in networking (Lunchclub) stalled after 2022. The real incumbent for confidential moves is the retained headhunter, who gives human-brokered discretion at about 25-35% of first-year compensation. That price limits it to senior roles.

### Cited Findings
- Lunchclub: an AI "warm intro" service that raised $4M from a16z in 2019 — [TechCrunch 2019](https://techcrunch.com/2019/09/18/lunchclub-raises-4m-from-a16z-for-its-ai-warm-intro-service), and later got a preemptive term sheet from Lightspeed — [TechCrunch 2021](https://techcrunch.com/2021/10/22/how-lunchclub-landed-a-preemptive-term-sheet-from-lightspeed/)
- Lunchclub's growth reportedly plateaued in 2022, and the founder pivoted the team into "Lighter," a perpetual-futures exchange. This is reported secondhand from Fortune (Nov 2025) — [Articuler](https://www.articuler.ai/resources/compare/lunchclub-alternatives/) (via search; Fortune original not verified)
- Retained executive search fees are commonly about one-third (25-35%) of first-year compensation, paid in thirds. Contingency fees run 20-30% of first-year **base**. Most sources are search firms (a conflict of interest) — [Kitalent](https://kitalent.com/executive-search-fees.md); [Talentfoot](https://talentfoot.com/retained-vs-contingency-vs-engaged-executive-search/) (via search)
- Manfred, as a contingency comparison point in Spain, charges 15% of first-year gross — [Manfred](https://getmanfred.com/en/companies-form)

### Inferences
- Headhunters solve discretion through trust in a human intermediary, not technology. They are expensive, client-paid and selective, so mid-level talent in small markets has no access.

### Gaps
- Superpeer: I did not verify its status. I did not research other warm-intro tools, and found no Spain-specific fee survey for headhunters (validate with a human expert or a source such as AEDIPE or a local firm).

## Blind hiring / anonymised CVs: does anonymisation hold or help?

### Takeaway
The best field evidence shows that anonymisation does not reliably help and can backfire. Separately, the re-identification literature shows that a few attributes uniquely identify most people, so "anonymous" profiles in small pools are not anonymous.

### Cited Findings
- France (Pôle Emploi RCT, about 1,000 firms): anonymous CVs did not change average interviews or offers. They **widened** the interview gap against minority candidates from 2.4 to 13 percentage points, likely because firms favourable to minorities could no longer identify them. The 2006 French law mandating anonymous CVs was never enforced and was abandoned in 2015 — [J-PAL case study](https://www.povertyactionlab.org/case-study/unintended-effects-anonymous-resumes); Behaghel, Crépon & Le Barbanchon, AEJ: Applied 7(3) 2015 — [working paper](https://conference.iza.org/Eval2012/le%20barbanchon_t4613.pdf) (via search)
- Australia (BETA 2017, more than 2,000 senior public servants): identifiable female candidates were 2.9% **more** likely to be shortlisted, and Indigenous women 22.2% more. The authors urge "caution when moving towards 'blind' recruitment" — [BETA report](https://www.pmc.gov.au/sites/default/files/2025-06/unconscious-bias.pdf); [BETA trial page](https://behaviouraleconomics.pmc.gov.au/node/20) (via search)
- Re-identification: Sweeney estimated 87% of the US population is likely unique on {ZIP, gender, date of birth} — [Data Privacy Lab](https://dataprivacylab.org/projects/identifiability). Golle's replication found 61% (1990) and 63% (2000) — [Golle](https://crypto.stanford.edu/~pgolle/papers/census.html)

### Inferences
- A pseudonymous profile with job title, years of experience, stack, city and sector is a stronger quasi-identifier set than ZIP, gender and date of birth. In a city or sector with a few hundred practitioners, re-identification is close to certain. [SPECULATION, by analogy; no study on job profiles found]

### Gaps
- Applied (UK, spun out of the Behavioural Insights Team) and GapJumpers: I found no independent outcome evidence in this pass. I found no study measuring re-identification of anonymised job-seeker profiles specifically.

## "Talk to someone inside company X without your boss knowing" and why the solutions fail in small sectors and cities

### Takeaway
No dedicated product exists for confidential informational interviews. Talent fall back on Blind or Fishbowl (group forums, US- and tech-heavy) or company-run, non-anonymous programmes. All the reviewed solutions assume large pools, which breaks down in small sectors and cities.

### Cited Findings
- Fishbowl offers anonymous chat with industry professionals, mostly at large US companies — [Fishbowl](https://fishbowlapp.com/students) (via search)
- "Before You Apply" profiles hiring teams through video calls (a research service, not 1:1 confidential access) — [Product Hunt](https://Www.producthunt.com/products/before-you-apply) (via search)
- Salesforce "Insiders" lets candidates pick an employee to talk to, but it is not anonymous and is single-company — [Salesforce](https://www.salesforce.com/blog/insiders-program-salesforce-interview-process/) (via search)
- The coverage of the reverse marketplaces was tech-only: Hired was "tech and sales" per [SIA](https://www.staffingindustry.com/Editorial/Daily-News/Adecco-incorporating-Hired-into-LHH-business-69249), and Honeypot, talent.io and Manfred were developer-focused per the sources above.

### Inferences
- The failure modes compound. (1) Small pools mean the profile's own content re-identifies the person, whatever the platform hides. (2) Niche markets lack two-sided liquidity, as the 2024-2025 shutdowns and absorptions show. (3) Blocking protects against the employer's direct view but not the social graph: a shared recruiter, an ex-colleague now at the target company, or a client. (4) Coverage is tech-only, leaving sectors such as industry, the public sector and regional professional services unserved. [SPECULATION as an overall synthesis]
- The open gap: progressive, mutual, consented disclosure, where attributes are revealed step by step and only on mutual opt-in, with k-anonymity checks against the actual pool size, plus coverage of the informal social graph and not only the corporate account. No reviewed product does this.

### Gaps
- I found no product or study for confidential informational interviews in Spain, and no data on the share of Spanish job seekers who hide their search.
