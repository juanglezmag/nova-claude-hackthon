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
| Candidates who asked to meet the company | Candidates who did not ask (only a number) |
| Public headline, score, public reasons | Agent conversations, private goals, notes |
| What a candidate chose to share with the stand after the yes | Requests of any other company or event |

The code cannot edit or delete the stand: that still needs the stand's own key, which stays with us.

## Rules in the code

- A company with a live code **answers for itself**: nothing is accepted on its behalf. `recruiters.answers(pid)` says so.
  **For #297** (stands say yes for the demo): skip the automatic yes when `recruiters.answers(stand_id)` is true. So for
  the demo one company can have a code and a person, and the others can say yes at once.
- A stand whose company has a live code can have 60 requests waiting, because a team answers them. People, and stands
  without a code, keep the cap of 4.
- Codes (about 60 bits) and sign-ins are stored as hashes. A sign-in lasts 7 days. After 20 wrong codes in a minute from
  one address, its next wrong codes get "too many"; a right code always works, so nobody can lock a team out.
- The inbox reuses an event's lists for 3 seconds. Answers and erased candidates are read live.
- The work email typed at sign-in is kept private on the intros that person handles (`Intro.recruiter_email`): the meeting
  emails (reminders, cancel, contacts after the meeting) go to it. No row ever returns it.
- The name is what the person typed: it helps the team, it does not prove who they are.
- The recruiter's sign-in is saved apart from the attendee profile, so one laptop can play both sides.

## API

| Route | Who | What |
|---|---|---|
| `GET /admin/events/{slug}/recruiter-codes` | organiser | Companies, their stands, whether they have a code, team names |
| `POST /admin/events/{slug}/recruiter-codes` `{company}` | organiser | New code, shown once |
| `DELETE /admin/events/{slug}/recruiter-codes?company=` | organiser | Stops the code and signs the team out |
| `POST /recruiter/login` `{code, name, email}` | anyone with the code | Sign-in token, sent later as `X-Recruiter-Token` |
| `POST /recruiter/logout` | recruiter | Ends this sign-in |
| `GET /recruiter/inbox` | recruiter | Company, stands, numbers and requests |
| `POST /recruiter/intros/{id}/accept`, `/decline` | recruiter | Answers a request |
| `POST /recruiter/intros/{id}/meeting`, `/meeting/confirm`, `/meeting/cancel` | recruiter | Proposes, confirms or cancels a time |

## Not now

Personal invitations per teammate, companies making their own stand, sign-in with LinkedIn (it proves a name, not a
company), editing the company's agent.

## On the day

1. Check every company has its name on its stands in `/admin/<event>`.
2. Create the code only for the company a person will play. Keep it off slides, the public QR and GitHub.
3. After the demo, stop the code.
