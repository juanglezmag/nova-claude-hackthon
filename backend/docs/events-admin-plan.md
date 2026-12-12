# Events admin: plan

Status: plan only, no code yet. Owner: @emiliomolinaroman (Part 4 and front). Written Saturday 12 Dec 2026.

## Why

From a short talk between Juan and Emilio on Saturday (transcript in Emilio's notes, 47 s, partly unclear):

> "una plataforma donde un administrador puede tener como los diferentes eventos [...] crear un evento y ese evento lo que te haga es crear un link o el report que luego vamos a proyectar [...] uno donde estemos nosotros y gente Nova y otro para testear la demo"

So: an organiser creates events; each event gives a join link and a report to project in the room. We need at least two events: **a test event** (us and people from Nova) and **a demo event** for the live pitch, so test data never shows up on stage.

Unclear in the recording, not used here: "la parte de advertising" (probably "admin") and "que sea seguro de crear" (safe to create? quick to create?).

## What exists today

| Where | What | Reuse |
|---|---|---|
| `main`, `contracts.py` | `Event(id, name, city, starts, ends, theme)` and one `DEFAULT_EVENT` | Keep the model as is. `id` is the slug. |
| `main`, `main.py` | `GET /event`, `GET /event/attendees`, `POST /profiles`. One global pool: `store.people` | Keep them as aliases of the default event. |
| `main`, `people.load_event_attendees(event_id)` | Seed loader already takes an event id | Call it per event. |
| `main`, `platform/auth.py` | Edit token per profile, sha256 stored, `secrets.compare_digest` | Same pattern for the admin token. |
| `main`, `platform/store.py` | SQLite tables as dicts (`Table(db, name, type)`) | Add `events` and `event_of` tables the same way. |
| `main`, `web/app/room` | Room QR page (`qrcode` package, `NEXT_PUBLIC_SITE_URL`) | Becomes the QR on the event page and the projected screen. |
| `main`, `web/app/admin` | Attendee list only. Commit `83ee52f`: "organiser reads no private data, matches stay private" | Starting point for the admin. See open decision 1. |
| PR #48 (`chore/contract-pivot`, commit `5c6e048`) | `GET /events/{slug}`, `/events/{slug}/attendees`, `POST /events/{slug}/profiles` with `consent`. Merged into `jgm/develop`, **reverted the same night** (`6190790`). It only accepted the default slug. | Reuse the route shapes and the `attendee_count` field, not the code. |
| `jgm/develop` today | Nothing on events: 0 commits ahead of `main` | None. |
| `docs/build-plan.md` section 4 | Same `/events/{slug}` routes; `Person.event` in the data model | Routes yes. `Person.event` no: it would change the contract (see below). |

## How others do it (short)

Source: public help centres, read Saturday; links at the end. Anything not found there is left out.

- **Luma:** the create form is title, date and time, location, cover. Capacity and questions come in a second step. The API needs only `name`, `start_at`, `timezone`. Custom slug `luma.com/my-event` (paid). QR per guest for check-in. Hosts are invited by email; check-in staff can scan but not export.
- **Brella:** join link `<app>/join/<code>`, one public code per event or personal one-use links. The only big-screen item is a social wall integration.
- **Grip:** meetings report and analytics for organisers. No display mode found.
- **2Connect:** consumer AI intros with double opt-in. Event version from $500; no organiser dashboard described.

What we copy: a tiny create form; a short slug in the join URL plus a QR; a per-event report with counts. Nobody we checked has a projected "live" screen, so ours is a small differentiator for the demo.

## Design

### Data (Part 4 only, no contract change)

```
events table   slug -> EventRecord
  EventRecord(event: Event,          # the contract model, unchanged
              kind: "test" | "demo",
              join_open: bool = True,
              seeded: bool = True,   # load the fictional attendees into this event
              created_at)
event_of table person_id -> slug     # live profiles only
```

- Seeded and simulated attendees are fictional and shared: an event with `seeded=True` includes them all. Live profiles belong to the one event they joined through.
- `DEFAULT_EVENT` stays and is created on start, so everything that uses `/event` keeps working.
- Two events are created on start from an env var, for example `EVENTS=nova-test:test,pitch-demo:demo`, so a redeploy never loses them even if the database is wiped.

**Why no `Person.event`:** it is cleaner, but it changes `contracts.py`, which needs a `[decision]` post and two approvals. The `event_of` table gives the same result inside Part 4. If the team prefers the field, it is a one-line move later.

### API (Part 4, `main.py` and `platform/`)

Public:

| Method | Path | Does |
|---|---|---|
| GET | `/events/{slug}` | Event plus `attendee_count`, `join_open` (shape of #48) |
| GET | `/events/{slug}/attendees` | Same public fields as `/event/attendees`, scoped |
| POST | `/events/{slug}/profiles` | Same as `POST /profiles`, plus `event_of[pid] = slug`. 403 if `join_open` is false |
| GET | `/events/{slug}/stats` | Counts only: attendees, agents run, conversations, matches, double yeses. No names, no text. Feeds the projected screen |

Admin, header `Authorization: Bearer <ADMIN_TOKEN>`:

| Method | Path | Does |
|---|---|---|
| GET | `/admin/events` | All events with their counts |
| POST | `/admin/events` | Create: `slug`, `name`, `city`, `starts`, `ends`, `theme`, `kind`. Slug: 3 to 40 chars, `a-z0-9-` |
| PATCH | `/admin/events/{slug}` | Open or close joining, rename |
| GET | `/admin/events/{slug}/conversations` | Conversations between fictional attendees only (decision 1) |

The existing routes keep working and mean "the default event".

**Pipeline change (the risky part):** the candidate pool for a run is the runner's event (live members of that event, plus seeded people if `seeded`). Intros and the cap of 4 then stay inside an event by construction, because only people from the same event can match.

### Admin access without login

- `ADMIN_TOKEN` env var on Railway, 32+ random characters. If it is unset, every `/admin/*` route answers 404, so a fresh deploy is closed by default.
- The backend compares the token with `secrets.compare_digest`, the same way `auth.py` does.
- The front asks for the token once on `/admin`, keeps it in `sessionStorage` (gone when the tab closes) and sends it as a header. It never goes in a URL, so it cannot leak through history, logs or `Referer` (OWASP: no secrets in query strings).
- `/admin` pages: `noindex` and `Referrer-Policy: no-referrer`, and no third-party scripts.
- Rotate the token after Sunday.
- The projected screen needs no token: it shows only counts (`/events/{slug}/stats`).

Rejected: a token in the URL (it leaks); Vercel password protection (paid, and it locks the whole site, including the join page).

### Screens (front, `web/`)

| Route | Who | What |
|---|---|---|
| `/e/{slug}` | Attendees | Event page and join form for that event (today's `/` and `/join`, with a slug) |
| `/e/{slug}/screen` | The projector | Big QR to join, event name, live counts refreshed every 5 s. Dark-room readable. No names |
| `/admin` | Organisers | Paste the token once; list of events with counts; "New event" form (name, dates, city, theme, kind; slug suggested from the name) |
| `/admin/{slug}` | Organisers | Join link with copy button, QR, download QR as PNG, "Open screen", open or close joining, attendees, and transcripts if decision 1 allows |

`/` redirects to the default event, so links already shared keep working.

## Event format: networking or job fair

Source: a talk on Saturday 12 Dec about university job fairs (transcript in Emilio's notes, second Whisper pass on the unclear parts). What it asks for, in their words:

> "si hay un match entre lo que tú buscas y lo que la empresa busca, tengáis un meeting dentro de su stand a cierta hora, para así tampoco tengan que repetir el discurso"
> "que también haya ciertos slots para ciertas empresas [...] que ellos te cuenten su película a cierta hora y que no haya cada chaval que vaya al stand"
> "gente que te salve el día de cada departamento, de cada sección"
> "por qué soy buen fit para ese puesto, qué tres cosas tengo que preguntar, y me lo apunto"

Read as (our interpretation, not their words):

- At a student fair almost everyone is a student, so student-to-student matches are worth little. The value is student to company.
- A company brings several people, ideally from different departments, not only HR, who "does not know the people inside the company".
- Each company offers time slots: a group talk at a set time, and short one-to-one meetings at its stand.
- On a match, the student gets a meeting at the stand at a set time and arrives with the homework done: why they fit, three questions to ask. The company person gets the same brief about the student.
- Unclear, not used: the end of the last line ("final del rol sin entender").

### What is built for Sunday (Part 4, `p4-admin-events`, issues #210 to #214)

A smaller model, decided by the platform session:

- A stand is an attendee marked per event: `EventRecord.stands: list[str]` (person ids, default empty), set through `EVENTS` or `PATCH /admin/events/{slug}`.
- Attendee lists return `is_stand`.
- `GET /admin/events/{slug}/stands` gives per stand: conversations, matches and double yeses (counts only).
- A meeting at the stand is the meeting from #179, set by hand: `place` is the stand, `at` the agreed time.
- No `format`, no companies or slots tables, no `extra["role"]`, no contract change.

The two-sided job fair and how it fits the bring-your-own-agent plan are in `backend/docs/byo-agent-plan.md`, section "Job fairs: two sides" (#208).

### Vision, after Sunday (not built)

If the stands model proves useful, the next step is a full job fair format:

- `EventRecord.format: "networking" | "job_fair"`, separate from `kind` (test or demo).
- A company with a stand and several staff, ideally from different departments. Staff join through a per-company invite link (code stored hashed), so nobody can claim to work at a company or have their agent declare it.
- Slots per company: a group talk at a set time, and one-to-one meetings at the stand. On a double yes, the first free slot fills the meeting from #179.
- Pool rule: students meet staff only, and the other way round. Colleagues never meet, which Part 3 already enforces through `employer_ids` (A4, #199).
- Brief worded for the case: why you fit this team and three questions to ask; the staff side sees who is coming and why. Three questions need Part 3 (`Verdict.first_question` is one).
- Over MCP: `get_event` returns the companies and open slots; later tools `list_slots` and `book_slot`, called only after the user asks.

Rough size: 10 h or more across Part 4, the front and Parts 1 to 3.

### For the pitch

1. One slide: "Same engine, a job fair": a candidate, three stands, a meeting at Stand B at 11:30 with the questions to ask.
2. In the demo, with Sunday's build: a stand attendee, a double yes, and the meeting set at the stand.

## Pull requests, in order

Each one small, with its own tests and the repo's PR template. Estimates are for one person with an agent.

| # | Branch | Part | What | Needs | Est. |
|---|---|---|---|---|---|
| 1 | `p4-events-store` | Back | `events` and `event_of` tables, `EVENTS` env var, `GET /events/{slug}`, `/attendees`, `POST /events/{slug}/profiles`, old routes as aliases | none | 2 h |
| 2 | `p4-events-pool` | Back | Run pool scoped to the event; tests that nobody matches across events and that the cap stays per event | 1 | 1.5 h |
| 3 | `p4-admin-token` | Back | `ADMIN_TOKEN`, `/admin/events` list, create, patch; `/events/{slug}/stats` | 1 | 1.5 h |
| 4 | `web-event-slug` | Front | `/e/{slug}` event page and join; `api.ts` takes a slug; `/` redirects | 1 | 1.5 h |
| 5 | `web-admin-events` | Front | `/admin` token gate, list, create form, `/admin/{slug}` with link and QR | 3, 4 | 2 h |
| 6 | `web-event-screen` | Front | `/e/{slug}/screen` projected report | 3 | 1.5 h |
| 7 | `p4-admin-conversations` | Both | Organiser transcripts, fictional attendees only (decision 1) | 3, 5 | 1.5 h |

Total about 10 to 11.5 hours. 1 to 3 and 4 to 6 can run in parallel against the mock once 1 is merged.

## Risks

| Risk | What we do |
|---|---|
| Cross-event leaks (a demo attendee matched with a test one, an intro or the cap across events) | PR 2 tests exactly that; the pool filter is the single point of scoping |
| `main.py` is busy: Parts 3 and 4 add routes there | Put the new routes in `platform/events.py` behind an `APIRouter`; one include line in `main.py` |
| The admin token leaks (screen sharing, a photo of the laptop) | Header only, `sessionStorage`, rotate after the event; admin can create events but cannot delete data |
| The projected screen shows personal data in a full room | Counts only. Names need decision 3 and the consent text to say so (see #146 on consent wording) |
| Database wiped on redeploy (see `docs/part4-access.md`) | Events come from `EVENTS` on start; only live profiles are lost, and the demo event starts empty anyway |
| Time: demo is Sunday 15:30 | Freeze line below |

## If there is no time

1. **Minimum that still gives two events (about 2 h):** PR 1 plus a tiny PR 4. Events come only from the `EVENTS` env var, with no admin UI. The screen is today's `/room` with a `?event=` slug.
2. **Zero code:** two backend deployments on Railway (`test` and `demo`), each with its own database, and two front env values. Same separation, no admin, nothing to review.
3. **Cut first:** organiser transcripts (PR 7), then the create form (PR 5, keep the env var), then the stats on the screen (show the QR only).

## Decisions (Emilio, Saturday 12 Dec)

1. **Organiser transcripts:** only conversations between fictional attendees (seeded and simulated). Conversations with a live attendee stay private, as `83ee52f` decided.
2. **Fictional attendees:** only in the demo event (`seeded=True`). The test event holds just us and the people from Nova.
3. **Projector:** QR and counts only, no names. The screen is public.
4. **Start:** PR 1 starts now; changes from review are folded in.

Still open: whether the full job fair format (vision above) is built after Sunday; whether this file moves to `docs/` (repo rule) and whether `Person.event` should replace the `event_of` table later.

## Sources

- Luma: [creating an event](https://help.luma.com/p/creating-an-event), [API create event](https://docs.luma.com/reference/post_v1-event-create), [custom URL](https://help.luma.com/p/updating-event-information), [check-in](https://help.luma.com/p/check-in), [hosts and managers](https://help.luma.com/p/adding-hosts-and-managers-to-your-event)
- Brella: [registration and join codes](https://help-organizers.brella.io/en/articles/203382-registration-process), [Walls.io integration](https://walls.io/partners/brella)
- Grip: [help centre index](https://support.grip.events/grip-engage)
- 2Connect: [2connect.ai](https://2connect.ai)
- OWASP: [information exposure through query strings](https://owasp.org/www-community/vulnerabilities/Information_exposure_through_query_strings_in_url); MDN: [Referrer-Policy](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Referrer-Policy); Vercel: [deployment protection](https://vercel.com/docs/deployment-protection)
