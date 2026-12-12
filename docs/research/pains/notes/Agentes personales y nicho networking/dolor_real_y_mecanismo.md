# What actually blocks professional networking: information vs. social cost / hidden two-sided intent

Scope: evidence for whether "you already know what you want" defeats a personal-agent / double-opt-in networking concept (Claude Community x Nova hackathon, Madrid, Dec 2026), and which pains a mediating agent uniquely solves. Research done 2026-12-12, ~16 tool calls; several items are flagged as unverified or vendor-sourced.

## Q1. Academic evidence on the social cost of asking

### Takeaway
The strongest, best-replicated evidence says the bottleneck is not knowing who to ask but the (overestimated) cost of asking: people systematically underestimate how often others say yes, underestimate how much new contacts like them, feel morally "dirty" doing instrumental networking, and let valuable dormant ties lapse through inertia. None of this is fixed by better information alone.

### Cited Findings
- Flynn & Lake (2008), JPSP 95(1):128-143: across three studies, requesters underestimated by as much as 50% the likelihood that others would agree to a direct request for help, in lab and field settings; switching perspective (seeker vs. helper) produces the gap — [PubMed](https://pubmed.ncbi.nlm.nih.gov/18605856/); [full text, Cornell eCommons](https://ecommons.cornell.edu/bitstream/handle/1813/75652/Bohns14_If_You_Need_Help_Just_Ask.pdf)
- Mechanism: help seekers focus on the instrumental cost of saying "yes" and underweight the social cost to the target of saying "no"; one study found seekers wrongly believed being indirect would make help more likely — [Stanford GSB summary](https://www.gsb.stanford.edu/insights/francis-flynn-if-you-want-something-ask-it); [Cornell eCommons](https://ecommons.cornell.edu/bitstream/handle/1813/75652/Bohns14_If_You_Need_Help_Just_Ask.pdf)
- Field study (Team in Training fundraising volunteers): volunteers predicted they would need to approach ~50% more people than were actually needed — [Stanford GSB](https://www.gsb.stanford.edu/insights/francis-flynn-if-you-want-something-ask-it)
- Follow-up (Bohns): in a library-book request study participants predicted 28% would agree; 64% actually did. Bohns (2016) review "(Mis)Understanding our influence over others" in Current Directions in Psychological Science (doi 10.1177/0963721415628011) synthesizes the underestimation-of-compliance effect — [Cornell ILR](https://www.ilr.cornell.edu/news/about-ilr/gauging-influence); [APS](https://psychologicalscience.org/?p=123110); [NPR 2022](https://www.npr.org/2022/10/13/1128382539/for-better-or-worse-asking-for-things-is-easier-than-you-think)
- Bohns' own caveat: the "hard to say no" effect means requests carry pressure, especially across power imbalances — [NPR](https://www.npr.org/2022/10/13/1128382539/for-better-or-worse-asking-for-things-is-easier-than-you-think)
- Casciaro, Gino & Kouchaki (2014), ASQ 59(4):705-735: three lab experiments plus a survey of lawyers at a large North American law firm; instrumental (self-interested) networking causes feelings of moral impurity ("dirty") and desire for cleansing, which reduces networking frequency; effect is weaker for higher-power people. Gino: "Even when people know networking is beneficial to their careers, they often don't do it." — [SAGE DOI](https://journals.sagepub.com/doi/10.1177/0001839214554990); [Harvard DASH](https://dash.harvard.edu/handle/1/13244609); [HBS Working Knowledge](https://www.library.hbs.edu/working-knowledge/professional-networking-makes-people-feel-dirty)
- Levin, Walter & Murnighan (2011), Organization Science 22(4):923-939: Executive MBA students who reconnected with dormant ties for advice on a real work project got outcomes comparing favorably to current ties (more novel knowledge); ties go dormant through inattention, happenstance and inertia, not choice — [full text, GWU](https://business.gwu.edu/sites/g/files/zaxdzs5326/files/15_FP.SP_Walter.J_15levin_2011a.pdf); [Kellogg](https://www.kellogg.northwestern.edu/academics-research/research/detail/2011/dormant-ties-the-value-of-reconnecting)
- Follow-up: Walter, Levin & Murnighan (2015), "Reconnection Choices: Selecting the Most Valuable (vs. Most Preferred) Dormant Ties," Organization Science 26(5):1447-1465: people do not spontaneously pick the most valuable dormant ties — [search result referencing it, GWU listing](https://business.gwu.edu/sites/g/files/zaxdzs5326/files/13_FP.SP_Walter.J_13walter_2016b.pdf) (title/venue from search snippet; finding direction from title, not full text)
- Boothby, Cooney, Sandstrom & Clark (2018), Psychological Science 29(11):1742-1756, "The Liking Gap": after conversations with strangers people underestimate how much the partner liked them and enjoyed the conversation; gap larger for shyer people; held for 2- and 45-minute conversations — [PubMed](https://pubmed.ncbi.nlm.nih.gov/30183512/); [author PDF](https://faculty.wharton.upenn.edu/wp-content/uploads/2020/05/The-Liking-Gap-in-Conversations.pdf). Conflict: Psychology Today says dorm-mate gap disappeared by year end; Yale release says it persisted — [Yale News](https://news.yale.edu/2018/09/04/first-meeting-people-you-more-you-think)

### Inferences
- The feedback "what are agents for if you already know what you want?" conflates two things. Knowing *what* you want is not the binding constraint in this literature; *acting on it* is. People who know whom to ask still under-ask because they misjudge rejection risk (Flynn & Lake) and feel dirty (Casciaro et al.).
- An agent that only lowers search cost (better list of names) attacks the weaker constraint. An agent/mechanism that lowers the felt cost of asking (no visible rejection, pre-confirmed interest, framing as mutual rather than instrumental) attacks the stronger one. [SPECULATION: no study tests an agent intermediary on these specific biases.]
- Casciaro's power moderation suggests the "dirty" feeling is worst for low-power askers (newcomers, migrants, juniors), which maps onto the organizers' quotes "Back home I had a 15-year network, here nobody knows me" and "without being a pest". This is a niche candidate.

### Gaps
- No peer-reviewed study found that tests whether an intermediary (human or AI) reduces the underestimation-of-compliance effect or the "dirty" feeling.
- No Spanish/European replication of Casciaro et al. found in this pass.

## Q2. Do two-sided hidden preferences need a mutual-reveal mechanism? Does double opt-in raise accept rates?

### Takeaway
Market-design evidence supports *scarce, credible signals* of interest (they raise acceptance and match counts, especially toward less-sought-after recipients). Evidence that *double opt-in per se* raises reply/accept rates is essentially vendor/practitioner lore; I found no controlled study isolating it.

### Cited Findings
- Coles, Kushnir & Niederle (2013), AEJ: Microeconomics 5(2):99-134, "Preference Signaling in Matching Markets": letting each worker send a limited signal of interest increases worker welfare and the number of matches; adds most value in balanced markets. Core problem: declaring interest is costless, so unlimited declarations carry no information — [NBER w16185](https://www.nber.org/papers/w16185); [EconPapers](https://econpapers.repec.org/RePEc:aea:aejmic:v:5:y:2013:i:2:p:99-134)
- AEA job-market signaling service: applicants may signal at most two departments in a Nov-Dec window — [AEA signaling doc](https://ftp.aeaweb.org/joe/signal/signaling.pdf); described in Coles et al. (2010), "The Job Market for New Economists: A Market Design Perspective," JEP 24(4):187-206 — [PDF, Roth's site](https://stanford.edu/%7Ealroth/papers/AEA%20jobmarket%202010.pdf). Coles et al. report "suggestive evidence" that signals raise interview chances; magnitude not verified.
- Lee, Niederle, Kim & Kim, "Propose with a Rose? Signaling in Internet Dating Markets" (NBER w17340, 2011; Experimental Economics 18(4):731-755, 2015): field experiment with a Korean matchmaking company; participants randomly got 2 or 8 "virtual roses" to mark special interest. 295 of 1,921 proposals (~15%) led to an accepted date; attaching a rose raised acceptance by 10.2 pp for male and 7.0 pp for female recipients; effect driven by proposals to recipients less desirable than the proposer — [NBER](https://www.nber.org/papers/w17340); [EconPapers](https://econpapers.repec.org/RePEc:kap:expeco:v:18:y:2015:i:4:p:731-755); [PDF](https://www.econ.umd.edu/sites/www.econ.umd.edu/files/pubs/Rose_dec2014.pdf) (figures from search snippets of the working paper; tables not read directly)
- Double opt-in intros: practitioner sources describe the norm as the connector confirming both parties are open before introducing, to protect reputation and avoid ambush; no source quantifies its lift — [CB Insights](https://www.cbinsights.com/research/team-blog/double-optin-intro); [Happenstance (vendor)](https://happenstance.ai/how-to/warm-outreach-vs-cold-outreach)
- Warm vs. cold reply rates (vendor/blog, conflicting): warm intros claimed at 20-80% reply vs. 1-5% cold — [Launchrock](https://www.launchrock.com/library/expert-advice/warm-intro); [Boomerang glossary](https://www.getboomerang.ai/glossaries/whats-a-good-warm-intro-response-rate); [Alex Berman](https://alexberman.com/warm-introductions). VENDOR, unaudited.

### Inferences
- Theory says mutual reveal helps when (a) declaring interest is cheap and therefore noisy, and (b) at least one side fears rejection or exposure. Both hold in event networking: a LinkedIn request is cheap (noise) and the asker fears being a pest. So the mechanism is theoretically justified even when the user "knows what they want".
- The Rose result suggests the lift concentrates where the asker feels "below" the target (junior to senior, newcomer to insider). That again points to a niche: low-status / low-network askers. [SPECULATION on transfer from dating to professional context.]
- Important design implication from Coles et al.: the signal must be *scarce* to be credible. An agent that lets everyone flag interest in everyone recreates spam. Limit signals per person per event (e.g., 2-3). [SPECULATION as product advice.]
- A "double-blind" reveal (interest shown only if mutual) uniquely solves the *exposure* cost (being seen wanting something: job change, pitching, admitting you're new). Information tools do not.

### Gaps
- No controlled study found isolating double opt-in vs. single opt-in effect on acceptance in professional settings.
- Exact rose/no-rose acceptance levels not read from tables (PDF extraction failed).
- No published data from Tinder/Bumble/Hinge on how mutual-match gating changes message reply rates.

## Q3. Data on unanswered requests (LinkedIn, event apps, cold email)

### Takeaway
Unanswered outreach is the default: cold email replies are low single digits, LinkedIn publishes no average InMail rate, and event-app meeting requests are accepted roughly 15-40% of the time (vendor data). There is no independent, European dataset.

### Cited Findings
- LinkedIn publishes no official average InMail response rate; its own data say InMails under 400 characters get 22% higher response than average, and Friday/Saturday sends get 4%/8% fewer responses — [LinkedIn Talent Blog 2021](https://business.linkedin.com/talent-solutions/blog/trends-and-research/2021/these-inmails-get-best-response-rates). A reported 13% minimum response requirement for recruiters is cited by third parties but not verified against LinkedIn Help.
- Vendor InMail averages range from <5% to 25% with no disclosed datasets — [TestGorilla](https://www.testgorilla.com/blog/inmail-response-rate/); [Overloop](https://overloop.com/blog/linkedin-outreach-benchmarks). VENDOR.
- Brella (event networking app, VENDOR): "What 3.6M+ meetings taught us": top events reach ~40% acceptance "while most stall at 15-20%" — [Brella Networking Report 2026 landing](https://www.brella.io/en-us/networkingreport2026). Other Brella pages cite an average of 36% or 35% — [Brella Knowly case](https://brella.io/success-story/knowly); [Brella sponsorship blog](https://www.brella.io/blog/book-more-meetings-with-virtual-event-sponsorships). Brella's metric definition varies (requests after an open chat vs. direct from profile) — [Brella help](https://help.brella.io/en/organizers/engagement-overview). Internally inconsistent.
- Cold email: most sources put reply rates at 1-5% — [Boomerang (vendor)](https://www.getboomerang.ai/glossaries/whats-a-good-warm-intro-response-rate). A Saleshandy figure of 3.7% over 53.1M emails (Jan-Jun 2026) surfaced in a search summary, but I could not retrieve the primary URL; treat as unverified.

### Inferences
- Even in the best case (curated event app, everyone there to network), 60-85% of meeting requests go unaccepted. That supports the quote "I write thoughtful LinkedIn messages and nobody replies" as a structural, not personal, problem.
- Combined with Flynn & Lake: people over-predict rejection, yet in low-signal channels rejection (silence) is in fact frequent. Both can be true: offline direct asks get "yes" more than predicted; online cheap asks get ignored. A mechanism that converts cheap asks into pre-qualified mutual ones sits exactly between these. [SPECULATION]

### Gaps
- No Swapcard public acceptance benchmark found.
- No Spain/Europe-specific response-rate data for LinkedIn or event apps.
- No independent audit of any vendor figure.

## Q4. Where people reject delegation to an AI in social contexts

### Takeaway
There is a measurable "AI penalty" when people learn a personal/social message was AI-written: the sender is seen as less caring, authentic and trustworthy. This directly explains the simulated-persona rejection of "an agent goes for you" and argues for an agent that *prepares and gates*, not one that *speaks for you*.

### Cited Findings
- Jakesch, French, Ma, Hancock & Naaman (CHI 2019): "Replicant Effect": when Airbnb host profiles were a mix of AI and human text, profiles believed to be AI-written were distrusted; suspicion alone drove it; later replicated in dating profiles (Wu & Kelly 2020, per authors' slides) — [paper PDF](https://s.tech.cornell.edu/assets/papers/aimc.pdf); [MIT slides](https://ai4comm.media.mit.edu/slides/aimc.pdf)
- Claessens, Veitch & Everett (Computers in Human Behavior, 2025): six pre-registered studies, 3,935 UK participants: using AI for personal messages made senders seem less caring, authentic, trustworthy and lazier, even with high-quality text and honest disclosure — [Univ. of Kent news](https://www.kent.ac.uk/news/cyber-security-digital-technology-and-communication/37611/using-ai-for-love-letters-can-backfire-new-study-finds); [Kent project page](https://research.kent.ac.uk/trust-moral-machines/?p=1491)
- Khadpe et al. (AIES 2025): AI labels reduce warmth judgments for apologies and thanks, not for brags/blames — a dampening, not categorical, effect — [AAAI AIES](https://ojs.aaai.org/index.php/AIES/article/view/36641)
- Sahebi, Formosa & Bankins (Macquarie, N=547): "AI penalty" (less trustworthy, authentic) and a "disclosure paradox" — [Macquarie PDF](https://research-management.mq.edu.au/ws/portalfiles/portal/520543860/Publisher_version.pdf)
- Supervisors relying heavily on AI for emails rated less sincere, caring and confident (Int. J. of Business Communication, reported Sept 2025) — [PsyPost](https://www.psypost.org/managers-who-use-ai-to-write-emails-seen-as-less-sincere-caring-and-confident/)
- University of Michigan (2026, >1,300 US participants): most people don't consider a personal message could be AI-written; penalty mostly appears upon disclosure — [U-M Psychology](https://prod.lsa.umich.edu/psych/news-events/all-news/faculty-news/most-people-do-not-realize-when-a-personal-message-they-receive-.html)
- Pew (survey of 5,023 US adults, June 2025, published Sept 2025): 61% want more control over how AI is used in their lives; ~73% would let AI assist at least a little with daily tasks; 27% would not at all; no area where more than ~one-third want AI to play a big role — [Pew](https://www.pewresearch.org/internet/2025/09/17/how-americans-view-ai/). Pew did not ask specifically about agents acting on one's behalf.

### Inferences
- The 80-persona result (12 favourite vs 38 useless for "an agent goes for you") is consistent with the AI-penalty literature: delegating the *social act* (the message, the ask) is what people dislike. Delegating *pre-work* (finding, checking mutual interest, preparing a brief) is not penalized in these studies because the recipient never sees AI-authored warmth. [SPECULATION: no study tests "agent negotiated the match, human sends the message".]
- Product implication: agents should talk to agents only to compute mutual fit and consent; the first human-visible contact should be human, or explicitly framed as "you both said yes". The disclosure-paradox finding means hiding AI use is not a safe alternative.

### Gaps
- No 2025-2026 survey found (Pew, Ipsos, Eurobarometer) specifically on comfort with AI agents contacting other people on one's behalf; no Spanish data.

## Q5. Classifying the six organizer pain quotes

### Takeaway
Only one of the six quotes is primarily an information/discovery problem. Three are permission/social-cost/exposure problems where a mutual-reveal mechanism is uniquely useful, and two are access/room problems an agent cannot fix by itself. So "you already know what you want" defeats a *discovery* agent, not a *consent/signal* mechanism.

### Cited Findings (context)
- Spain relies heavily on contacts: in a 2013 UCM survey of employees, family/friends/personal contacts were the most frequent route to the current job (26.9%), ahead of professional contacts (17.5%) — [UCM survey PDF](https://www.ucm.es/data/cont/docs/85-2013-12-28-Encuesta%20sobre%20m%C3%A9todos%20de%20b%C3%BAsqueda%202013.pdf); EPA youth module: 41.68% of employees aged 16-34 found their job via family, friends or acquaintances — [Bolsamanía reporting INE EPA](https://www.bolsamania.com/noticias/economia/economialaboral--recurrir-a-familiares-amigos-o-conocidos-el-metodo-mas-usado-por-los-jovenes-para-encontrar-empleo--2714813.html); Adecco (via UOC, 2017) claims 80% of job openings in Spain are never published — [UOC](https://www.uoc.edu/es/news/2017/015-ofertas-laborales) (vendor-origin figure; dated).

### Inferences (classification; all [SPECULATION] as judgment calls grounded in Q1-Q4)

| Quote | Primary block | Mechanism that helps | Agent/double-blind uniquely useful? |
|---|---|---|---|
| "In architecture there are no job postings, there's knowing someone" | Access + hidden intent (who is hiring isn't public) | Agents surface latent, unposted intent both ways ("studio might need someone" x "I'd move") | Yes, partly: hidden two-sided intent; Spanish contact-based hiring data support relevance |
| "I write thoughtful LinkedIn messages and nobody replies" | Signal noise (cheap talk) | Scarce, credible signal; mutual pre-confirmation | Yes: Coles et al. / Rose logic; not solved by better targeting |
| "Back home I had a 15-year network, here nobody knows me" | Access/trust deficit (no warm paths) + low power | Agent as substitute broker; double opt-in removes cold-ask cost | Partly: reduces ask cost; cannot create trust/reputation from nothing |
| "I don't know what to say or who to write to without being a pest" | Permission/social cost (Flynn & Lake, Casciaro) | Mutual reveal: "they also want this" removes "pest" fear | Yes, strongest fit; "who to write to" part is discovery |
| "At meetups it's always the same people" | Room/access (supply of new people) | Curating who is in the room, cross-community events | No: an agent can't fix an empty or homogeneous room (matches persona finding "bottleneck is the room") |
| "Changing jobs without my company finding out" | Exposure/confidentiality | Double-blind reveal only when mutual | Yes, uniquely: only a blind mechanism lets you signal without being seen; classic market-design case |

- Net: the defensible niche is where *intent is hidden and revealing it is costly*: confidential job moves, unposted hiring in referral-driven sectors (architecture), newcomers/expats with low power. "General event matchmaking for people who already know what they want" is the weak framing.
- The persona finding "the bottleneck is the room" is right for the meetup quote and partially for the expat quote; it is not evidence against the mechanism for the other four. A combined pitch (mechanism + the event that supplies the room, e.g., Nova/Claude Community events as the liquidity) answers both critiques.
- Recommendation tradeoff: narrowing to "confidential job change / unposted hiring" gives the clearest unique value (double-blind) but raises privacy/trust stakes and needs liquidity on the hiring side. Alternative niche: "newcomers to Madrid" (expats/relocated professionals), softer privacy needs, stronger social-cost story, but the room problem bites harder.

### Gaps
- No primary data on how common each of the six pains is (organizers' quotes are anecdotal; the 80 personas are simulated, not real users).
- No recent (2024-2026) INE table on job-finding via contacts retrieved directly; figures above are 2013-era or secondary reporting.
- No study found on double-blind mechanisms for confidential job search specifically (e.g., LinkedIn "Open to Work, recruiters only" outcomes are not published).
