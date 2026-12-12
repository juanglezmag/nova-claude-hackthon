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
5. **Check the meeting.** After a candidate sends a meeting request, open **To confirm** and choose **Confirm this time** to accept the slot. A new time needs the other side's confirmation.

## What a recruiter can and cannot see

| Sees | Never sees |
|---|---|
| Candidates who matched and got a meeting, or asked for one | Everyone else (only a number) |
| Public headline, score, public reasons | Agent conversations, private goals, notes |
| What a candidate chose to share with the stand after the yes | Requests of any other company or event |

The code cannot edit or delete the stand: that still needs the stand's own key, which stays with us.

## Rules in the code

- A company with an active code **answers for itself**. The agents can suggest a meeting. Only count it as
  confirmed after the candidate requests the slot and the company agrees. A stand with no code is a demonstration
  preview. A preview gives no employer acceptance and contributes no confirmed meetings.
- [Stand hours](../backend/app/platform/settings.py) default to **09:00–19:00 Madrid time** (`STAND_OPEN_HOUR`, `STAND_CLOSE_HOUR`). The entire 15-minute meeting must fall within the fair’s start and end dates and the daily window.
- The company of a stand is the organiser's (`company_route.company_name`), never the name the stand gives itself.
- A stand whose company has a live code can have 60 requests waiting, because a team answers them. Individual
  attendees keep the cap of 4.
- Codes (about 60 bits) and sign-ins are stored as hashes. A sign-in lasts 7 days. After 20 wrong codes in a minute from
  one address, its next wrong codes get "too many"; a right code always works, so nobody can lock a team out.
- The inbox reuses an event's lists for 3 seconds. Answers and erased candidates are read live.
- The name is what the person typed: it helps the team, it does not prove who they are.
- The recruiter's sign-in is saved apart from the attendee profile, so one laptop can play both sides.

## API

| Route | Who | What |
|---|---|---|
| `GET /admin/events/{slug}/recruiter-codes` | organiser | Companies, their stands, whether they have a code, team names |
| `POST /admin/events/{slug}/recruiter-codes` `{company}` | organiser | New code, shown once |
| `DELETE /admin/events/{slug}/recruiter-codes?company=` | organiser | Stops the code and signs the team out |
| `POST /recruiter/login` `{code, name}` | anyone with the code | Sign-in token, sent later as `X-Recruiter-Token` |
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
