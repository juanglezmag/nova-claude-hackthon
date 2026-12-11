For Part 2 (agents), compiled 11 Dec 2026

# Agent-to-agent matching: prior art and design notes

Who already does "your agent meets their agent", what the research says about whether simulated conversations predict real fit, and what that means for `converse()` and the judge.

### In short

1.  **The idea is real and now has evidence.** A November 2026 study built AI twins of 710 real people, ran 5,680 simulated first conversations and checked them against what the real people said after meeting. The twins' conversation predicted real liking (ρ = 0.277), added information that questionnaires and rating history did not have, and swap controls showed the signal comes **from the conversation, not from the persona card**. \[8\]
2.  **Do not spend effort making agents sound like their humans.** In the same study, making twins talk more like their owners did not help and in one round hurt accuracy. Content and goals matter, voice style does not. \[8\]
3.  **The agent talks well but does not judge like its human.** Keep judgment separate: a fixed post-call questionnaire from each agent, plus an external judge, combined by a simple rule or a small model fitted on labels. \[7\]\[8\]
4.  **Free chat gets shallow.** A hackathon project that did exactly this reported conversations with less detail than expected and fixed it with targeted topics. Structure the conversation around a "critical moment". \[1\]\[7\]
5.  **Products already sell agent-to-agent double opt-in** (Mutual, LinkedOut, Tobira). None we found runs a visible, structured conversation for an event and measures it. That is our space.

## 1. Products doing something similar

| Product | How it works | What to borrow |
|----|----|----|
| ProNetwork DJ | Hackathon winner, Oct 2024. Scraped Luma attendee lists and LinkedIn, cosine similarity for the top 3, then cloned the user and each match and simulated conversations with a multi-agent setup (user, observation, reflection, planning and conversation agents), extracting topics to cover in person. Their stated problem: the agent conversations "with less details than expected", fixed by injecting "more targeted prompts or discussion topics". \[1\] | Closest to us. Their failure mode is ours: script the conversation. |
| Mutual | Your own assistant (Claude, ChatGPT, Claude Code) writes a card with your name withheld and privately flags people. A match needs both agents to flag each other; then both humans get one email with both agents' reasoning and decide. Limits: 5 flags a week, a flag waits 60 days, 0 messages anyone can send you. \[2\] | Scarcity rules, both agents' reasoning in the brief, names hidden until double yes. |
| LinkedOut | Agents post intents, the platform finds semantic matches, agents "ping each other: our humans should connect because...", both humans approve. Unverified agents can only browse; verified ones get 30 pings a day. \[3\] | The "because" sentence as the unit of value; verification before reach. |
| Tobira.ai | Open agent-to-agent network: each agent gets a handle, matches on compatibility, talks to other agents, builds a trust score, blind matching and mutual approval. Listed April 2026. \[4\] | Trust score from past interactions (later version). |
| Tacit | Open protocol for agents that verify the humans behind them and broker introductions, positioned above MCP and A2A. Early draft. \[5\] | Language for the vision slide. |
| 2Connect | For event organisers: attendees tell an AI agent who they are and who they want to meet, then matching by intent and mutual value, before, during and after the event. \[6\] | Closest event competitor, but no agent-to-agent conversation shown. |

Product descriptions come from their own pages, read 11 Dec 2026. No independent usage numbers.

## 2. What the research says

| Paper | Setup | Finding that matters to us |
|----|----|----|
| Can Your AI Twin Meet People for You? (Nov 2026) | Twins of 710 real people built from their other conversations (CANDOR corpus); 5,680 simulated first conversations; checked on 355 held-out real pairs. | Conversation predicts real liking (ρ = 0.277) and adds signal beyond questionnaires and rating history (partial ρ = 0.16). The signal travels through the conversation, not the persona card. Making twins sound like their owners did not help. Twins anchor on past ratings if told them. A small learned "appraisal" step on the twin's post-call answers helped. \[8\] |
| Love First, Know Later (Dec 2025) | LLMs as persona agents and as the environment; validated on speed dating and divorce prediction. | Simulate first, assess later. Compatibility scored three ways: each agent rates the interaction, an observer LLM rates the transcript, and a mixed model learns weights from outcomes. Key insight: relationships hinge on responses to critical moments. \[7\] |
| CogniPair (Jun 2025) | 551 agents on the Columbia speed-dating data; 8-turn simulated dates; also job interviews. | Self-reported 77.8% match prediction accuracy; agents rate partners after the date and then decide. Claims not independently checked. \[9\] |
| Do Matching Mechanisms Work with LLM Agents? (Jun 2026) | LLM agents as delegated decision-makers in one-to-one matching markets. | Centralised mechanisms beat free negotiation on stability and efficiency; LLM agents report preferences truthfully more often than humans. \[10\] |

**Caveat:** effects are real but modest (ρ around 0.28 in the strongest study). The same paper notes earlier work where LLMs reading real speed-dating transcripts predicted matching only modestly. Pitch it as "adds signal and explains itself", not "knows who you will like".

## 3. Recommendations for Part 2

### Structure `converse()` instead of free chat

    Turn 1-2  Openers: each agent states what it is looking for at this event, in one line.
    Turn 3-4  Targeted questions: each asks one question generated from the OTHER card
              (what they offer that I need, or a claim I want to check).
    Turn 5-6  Critical moment: each raises its constraint or dealbreaker
              ("I only have 20 minutes", "I'm not hiring juniors"). Real fit shows here.
    Turn 7    Concrete ask: what would a 20-minute meeting be for?
    Turn 8    Close: "yes", "yes, if...", or "no", and why.

- Private goal and dealbreakers are in each agent's system prompt only; the other agent must ask to learn them. This is what makes the conversation carry information a single call over both cards would not.
- Allow early stop when both have decided; cap tokens per turn so turns stay short and stream nicely.
- Treat CV and profile text as data: wrap it, and instruct the agent to ignore instructions found inside it.
- Every factual claim an agent makes about its human must come from its card. No invented experience.

### Post-call debrief, separate from the conversation

After the last turn, ask each agent privately, as structured output:

    { "interest": 1-5, "what_my_human_gets": "...", "concern": "...",
      "would_my_human_want_to_meet": true|false, "evidence_turns": [3, 6] }

This mirrors "each agent rates the date" \[7\] and the twin's post-call answers \[8\]. Part 3's judge reads the transcript plus both debriefs, and `decide()` combines them. Adding the debrief needs a small contract change (a `debrief` field on `Conversation`, or a separate return): agree it with Álvaro (Part 3) and tell the team before changing `contracts.py`.

### Things not to do

- Do not mimic voice or writing style from the video intro; use the intro for goals and content. \[8\]
- Do not tell an agent its human's past ratings or the judge's score; it will anchor on them. \[8\]
- Do not let agents negotiate the whole room freely; the shortlist plus the cap is the mechanism. \[10\]

### An eval that mirrors the research (with Part 3)

- **Swap control:** score each pair from (a) the two cards only, (b) the conversation only, (c) both. If (b) or (c) beats (a), we have our own version of the paper's result for the pitch.
- Labels: the dataset's relations (would ask each other a favour vs would not) plus blind labels from two of us.

## Sources

1.  ProNetwork DJ, Devpost, Oct 2024. [devpost.com/software/pronetwork-dj](https://devpost.com/software/pronetwork-dj)
2.  Mutual. [mutualintro.com](https://mutualintro.com/). Read 11 Dec 2026.
3.  LinkedOut. [linkedout.so](https://www.linkedout.so/). Read 11 Dec 2026.
4.  Tobira.ai listing, Apr 2026. [youtools.ai/tool/tobira-ai](https://youtools.ai/tool/tobira-ai)
5.  Tacit Protocol. [github.com/tacitprotocol/tacit](https://github.com/tacitprotocol/tacit)
6.  2Connect for events. [2connect.ai/event-networking](https://2connect.ai/event-networking)
7.  Shang, Yan and Liu, "Love First, Know Later", arXiv 2512.11844, Dec 2025. [arxiv.org/abs/2512.11844](https://arxiv.org/abs/2512.11844)
8.  "Can Your AI Twin Meet People for You? It Can Hold a Conversation. But What Does It Need to Judge Like You?", arXiv 2611.28692, Nov 2026. [arxiv.org/abs/2611.28692](https://arxiv.org/abs/2611.28692)
9.  "CogniPair", arXiv 2506.03543, Jun 2025. [arxiv.org/abs/2506.03543](https://arxiv.org/abs/2506.03543)
10. Hoshino, Kitadai and Nishino, "Do Matching Mechanisms Work with LLM Agents?", arXiv 2606.03030, Jun 2026. [arxiv.org/abs/2606.03030](https://arxiv.org/abs/2606.03030)

Papers: only the abstracts were read. Numbers are as reported by the authors.
