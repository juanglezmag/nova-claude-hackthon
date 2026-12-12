# Beforehand · Five minutes live, three for questions

**Opening line**

“Alex has five years building voice agents for healthcare. Prosper needs a voice engineer. Why would Alex skip that queue? Watch the question about where the job happens.”

## Set up offstage

- Use a rehearsal event with fictional data, a staffed test stand and a teammate acting as its recruiter. Set up the [recruiter login](../recruiter-login.md) offstage at `/join?as=recruiter`. Use a separate browser profile for each candidate and the recruiter. Keep credentials and real attendees off the projector.
- Verify the exact event link on both devices and the [public role criteria](../company-agents/plan.md). Check the API's `/health` for `ok` and `mock_parts`. This indicates server mode. Only claim an external integration worked if you can show its output.
- Stand hours default to **09:00–19:00 Madrid time**. The full 15-minute meeting must fit inside both that window and the event's start and end dates. Check that the rehearsal event has a future slot.
- Prepare Dani’s positive case **before** the talk. Open **Review results** and stop at **Suggested time**. From the fair page, use **Check meeting times**. This leaves the slot free. Record a 60-second backup of a separate successful rehearsal with synthetic profiles. Open it offline at the start frame and label it with its origin and time.
- Before inviting anyone, repeat the privacy test. Put a unique fictional date only in a **Reserved** field and a different marker in a **Private** field. Check the **Public** card, every transcript and each public brief. The owner's saved summary may include Reserved details. Private items stay out of it. If either marker leaks, stick to synthetic data and keep the public QR off screen.

### Two test cases

| Case | Paste into the CV text field | What to verify |
|---|---|---|
| Live · Alex Demo | I have five years building low-latency voice agents for healthcare in Python. I need a fully remote AI engineering job from Madrid. I cannot relocate or commute. | Find the question about working arrangements. Prosper lists a hybrid engineering role in Barcelona. Check whether the reason reflects that conflict. |
| Prepared · Dani Demo | I have four years in full-stack engineering with React and Python. Customers use my Playwright browser automation in production. I want a product engineering job in person in Madrid. | Use a staffed test stand with these requirements. Look for an evidence-based first question and a suggested time. |

These are test expectations. Report the result on screen, even if the agent makes a mistake.

## Stage clock

| Elapsed | Operator | Speaker |
|---|---|---|
| 0:00–0:25 | Start Alex's run from a reviewed profile. Show the candidate's constraint. | Use the opening line. Explain that both people and the listed employer profiles in the example are simulated. |
| 0:25–1:10 | Show the stand criteria and one turn. Check the duration, new chats, cache hits and errors at completion. | “UPV recorded 41,798 CV submissions in two days. Which of those conversations should happen in person?” Point to the detail the agent checks. If any chats came from cache, disclose that before discussing the example. Live candidate pairs are excluded from cache writes. |
| 1:10–1:55 | Open the reason for the decision. If the run is still pending at 1:20, switch to the labelled recording or prepared result. | Read one exchange. Explain what each side knew, what the judge decided and which question a human should ask next. |
| 1:55–2:55 | Switch to Dani's prepared result. Press **Send meeting request**. Show **Request sent**. On the recruiter device, go to **To confirm → Confirm this time**. Return to the candidate’s **Meetings** and show the stand on the map. | Distinguish the suggested time, the candidate's action and the recruiter's confirmation. **Demo stand · Sample time** is a preview only. Count attendance only after the actual meeting. |
| 2:55–4:10 | Show the [single offer and closest alternative](../business-model.md). | “UC3M offered a €375 package with a room and CV collection. The company still had to select and invite people. Our proposed €400 add-on tests whether we can save that work. The organiser keeps €120 and we receive €280 before costs. Candidates join free.” |
| 4:10–4:45 | Show one real integration result if available, then the pilot metric. | “We want one careers service and four employers. We will compare qualified meetings held per recruiter-hour with their current process and ask who wants to buy again.” |
| 4:45–5:00 | Close. Keep the remaining seconds for delays. | “Beforehand. Agents meet before you do.” |

## Failure plan

| Symptom | Action |
|---|---|
| Wi-Fi, service or model fails | Announce the switch to a recorded rehearsal. Play only the relevant segment, then continue with the offer. Keep the original finish time. |
| Queue or slow run | Use a single live candidate. Default settings allow [four concurrent runs and a 150-second limit](../../backend/app/platform/settings.py). Delay any public QR until the end. |
| No match, wrong decision or no recruiter available | Show what happened, then identify the prepared case. Never describe a preview as a recruiter's acceptance. |
| Sponsor service unavailable | Show a preloaded stand as a simulation. A Nova badge or partner logo cannot establish a live API call. |

## Three minutes of questions

Use the first sentence to answer directly. Spend up to 30 seconds per question and leave time for follow-ups.

1. **Why agents?** Dialogue can uncover a constraint and give the candidate a question to take to the stand. To measure its value, compare the same judge on fresh labelled pairs with and without conversation. The [earlier experiment](../business-model.md#does-dialogue-earn-its-cost) is exploratory.
2. **Who agreed to the meeting?** Point to the two actions on separate devices. If only a proposed time exists, say so. The stand actor represents our test employer.
3. **Why €400?** At €50 per recruiter-hour, eight hours saved would cover the fee. That is a hypothesis. Ask for a paid order, record labour and attendance, then test renewal.
4. **Who sees private information?** Show the effective public card and the synthetic disclosure test. Organisers can read conversations. Explain the current controls and remaining limits before collecting real data.
5. **How far does it scale?** State the observed shortlist size, duration, cache usage and errors. The service prioritises selected stands. Use the [cost scenarios](../business-model.md#what-one-fair-could-earn) only as assumptions.

After rehearsing, log the build, run mode, time to first turn, time to results, failed pairs, meeting state and total stage time. Remove the test profiles through their owner sessions, check that the proposed slots are free and revoke the test code.

## Local rehearsal without sponsor accounts

After [installing the project dependencies](../../README.md#run-locally), use two terminals from the project root. This exercises the real request and confirmation workflow with scripted conversations and a simulated judge. Both stands and all names are fictional. Use the short form, skip the optional interview and leave the email blank.

```sh
cd backend
.venv/bin/python -m scripts.rehearsal
```

```sh
cd web
NEXT_PUBLIC_API_URL=http://127.0.0.1:8875 npm run dev -- --hostname 127.0.0.1 --port 3375
```

Open [the candidate page](http://127.0.0.1:3375/) and [the recruiter page](http://127.0.0.1:3375/recruiter) in separate browser profiles on this computer. Use the disposable Demo One code from the first terminal. Demo Two has no recruiter. Before confirmation, check that the calendar action is absent. After confirmation, check that both views show the same time. Cancel, then verify the slot is available again. Stop both terminals with Ctrl-C and close the temporary browser profiles. The in-memory event disappears when the API stops.
