# Recruiter login: the company's side of the fair

A recruiter opens the join page, picks **I'm recruiting**, types the company code and their name, and sees the
candidates who asked to meet their company. No accounts and no passwords.

## How it works

1. **We give the codes.** On `/admin/<event>`, "Recruiter codes", the organiser creates one code per company
   (`KARUMI-7F4K-92QX-M3TB`). It is shown once. A new code for the same company stops the old one and signs its team out.
2. **The team shares it.** Everyone at the company types the same code and their own name. They join the stand that is
   already there: no new profile and no new agent.
3. **One inbox per company.** `/recruiter` lists the requests of all the company's stands (Karumi · Hiring and
   Karumi · Engineering), with a filter per stand: name, headline, score, why they fit. Accept or decline.
4. **First answer counts.** A second answer gets "already accepted". The list shows who answered, and the candidate sees
   who said yes ("Ana said yes").
5. **Then the meeting.** Either side proposes a time and a place, the other confirms, as between two attendees.

## What a recruiter can and cannot see

| Sees | Never sees |
|---|---|
| Candidates who matched and got a meeting, or asked for one | Everyone else (only a number) |
| Public headline, score, public reasons | Agent conversations, private goals, notes |
| What a candidate chose to share with the stand after the yes | Requests of any other company or event |

The code cannot edit or delete the stand: that still needs the stand's own key, which stays with us.

## Rules in the code

- A company with a live code **answers for itself**: nothing is accepted or confirmed on its behalf
  (`recruiters.answers`). With #297 the agents still book the meeting, but at such a stand it waits for the team:
  **Confirm this time** or **Can't make it**. Stands without a code say yes at once, as before. So for the demo one
  company can have a code and a person, and the others book directly.
- The company of a stand is the organiser's (`company_route.company_name`), never the name the stand gives itself.
- A stand whose company has a live code can have 60 requests waiting, because a team answers them. People, and stands
  without a code, keep the cap of 4.
- Codes (about 60 bits) and sign-ins are stored as hashes. A sign-in lasts 7 days. After 20 wrong codes in a minute from
  one address, its next wrong codes get "too many"; a right code always works, so nobody can lock a team out.
- The inbox reuses an event's lists for 3 seconds. Answers and erased candidates are read live.
- The name is what the person typed: it helps the team, it does not prove who they are.
- Work email (meetings v2), optional: `email` in the login body. Without it everything works as before and no company
  contact is ever sent. With it, a 6-digit code is mailed to that address (`people.send_login_code`), stored hashed, valid
  10 minutes, 5 tries, a new one at most once a minute. Only a **verified** email is copied to `Intro.recruiter_email`
  (when that recruiter accepts, proposes, confirms or cancels), and it is only used for the meeting emails. It is never in
  a row, never in `answered_by`, and nobody gets it back from the API. `email_status` (`none`, `pending`, `verified`) is in
  the login answer and the inbox.
- Cancel and the waitlist: either side cancels a meeting (`cancelled_by` says who). Only a **candidate** cancelling a
  **confirmed** meeting with a company stand frees a place: the next real match of that company (live, with an email, not
  covered by the one-meeting-per-company rule) gets a 15-minute offer, one chain per cancelled meeting, at most 5
  candidates, at the company's stand ("Stand N · Company", one meeting per stand and slot). Claiming is checked under the intros lock (erase state, slot free, one meeting
  per company); a company with a live code gets a **proposed** meeting its team confirms in the inbox.
- Clock: reminders 24 h and 1 h before a confirmed meeting, and the contacts email between 15 minutes and 3 hours after it
  starts, each once; a loop in the app's lifespan ticks every minute, `MEETING_CLOCK=0` turns it off.
- The recruiter's sign-in is saved apart from the attendee profile, so one laptop can play both sides.

## API

| Route | Who | What |
|---|---|---|
| `GET /admin/events/{slug}/recruiter-codes` | organiser | Companies, their stands, whether they have a code, team names |
| `POST /admin/events/{slug}/recruiter-codes` `{company}` | organiser | New code, shown once |
| `DELETE /admin/events/{slug}/recruiter-codes?company=` | organiser | Stops the code and signs the team out |
| `POST /recruiter/login` `{code, name, email?}` | anyone with the code | Sign-in token, sent later as `X-Recruiter-Token`, and `email_status` |
| `POST /recruiter/email/verify` `{code}` | recruiter | Verifies the work email: 422 `bad_code`, 429 `too_many_tries`, 410 `code_expired` |
| `POST /recruiter/email/resend` | recruiter | New code, 204; 429 `too_soon` within a minute |
| `POST /recruiter/logout` | recruiter | Ends this sign-in |
| `GET /recruiter/inbox` | recruiter | Company, stands, numbers and requests |
| `POST /recruiter/intros/{id}/accept`, `/decline` | recruiter | Answers a request |
| `POST /recruiter/intros/{id}/meeting`, `/meeting/confirm`, `/meeting/cancel` | recruiter | Proposes, confirms or cancels a time |

Candidate side of the same flow (edit token): `GET /offers/{id}?by=` (the freed place and up to 6 free slots),
`POST /offers/{id}/claim {by, at, place}` (409 `offer_expired`, `slot_taken`, `not_available`, `cap_reached`),
`POST /offers/{id}/decline {by}`.

## Not now

Personal invitations per teammate, companies making their own stand, sign-in with LinkedIn (it proves a name, not a
company), editing the company's agent.

## On the day

1. Check every company has its name on its stands in `/admin/<event>`.
2. Create the code only for the company a person will play. Keep it off slides, the public QR and GitHub.
3. After the demo, stop the code.
