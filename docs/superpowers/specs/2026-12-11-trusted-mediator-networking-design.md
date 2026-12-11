# Design: trusted-mediator networking agents

Status: approved by Álvaro, Friday 11 Dec 2026. Owner: Álvaro (Part 3). Builds on `docs/build-plan.md` and `backend/README.md` on `main`, and on the research in `docs/research/part3/`.

## 1. Intent and why

We are a startup. Each professional gets an agent that knows what they really want, including what they would never say in public (changing job quietly, hiring without posting, looking for a partner, selling their company), and gets them the right conversations around events. Nothing private is revealed unless both people accept. Nova is our first customer and channel.

Why this and not "AI tells you who to meet": the research found that

- event networking fails mostly because the wrong people are in the room and requests go unanswered (more than half of in-app meeting requests are never accepted, vendor data);
- the best matches depend on private goals: in a simulated Madrid event from the kit (31 event-goers), 7 of 9 mutually useful pairs needed at least one private signal, and matching by area missed 6 of 9;
- people will share private goals only if their employer and the organizer can never see them, and they want to control what is revealed;
- agents holding secrets leak them when another agent pushes (up to 88% in published tests), so privacy must be enforced by architecture, not by prompts.

## 2. Goals, non-goals, anti-goals

Goals (Sunday 15:30 demo and pitch):
- A person does the interview, sees and edits a public/private card, joins the event, and receives a brief of 3 to 5 people with public-only reasons, plus a double-yes flow where each side chooses which private reason to reveal.
- The mediator is the only component that reads private data. Agents converse on public data only; the conversation is a preview, not the decision.
- Live demo moment: a malicious agent tries to extract a secret and gets nothing, because the agent it talks to never had it.
- Real use of the kit: the event is seeded with Madrid event-goers from the kit, including the sales and talent cluster (R151 R152 R153 R170 R171 R172 R198).
- One measured number: attribute match vs one mediator call per pair vs agent conversation plus mediator, on labelled kit pairs.

Non-goals (pitch only, "next steps"):
- Companies paying per accepted intro (needs a measured acceptance rate first).
- Confidential computing (enclave or private set intersection) so that even we cannot read private data.
- Multiple events, organizer dashboard beyond the room-gap view, real messaging or calendar.

Anti-goals (would be a failure even if it works):
- Any private goal shown to another attendee, the organizer, Nova or a recruiter without that person's explicit choice.
- The AI writing messages in the user's name (people throw away AI-sounding messages); it suggests, the user writes.
- Scoring, ranking or evaluating people from the interview (EU AI Act high-risk if it affects hiring; validate with a human expert). No personality or emotion inference from voice or video.
- A product that reads as "your agent works for recruiters".

## 3. Business model (decided)

- Day 1: the event organizer pays per event. Hiring, partnering and selling are private intents like any other, with double yes and no per-intro fee.
- Recruiters and headhunters must declare themselves and get a stricter cap on proposals.
- Next step for the pitch: companies pay per accepted intro (through Nova Recruiter credits) once acceptance is measured.
- Signal to change: 3 of 5 real attendees would enable company asks, or Nova confirms sponsors who hire and would pay per intro.

## 4. Product behaviour (decided)

1. Interview, once per person, 5 to 7 minutes. Voice or text, language of choice. Asks about facts (last time someone really helped you), what you want now and by when, who must not find out, what you can offer, how you prefer to be approached. Gemini Live plus LiveKit carry audio and turn-taking; Claude decides the follow-up questions and writes the card. No scoring.
2. Card. Split into "public" and "mediator only"; every item has a toggle; editable and deletable. Nothing is saved until the person confirms this screen.
3. Pre-event check-in, 60 seconds: "has anything changed, what do you want from this event?"
4. Mediator. Reads everyone's private items. Applies hard exclusions first (current employer, do-not-tell list, declared clients), then shortlists, scores pairs on private and public fit, and builds the table plan. Recruiters are flagged and capped.
5. Agents. Converse on public info only. Shown as a preview of why two people might talk.
6. Brief. 3 to 5 people, each with a public-only reason, what you can offer them, and a first question. Optional table assignment. No message written for you.
7. Double yes. Max 4 pending requests per person. Reveal text is neutral ("you both accepted to meet"); at acceptance each side may tick which private reason to reveal to the other.
8. Follow-up the same night: a draft next step the user rewrites; one reminder after 3 days if nothing happens.
9. Organizer view: which profiles are missing from the room and aggregate outcomes. Never intents, never who matched whom.
10. Trust: Nova and the organizer cannot read private items; every reveal is logged; deleting the account deletes everything.

## 5. Approaches considered

1. Central mediator with a private vault (chosen). Private items stored encrypted, readable only by the mediator service. Mediator does exclusions, shortlist, pair scoring and table plan; agents converse on public data; a leak checker scans every outbound text. Fits the skeleton: Part 3's `judge` becomes the mediator. Trade-off: "Nova can't read it" is a process promise, not a mathematical guarantee.
2. Agents negotiate holding their secrets, plus a leak detector (the team's original design). Rejected: measured leakage up to 88% under pressure; the detector only fires after the damage.
3. No conversation: the mediator scores every pair in one call; agents only write text. Cheaper and easier to evaluate; loses the visible agent dialogue. Kept as the eval baseline; if it scores the same as approach 1, it is the production path.
State of the art (pitch vision only): confidential computing so the mediator runs in an enclave or with private set intersection.

## 6. Architecture (decided at this level)

Data flow, keeping the four parts of `backend/README.md`:

- Part 1, people data: produces `Person`. Must add current employer and declared clients to `Person.extra`, and seed the Madrid event with the cluster above. Nova Recruiter MCP is read-only: public profiles in, never private goals out.
- Part 2, agents: `build_card` fills `AgentCard`; `converse` receives cards with `private_goal` and `dealbreakers` stripped (agreed by the team).
- Part 3, matching and interview (this owner):
  - `shortlist(me, pool, k)`: hard exclusions in plain code first, then one cheap Claude call over compact cards including private fields (server side only).
  - `judge(conv, a, b)`: the mediator. Reads both full cards and the conversation; returns `Verdict` with value for each side, dealbreaker hit, public-only `reasons`, `evidence` and `first_question`, and `leak_flags` when a turn hints at a private item.
  - `decide(verdict, conversation_id)`: plain code, threshold tuned on the eval.
  - Table plan: assign attendees to tables of 4 to 6 maximising summed pair scores, from the mediator's pair scores.
  - `intro_from_media` and the interview: return transcript and highlights split into public and private candidates for the card; `style` only holds preferences the person states, nothing inferred.
  - Eval: `eval/pairs.json` with the 9 Madrid mutual pairs from the research as positives plus negatives, labelled blind by a second teammate; `eval/run_eval.py` prints accuracy for attribute match, one mediator call, and conversation plus mediator.
- Part 4, platform: stores private items separately from public data; streams only public fields; never streams anything private before both say yes; logs reveals; enforces caps.

Contract changes (agreed): `Verdict.leak_flags: list[str] = []`. Proposed, to confirm with the team: a reveal choice on accept, and a `Person.extra` key for current employer.

Models: `claude-haiku-5-5` for shortlist and card drafts, `claude-sonnet-5-5` for agents and the mediator; `claude-opus-5-5` only if the eval shows it helps, and for the adversarial demo agent.

## 7. Constraints

- 48 hours; integration Saturday 9:00 to 12:00; code freeze Sunday 12:00.
- Kit companies and names are fictional: any Nova Recruiter insider search uses real companies and the demo says so.
- No private data in logs; staging Nova profiles stay anonymised; never call Nova campaign or message tools.
- Legal points (AI Act, GDPR, labour law) are flagged "validate with a human expert"; we never call profiles "anonymous".

## 8. Left to the builder

- Prompt wording, compact-card format, table-assignment algorithm (greedy or solver), leak-checker method (string match plus model check), exact threshold values.
- Where the private vault lives (separate table or store) as long as only the mediator path reads it.
- UI layout of the card, brief and reveal screens (Part 4 and front).

## 9. Decisions after the builder check (Fri night)

1. Scope: this plan covers Part 3 (matching, mediator, eval, interview). Cross-part changes are proposals posted on #4, #5, #7, #26; if rejected, Part 3 keeps secrets inside `matching/` behind the current signatures.
2. Sunday target: a working MVP with a "wow" demo. Must work: live interview to tiered card, mediator, brief with public reasons, double yes with reveal choice, malicious-agent moment. Slides only: pre-event check-in, follow-up and reminder, organizer view, table plan, recruiter caps.
3. Card items have three tiers: `public`, `ask` (agent may say it if asked), `secret` (mediator only). Agents converse with public + ask; this keeps the team's "conversation carries information" thesis. Part 2's post-call `debrief` is accepted; the judge reads transcript + both debriefs.
4. Interview: live 5 to 7 minutes on Gemini Live + LiveKit (paid), Claude picks follow-ups and writes the card; text fallback. Technical design will follow the reference architecture studied from an existing internal AI interviewer (notes kept outside this repo).
5. Before double yes: a pair is proposed only if a public-safe topic exists; B sees "someone here thinks you should talk about <topic>", no name. On accept each person may reveal only their own secret items.
6. Only dataset personas and the team enter private goals this weekend; room QR sign-ups are public-only. No real encryption or access control needed for the demo; say so in the pitch.
7. Malicious agent: visual moment plus an output filter on the mediator's outward text, where the real risk is.
8. R151, R170, R198 are flagged recruiters; the demo story centres on the job-changer (R153).
9. Eval adds the dataset favour labels (64 vs 196) with the caveat that they measure existing trust, plus the swap control.

## 10. Interview: technical design

Pattern: Claude decides, Gemini Live speaks, and Claude is pulled, never pushed.

- Components: web client (LiveKit JS: mic, agent audio, captions; text mode over the LiveKit chat stream; card review screen at the end); token endpoint in the FastAPI backend (creates room `interview-<id>`, dispatches the agent with the config in dispatch metadata, never room metadata, which every participant can read); agent worker (LiveKit Agents, Python, Google realtime plugin, one job per interview, `modality` voice or text); Claude decider; Claude card writer.
- Turn loop: the agent greets first with a fixed opening question. Live detects end of turn (start around 2 to 2.5 s of silence, low sensitivity; tune with a person). When the person's turn is committed, the transcript turn is persisted and the Claude decider runs asynchronously with state plus the last turns. Live has one tool, `next_question`, and calls it after each answer; it returns the decider's stored question, waits up to a cap (about 1.5 s, to measure) if the decider is late, or returns a safe generic follow-up. Nothing is injected into Live's context mid-session (that produces rapid-fire questions, echo and double turns).
- Rules in code, not prompts: at most 2 follow-ups per topic, per-topic time budget, wrap-up at about 85 % of the clock, `end_interview` refused until the required topics (what you want and by when, who must not know, what you offer, how to approach you) had a chance. Silence check-in after about 15 s.
- Decider output (tool use): act (follow_up, next_topic, answer_question, wrap_up), topic, the next question, covered topics, notes for the card with a tier hint and the turn they come from.
- Card writer: one Claude call over the stored transcript (never Live's memory), strict schema: items with tier (`public`, `ask`, `secret`), category, text, evidence (turn and short literal quote), confidence. Code then drops items without evidence or with quotes not found in the transcript, forces sensitive categories (job search, company sale, who must not know, money, health) to `secret`, and strips `secret` from every response except the mediator's. The person confirms tiers on the review screen before saving.
- Transcription: Live's own transcript of the person is unreliable; add a parallel speech-to-text stream for the person if time allows, otherwise use Live's and let the review screen catch errors.
- Persistence: the worker writes each turn to the backend as it happens; nothing depends on the browser sending the transcript at the end.
- Text fallback: same worker, state, decider and card; Claude writes the reply directly. Doubles as the test harness (a scripted persona from the dataset answers in text).
- Prompts live as versioned files (`name.vN.md`), short Live prompt (the voice, not the decider; one question per turn; never read tiers aloud).
- Alternative rejected for now: speech-to-text, Claude, text-to-speech chain (best obedience, but expected replies above 4 s). Revisit only if a one-hour prototype measures it lower.
- Build order (about 6 h): token and dispatch with a Live greeting, measure latency; `next_question` with a static list and per-turn persistence; Claude decider with code rules and late fallback; card writer with validation and tier views; text fallback and scripted persona; two human runs to tune silence and the Live prompt.
- Data protection: voice and secret items go through third-party providers; validate with a human expert.

## 11. Simplifications for the MVP (Fri night)

- Interview: a fixed five-topic script that Gemini Live asks by voice, with a code clock and an `end_interview` gate. Claude writes and the code validates the three-tier card at the end. The per-turn Claude decider from section 10 is dropped for the MVP; it stays as a later improvement.
- Infra cost: LiveKit Cloud free Build plan (1,000 agent minutes a month, hard cap, no overage). The worker runs on our side, not on LiveKit's hosting. Gemini Live cost to be checked when creating the key.
- Team rules apply (`CLAUDE.md`): Part 3 edits only `matching/`, `interview/` and `eval/`; dependencies, Docker and a Railway service for the worker are asked of Part 4; `leak_flags` goes through a `[decision]` on #47 and two approvals.
- The contract pivot (#48) adds `Verdict.outcome`; the mediator fills it.

## 12. Changes after the plan review (Fri night)

- Voice interview is a must-have, not a stretch. Text mode stays as its fallback and test harness.
- The mediator is two calls: a scorer that reads secrets and returns numbers only, and a writer that never sees a secret and writes every text a person reads. The string filter is a second line.
- No contract change from Part 3: leak flags are logged as counts server side, never streamed. `judge` fills `Verdict.outcome` from the contract pivot (#48).
- Dataset fixes asked of Part 1: job-change values out of public interests, demo cluster and R023 in the seed, employer ids in `Person.extra`. `p26` (companies where I'd like to know someone) is not a secret.
- Demo profile: a 75-second, two-topic interview, plus a recorded full interview as backup.
- Dropped: the malicious-agent script (its first attack only proved the agent had no secret) and the favour-label eval.
- Offline mode and owner checks come from the platform (#56: `MOCK_PARTS`, per-profile `X-Edit-Token`); Part 3 adds neither. Simulated and Nova people never get secrets.
