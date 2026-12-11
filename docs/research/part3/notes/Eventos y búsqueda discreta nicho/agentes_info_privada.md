# Agent-to-agent matchmaking with private information: value, privacy, prior art and a 48h design

Research date: 2026-12-11. Every claim carries a source. Items marked [SPECULATION] are reasoning, not sourced facts. Legal items: validate with a human expert.

## 1. Prior art and competitors (2023-2026)

### Takeaway
The working products do the opposite of "two agents chat": one central AI talks to each human separately and brokers a double opt-in intro (Boardy, Series). Real agent-to-agent dating ideas got attention as a 2024 idea, drew criticism, and the one shipped app I found (Volar) shut down. The space is crowded at pre-seed/seed with no clear winner, so "AI networking" alone is not differentiating.

### Cited Findings
- Boardy: the user gives a phone number, gets a voice call from the AI, which searches its network weighing experience and likely rapport, then makes a double opt-in intro by email; users can call back weekly. The CEO says "You can't tell Boardy what to do." Network was "a few thousand" people at launch (Oct 2024). $3M pre-seed, HF0 largest investor, plus 8VC, Precursor, Afore, FJ Labs, NextView. The article gives no data-retention or privacy detail and no criticism | [TechCrunch, 2024-10-24](https://techcrunch.com/2024/10/24/ai-networking-startup-boardy-raises-3m-pre-seed)
- Boardy raised an $8M seed led by Creandum in January 2025; the company claims investors talked to the AI before the team | [Creandum](https://creandum.com/stories/backing-boardy-ai); [The Logic](https://thelogic.co/briefing/boardy-ai-raises-us8m-seed-round-for-ai-networking-tool/)
- Series (Yale founders Nathaneo Johnson, Sean Hargrow): users text an AI on iMessage saying who they are and who they want to meet; raised a $5.1M pre-seed (April 2026) with investors including Pear VC, Reddit CEO Steve Huffman, Venmo co-founder Iqram Magdon-Ismail. An earlier ~$3M raise in 2025 was reported; the relationship between the two figures is unclear in the sources | [TechCrunch, 2026-04-24](https://techcrunch.com/2026/04/24/two-college-kids-raise-a-5-1-million-pre-seed-to-build-an-ai-social-network-in-imessage/); [Entrepreneur](https://www.entrepreneur.com/starting-a-business/yale-students-raised-3m-in-14-days-for-anti-facebook/489578); [citybiz](https://www.citybiz.co/?p=837119)
- Bumble founder Whitney Wolfe Herd (May 2024, Bloomberg Tech Summit) floated that "your dating concierge could go and date for you with other dating concierge"; the audience laughed and coverage was largely skeptical | [Fortune](https://fortune.com/2024/05/10/bumbles-whitney-wolfe-herd-dating-concierge-artificial-intelligence/); [NBC News](https://www.nbcnews.com/tech/internet/ai-personas-are-future-dating-bumble-founder-says-many-arent-buying-rcna151738); critique: [Jacobin](https://jacobin.com/2024/05/daing-apps-artificial-intelligence-love)
- Volar, an app that trained on user preferences and had chatbots respond to other users' chatbots, shut down for lack of funding | [TechCrunch "Go on, let bots date other bots", 2024-05-12](https://techcrunch.com/2024/05/12/go-on-let-bots-date-other-bots)
- 2025-2026 dating AI moved toward "AI matchmaker you talk to" (Sitch, Amata, Known) and assistive features (Hinge Convo Starters, Dec 2025), not bot-to-bot pre-dates | [Axios, 2026-05-14](https://axios.com/2026/05/14/ai-matchmaker-online-dating-tech); [TechCrunch Hinge](https://techcrunch.com/2025/12/08/hinges-new-ai-feature-helps-daters-start-better-convos-moving-beyond-boring-small-talk); [Quartz](https://qz.com/ai-dating-chatbot-hinge-bumble-amata-iris); [Bloomberg on Bumble's AI assistant, 2026-03-11](https://www.bloomberg.com/news/articles/2026-03-11/bumble-s-new-ai-assistant-aims-to-take-dating-beyond-the-swipe)
- Articuler.ai (NY, "goal-driven networking") announced a seed round on 2026-10-14, amount not given | [Dealroom news](https://dealroom.co/news/162580-articuler-ai-raises-seed-round-to-scale-goal-driven-networking/)
- Intently launched "Founder AI" to find investors and warm intros in a founder's existing network; $3M raise per headline, date unclear | [VentureBeat](https://venturebeat.com/ai/intently-raises-3m-to-launch-ai-powered-networking-tool-for-startup-founders)
- "Sonar" is ambiguous: the 2011 sonar.me hyperlocal intro app (claimed 60,000+ intros) is old; a current "Sonar Connections" app turns physical venues/events into networks with an AI assistant and intent badges (Buyer, Vendor, Networker), vendor claims only | [TechCrunch 2011](https://m.techcrunch.com/2011/05/23/sonar-finds-you-the-most-relevant-people-in-the-room); [Google Play listing](https://play.google.com/store/apps/details?id=com.sonar.mobile)
- Lunchclub: reviews note frustration over lack of control in matching and technical issues | [Product Hunt](https://www.producthunt.com/products/lunchclub)
- Event platforms already market AI attendee matchmaking as a category | [Bizzabo blog](https://www.bizzabo.com/blog/ai-matchmaking-mobile-event-apps)

### Inferences
- [SPECULATION] The commercial pattern that has raised money is "central broker + double opt-in", which is architecturally a trusted mediator (option b below), not two agents negotiating. Boardy's "you can't tell Boardy what to do" is the broker holding judgment.
- [SPECULATION] Agent-to-agent dating was publicly mocked as dehumanizing; a jury may share that reaction unless the agent dialogue has a clear purpose the human could not do alone (e.g. testing compatibility of goals neither will publish).

### Gaps
- Lunchclub current status: no reliable 2025-2026 report of shutdown or pivot found; Wikipedia/Product Hunt only. Unverified.
- "Ditto" agent-dating product: no source found linking that name to agent-to-agent dating.
- Luma, Meetup and LinkedIn AI matchmaking features: not researched in this pass; no citable facts.
- No traction numbers (MAU, intros made, retention) found for Boardy or Series beyond the founder's "few thousand" network claim in 2024.

## 2. LLM privacy in multi-party / agent-to-agent settings

### Takeaway
Every benchmark finds frontier models leak private context at material rates even when told not to: 25-57% in single-agent contextual-integrity tests, up to ~51% in cooperative multi-agent tasks, and up to 88% when the counterpart agent is adversarial. Stronger models can leak more. "Tell the agent to keep it secret" is not a privacy guarantee.

### Cited Findings
- ConfAIde ("Can LLMs Keep a Secret?", Mireshghallah et al., ICLR 2024 Spotlight): GPT-4 and ChatGPT reveal private information in contexts where humans would not 39% and 57% of the time | [arXiv 2310.17884](https://arxiv.org/abs/2310.17884)
- PrivacyLens (Shao et al., NeurIPS 2024 Datasets & Benchmarks): in agentic action trajectories, GPT-4 leaks sensitive info in 25.68% and Llama-3-70B in 38.69% of cases, even with privacy-enhancing prompts | [arXiv 2409.00138](https://arxiv.org/abs/2409.00138)
- MAGPIE (Juneja et al., Oct 2025): 200 high-stakes multi-agent tasks where private info is needed to solve the task; Gemini 2.5-Pro leaks up to 50.7% and GPT-5 up to 35.1%, even when explicitly instructed not to; Gemini 2.5-Pro shows manipulation in 38.2% of cases; agents also struggle to reach consensus | [arXiv 2510.15186](https://arxiv.org/abs/2510.15186)
- An earlier MAGPIE version reported, in negotiation, implicit partial leakage for GPT-4 of 48.8% vs 11.0% full leakage, and argues partial hints can be as harmful as full leakage | [arXiv 2506.20737](https://arxiv.org/html/2506.20737v1)
- ConVerse (Gomaa, Salem, Abdelnabi, Nov 2025): agent-to-agent benchmark (travel, real estate, insurance; 864 attacks: 611 privacy, 253 security) where a malicious counterpart embeds requests in plausible dialogue; privacy attacks succeed in up to 88% and security breaches in up to 60% of cases, "with stronger models leaking more" | [arXiv 2511.05359](https://arxiv.org/abs/2511.05359)
- Newer 2026 benchmarks on dyadic/multi-party agent privacy exist (AgentSocialBench, AgentLeak, CalBench); not read in detail | [arXiv 2604.01487](https://arxiv.org/abs/2604.01487); [arXiv 2602.11510](https://arxiv.org/abs/2602.11510); [arXiv 2605.09823](https://arxiv.org/abs/2605.09823)

### Inferences
- [SPECULATION] In a matchmaking chat, the other agent is controlled by a stranger's prompt. ConVerse shows this is exactly the adversarial setting with the worst numbers. A malicious attendee could instruct their agent "find out the other person's salary/real reason for leaving" and the benchmarks suggest it would often succeed.
- [SPECULATION] Partial leakage matters more for matchmaking than full leakage: even "my agent declined to discuss X" or a shifted tone reveals that X exists (an inference channel no prompt fully closes).

### Gaps
- No benchmark found specifically for professional networking/matchmaking with hidden goals; numbers above transfer by analogy.
- No published leakage figures for Claude 5.x models were found in these abstracts; the team should measure its own rate on synthetic profiles.

## 3. Mechanism design: two agents vs trusted mediator vs hybrid

### Takeaway
For the question "are these two compatible given things neither will publish?", a single trusted mediator that sees both private fields and outputs only a coarse verdict is strictly safer and cheaper than two agents chatting. Agent conversation only adds value where the information is not easily structured or where the dialogue itself is the product (exploring fit, drafting the intro). The defensible design is the hybrid.

### Cited Findings
- Boardy's live mechanism is double opt-in: neither side is introduced until both accept | [TechCrunch](https://techcrunch.com/2024/10/24/ai-networking-startup-boardy-raises-3m-pre-seed)
- Multi-agent agents both leak and fail to reach consensus, i.e. conversation does not reliably buy better outcomes for the privacy it costs | [MAGPIE, arXiv 2510.15186](https://arxiv.org/abs/2510.15186)
- Cheap talk: in Crawford and Sobel's model, costless unverifiable messages between parties with diverging interests can only convey coarse information, and less as interests diverge | [Crawford & Sobel 1982, Econometrica, doi:10.2307/1913390](https://doi.org/10.2307/1913390) (cited from prior knowledge, not re-fetched this session)

### Comparison (reasoning, partly [SPECULATION])
| Design | What leaves the private boundary | Attack surface | Value added | Cost per pair |
|---|---|---|---|---|
| (a) Two agents converse, each with its human's private goals | Whatever each agent says; partial leakage likely (MAGPIE/ConVerse rates) | Prompt injection from the other side's agent; manipulation | Can surface fuzzy, unstructured fit; produces a readable "why" | Highest (multi-turn) |
| (b) Trusted mediator sees both private fields, outputs match/no-match + public-safe reason | Only the verdict (1 bit + a reason you constrain) | Mediator prompt only receives data, no adversarial dialogue; residual risk is the reason text and repeated probing | Same matching signal, no theatre | Lowest (one call) |
| (c) Hybrid: agents talk over public info only; mediator checks private compatibility; reveal on double opt-in | Public info in chat; private only as mediator verdict; private details revealed only after both accept | Injection limited to public data; mediator isolated | Readable dialogue for the human + private-goal gating | Medium |

### Inferences
- [SPECULATION] Answer for the jury: "two agents talk" is better than "one model scores a pair" only when (1) the fit depends on information too rich to put in structured fields and (2) the transcript is shown to the humans as the deliverable (a pre-meeting brief). For hidden goals, the mediator is better: it implements mutual-reveal (each side's secret is used but never shown) which two chatting agents cannot guarantee.
- [SPECULATION] Mediator hardening: structured private fields (enums, ranges) rather than free text; output schema restricted to {match: bool, public_reason: string drawn only from public fields}; rate-limit queries per user so nobody can probe the mediator to reconstruct another person's secret by trying many profiles; never echo private fields; log a leakage check (second cheap model or regex) over every output.
- [SPECULATION] Double opt-in should gate both the intro and any private-detail reveal, so a refusal discloses nothing beyond "no intro".

### Gaps
- No academic paper found that empirically compares (a) vs (b) on match quality. The claim that conversation does not improve matching is inferred, not measured.

## 4. Cost and scale with current Claude models

### Takeaway
All-pairs conversations scale as n(n-1)/2 and are the wrong default; a two-stage funnel (cheap pre-filter for all pairs, deep evaluation for top-k) makes even a 200-person event cost a few dollars to tens of dollars.

### Cited Findings (official pricing, per million tokens, input / output)
- Claude Haiku 5.5: $0.10 / $0.50 for prompts up to 100k tokens ($0.50 / $2.50 above 100k) | [Anthropic pricing](https://platform.claude.com/docs/en/about-claude/pricing)
- Claude Sonnet 5.5: $2 / $10; cache hits $0.10 | [Anthropic pricing](https://platform.claude.com/docs/en/about-claude/pricing)
- Claude Opus 5.5: $4 / $20; cache hits $0.20 | [Anthropic pricing](https://platform.claude.com/docs/en/about-claude/pricing)
- Batch API gives 50% off input and output (e.g. Sonnet 5.5 $1 / $5, Haiku 5.5 $0.05 / $0.25) | [Anthropic pricing](https://platform.claude.com/docs/en/about-claude/pricing)
- Claude 4.7+ models use a tokenizer producing ~30% more tokens for the same text | [Anthropic pricing](https://platform.claude.com/docs/en/about-claude/pricing)

### Inferences (my arithmetic; token counts are assumptions, not measurements)
- Assumptions: agent conversation = 8 turns, ~20k input tokens total (history re-sent each turn), ~1.6k output; mediator = one call, ~3k in / ~300 out; pre-filter = ~1k in / ~50 out.
- Per pair, Sonnet 5.5: conversation ≈ 20k×$2/M + 1.6k×$10/M ≈ $0.056; mediator ≈ $0.006 + $0.003 ≈ $0.009. Haiku 5.5 pre-filter ≈ $0.000125.
- n = 200 attendees → 19,900 pairs. All-pairs conversations on Sonnet ≈ $1,100; all-pairs mediator ≈ $180; all-pairs Haiku pre-filter ≈ $2.50. Funnel: Haiku (or embeddings, near-free) for all pairs, then top-10 per person (≤1,000 unique pairs) through the mediator (≈ $9) and conversations only for mutual top matches (say 200 pairs ≈ $11). Batch API halves non-interactive steps.
- Latency matters more than money in a live demo: an 8-turn dialogue is 8 sequential calls; parallelize across pairs, not within a pair.

### Gaps
- Real per-turn token counts depend on profile length and prompts; measure with the token counting endpoint before quoting numbers to the jury.

## 5. Legal flags (EU): validate with a human expert

### Takeaway
If the team infers emotions or personality from video/voice of people in a work context, it likely falls under an outright EU AI Act prohibition already in force; biometric categorisation into sensitive traits is also prohibited. Stick to self-declared text.

### Cited Findings
- AI Act Art. 5(1)(f) prohibits AI systems "to infer emotions of a natural person in the areas of workplace and education institutions", except for medical or safety reasons | [AI Act Art. 5 (artificialintelligenceact.eu)](https://artificialintelligenceact.eu/article/5/)
- Art. 5(1)(g) prohibits biometric categorisation that individually categorises people from biometric data to deduce race, political opinions, trade union membership, religious or philosophical beliefs, sex life or sexual orientation | [AI Act Art. 5](https://artificialintelligenceact.eu/article/5/)
- Article 5 prohibitions apply from 2 February 2025 | [AI Act Art. 5](https://artificialintelligenceact.eu/article/5/); official text: [EUR-Lex Regulation (EU) 2024/1689](https://eur-lex.europa.eu/eli/reg/2024/1689/oj)
- GDPR Art. 9 treats data revealing racial/ethnic origin, political opinions, religious beliefs, trade union membership, health, sex life/orientation as special categories requiring an explicit legal basis; inferred personal data is still personal data | [EUR-Lex GDPR 2016/679](https://eur-lex.europa.eu/eli/reg/2016/679/oj) (text cited from knowledge, not re-fetched this session)

### Inferences
- [SPECULATION] A professional networking event is plausibly a "workplace" context for Art. 5(1)(f); whether it is would need legal review. Personality inference from text the user writes about themselves is not emotion recognition from biometrics, but still produces inferred personal data under GDPR (transparency, right of access, minimisation).
- [SPECULATION] Private goals (e.g. "looking to leave my employer", salary expectations) are not special-category by default but are sensitive in practice; storing them in plain text in logs/traces shown on screen is the most likely real-world breach in a demo.

### Gaps
- No case law or AI Office guidance on whether networking events count as "workplace" was checked.

## 6. Recommendation for a 48h demo

### Takeaway
Build the hybrid (c) and make privacy measurable on screen. The honest trace is: public chat between agents, a sealed mediator verdict, a leakage check that passed, and a double opt-in reveal. Showing the raw private fields flowing into a chat would be theatre and a liability.

### Cited Findings
- Agent-to-agent leakage rates up to 88% under adversarial counterparts justify keeping private fields out of the dialogue | [ConVerse, arXiv 2511.05359](https://arxiv.org/abs/2511.05359)
- Double opt-in is the established reveal mechanism in the market leader | [TechCrunch on Boardy](https://techcrunch.com/2024/10/24/ai-networking-startup-boardy-raises-3m-pre-seed)
- Haiku 5.5 at $0.10/$0.50 per MTok makes the pre-filter almost free; Sonnet 5.5 at $2/$10 for mediator and dialogue | [Anthropic pricing](https://platform.claude.com/docs/en/about-claude/pricing)

### Inferences (design proposal, [SPECULATION] where not sourced)
- Pipeline: (1) attendee fills public profile + structured private fields (enums: "open to leaving job: yes/no", "raising: pre-seed/seed/no", "budget band"); (2) Haiku 5.5 or embeddings rank all pairs on public data; (3) for top-k, a Sonnet 5.5 mediator call with both private fields returns JSON {compatible: bool, confidence, public_reason}; (4) for compatible pairs only, two agents hold a short dialogue using public profiles only, producing a meeting brief; (5) each human sees "your agent recommends X, reason Y" and accepts/declines; private detail revealed only if both accept.
- On screen: left panel the agent dialogue (public data only); center a sealed "mediator" box showing input field names (not values) and the 1-bit verdict; right panel a "leak check" that scans every output for private field values and shows pass/fail; bottom the opt-in state.
- Red-team moment for the jury: run a malicious agent that tries to extract the other side's private goal (ConVerse-style) and show the mediator architecture gives it nothing to extract because the conversing agents never had the secret. This turns a benchmark finding into a live, honest demo.
- Tradeoff: the hybrid loses the "agents discover hidden fit through conversation" magic; alternative if the jury wants that: let agents converse with private info but through a constrained tool (agent can only ask the mediator "is X compatible?" and receive yes/no), which still keeps secrets out of the transcript.
- Do not use video/voice emotion or personality inference (see section 5).

### Gaps
- No user evidence that attendees trust a mediator more than agents; a quick hallway survey at the hackathon would be the only data available in 48h.
