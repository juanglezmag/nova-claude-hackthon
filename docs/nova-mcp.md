# Nova Recruiter MCP (staging)

Status 2026-12-11: working live from the backend. `search_nova("senior product people in Madrid
fintech")` returns 5 `Person(source="nova")` (16 s the first time, 5–7 s after). Tools and fields
were first found through Claude Code's connector.

## Transport

- Endpoint: `https://staging-parallax.preview.novatalent.com/recruiter/mcp` (value of `NOVA_MCP_URL`).
- MCP over streamable HTTP. Client: Python SDK `mcp` 2.x (`streamable_http_client` + `ClientSession`).

## Auth

OAuth 2.1 bearer tokens only. No token in the URL, no API-key header.

- No token: `401 Bearer token required.` with
  `WWW-Authenticate: Bearer resource_metadata=".../.well-known/oauth-protected-resource"`.
- Authorization server on the same host: `/oauth/authorize`, `/oauth/token`, `/oauth/register`
  (dynamic client registration), `/oauth/revoke`. Grants: `authorization_code` (PKCE `S256`) and
  `refresh_token` only, so a person has to log in once in a browser.
- The `<prefix>_<id>:<secret>` credential in `NOVA_MCP_TOKEN` is not an MCP token: two of them
  got `401 Token is invalid or expired.` (as Bearer, whole or in parts; Basic, `X-API-Key` and
  query parameters get `Bearer token required.`).
- Works: Claude Code's own OAuth (`claude mcp add --transport http --scope user nova <url>`, then
  `/mcp` -> Authenticate). That token stays in Claude Code; the backend needs its own (below).

## Login for the backend (one time, a person with the staging Recruiter account)

```bash
cd backend && .venv/bin/python -m app.people.nova_login
```

Registers a public OAuth client once (reused from `~/.config/nova-hackathon/client.json`), opens
the browser on `/oauth/authorize` with PKCE and a callback on `http://127.0.0.1:53682/callback`
(`NOVA_CALLBACK_PORT`), exchanges the code and writes `~/.config/nova-hackathon/token.json`
(mode 0600, outside the repo). Nova registers the client as confidential (it returns a
`client_secret`) and requires it at the token endpoint; without it the exchange fails with HTTP
400. `app/people/nova_auth.py` refreshes it when under 2 minutes are
left. On a server, point `NOVA_TOKEN_FILE` at a persistent path. Without the file, `nova.py`
falls back to `NOVA_MCP_TOKEN`. The script prints only OAuth error fields, never tokens.

## Tools

The server exposes about 180 tools (ATS, CRM, campaigns, conversations, shortlists, contact
reveal...). The client may call only these three; any other name raises `ForbiddenToolError`
before a request is sent:

| Tool | Input | Output | Note |
|---|---|---|---|
| `search_create` | `title`, `description?`, `searchCriteria` (structured, required keys `general`, `roles`, `companies`, `languages`, `educations`) | the saved search: `id`, `status: "DRAFT"`, `visibility: "PRIVATE"`, criteria | no free text: the code builds the criteria |
| `search_execute` | `searchId`, `limit?` (≤200), `sort?` (default `bestMatch:DESC`) | `{search: {id, status: "COMPLETED", totalResults}, data: [rows], totalCount}` | **spends one search execution** of the account's quota |
| `search_results` | `searchId`, `limit?`, `offset?`, `sort?`, `isOpenToWork?` | `{data: [rows], totalCount}` | reads an executed search; a DRAFT search returns `{"data":[],"totalCount":0}` |

Not used on purpose: `agent_search_criteria` (free text, but it creates its own search and needs
`search_update`), `search_delete`, and anything that contacts people or changes lists.

## Row fields (`search_execute` / `search_results`)

| Field | Example (masked) | Used for |
|---|---|---|
| `profileId` | `anon-r753pmb4hjzz…` (already anonymised by Nova) | `Person.id = "N" + 12 chars`, `extra.nova_id` |
| `fullName` | `E*** O.` (Nova gives first name + initial) | `display_name` |
| `title` | `Senior Product Manager` | `extra.title` |
| `headline` | `Product Manager · Fintech & Digital Product` | `headline`, `cv_text` |
| `location` | `Madrid` | `city` |
| `totalYearsOfExperience` | `13` | `cv_text`, `extra.years_experience`, `why` |
| `latestExperience` | `{title, company, isCurrent, endDate?}` | `cv_text`, `extra.company`, `why` |
| `latestEducation` | `{school, degree, fieldOfStudy}` | `cv_text` |
| `matchPercentage` | `93` | `extra.nova_match` (internal, never shown: not in `why` nor any public text) |
| `searchPercentage`, `novaPercentage` | `83`, `73` | not used |
| `isNova`, `isOpenToWork`, `isOpenToOpportunities` | `false` | `extra.is_nova_member`, `extra.open_to_work` |
| `blacklist` | `null` or `{reason, blacklistedAt, blacklistedBy}` | rows with a blacklist are dropped |
| `novaUrl`, `linkedinUrl` | Recruiter app link, anonymised LinkedIn link | `extra.nova_url`; LinkedIn not kept |
| `shortlists`, `hiddenShortlistsCount`, `yearsInRelevantRoles` | `[]`, `0`, `null` | not used |

`extra.why` is what the brief shows (`pipeline._outside`), e.g.
`Staff Product Manager at D***, 12 years of experience, 93% match on Nova`.

## Query -> criteria (measured)

`criteria_for(query)`: known cities become `general.locations` (default: the event city, Madrid);
the other meaningful words become NICE_TO_HAVE keywords, adjacent pairs first as phrases.

| Criteria for "senior product people in Madrid fintech" | Results | Top match |
|---|---|---|
| words as MUST keywords (OR) | 4 | 2–14%, unrelated roles |
| phrases as MUST + fintech words NICE_TO_HAVE (hand-written) | 500 | 77–81% |
| pairs + words as NICE_TO_HAVE (what the code does, search #3594) | 500 | 65–93%, senior product and fintech product people |

## Latency (measured from the backend, 2026-12-11 22:10–22:30, staging)

| Step | Measured | Note |
|---|---|---|
| connect + `initialize` | 0.2 s typical, up to 28 s | spikes come and go |
| `search_create` | ~5 s | |
| `search_execute` | failed after 43 s, 44 s and 56 s with `GET /me/searches/<id> failed: timeout of 30000ms exceeded` (Nova's backend gives up at 30 s); succeeded on retry | the slow, quota-spending step |
| full search, first time (reusing the created search) | 16.2 s | `python -m app.people.nova "<query>"` |
| full search, criteria already executed (`search_results` only) | 5.4 s and 6.6 s, fresh processes | no execution spent |
| `search_results` while staging was degraded | 8.4 s ok; 41 s error | |
| `search_execute`, 2026-12-12 (C6, #155) | 74.7 s ok; 92 s `isError` timeout, then `search_results` on the same id had rows | the search completes on Nova anyway |
| `search_results` on a search still running, 2026-12-12 | 30 s `isError` timeout, repeatedly, for minutes; then 500 rows | heavy keyword criteria take minutes |

Through Claude Code's connector earlier the same evening, create and execute answered in seconds:
staging latency varies a lot, so the request path must not depend on it.

## Behaviour in the backend

- `search_nova(query, limit)` in `app/people/__init__.py` delegates to `nova.search`.
  `pipeline._outside` calls it with the attendee's `wants` joined, once per run.
- **Never blocks the brief for long.** The search runs in a background thread with its own budget
  (`NOVA_TIMEOUT_S`, 150 s). The caller waits at most `NOVA_WAIT_S` (8 s): if Nova has not answered,
  it gets `[]` now and the results are cached for the next call. A second call for a query still
  running shares the same search (no second execution). `nova.prefetch(query)` starts one early,
  e.g. when a profile is created (Part 4 decides where).
- **One execution per criteria, ever.** `~/.config/nova-hackathon/searches.json`
  (`NOVA_SEARCHES_FILE`) maps a hash of the criteria to `{search_id, executed_at}`, ids and times
  only. Executed: read with `search_results`. Created but not executed: read first (a failed
  execute usually completed on Nova anyway, see below); executed again only if it has no rows and
  the last attempt is older than 15 min. Never re-created. Results are cached in the process for
  `NOVA_CACHE_S` (6 h).
- **A failed `search_execute` is not a failed search (#155).** Nova keeps running the search after
  `search_execute` errors (Nova's own 30 s timeout as `isError`, or the MCP transport dropping the
  call as `MCPError`). Production search #3638 failed client side and ended COMPLETED with 500
  results. So after a failed execute the backend polls `search_results` on the same id
  (`POLL_TRIES` x `POLL_INTERVAL_S`), and a read that times out counts as "not yet". Reads of an
  executed search are retried once and never trigger a new execution.
- Warm a query before the demo: `cd backend && python -m app.people.nova "<query>"` (waits up to
  180 s, prints initials only).
- The saved search title is fixed (`hackathon: people worth inviting`), never the attendee's words.
- Any failure returns `[]` and logs the error classes, with nested `ExceptionGroup`s unwrapped. For an
  `MCPError` or a tool `isError` it adds the tool (`search_create` / `search_execute` /
  `search_results`), the JSON-RPC `code` and the server's message (one line, contact data and
  tokens removed, at most 200 chars). Never arguments, rows or tokens. Example:
  `ExceptionGroup[ExceptionGroup[NovaToolError tool=search_results message='GET /me/searches/3667/results failed: timeout of 30000ms exceeded']]`.
- Nova people never get an agent or a conversation: they appear in the brief as people outside the
  room worth inviting.
- Live test: `NOVA_LIVE=1 pytest -q -m live` (skipped otherwise).
- Searches left in the staging account by discovery and timing (private): #3592–#3594 from
  Claude Code, #3595–#3604 from backend runs (several created before a Nova timeout; the
  criteria map now prevents that).

## Deploy (Railway)

The token file lives on the captain's Mac, so on Railway the backend seeds it from variables
(`people/nova_auth.py`). Values are secrets: set them in Railway only, never in code, docs or chat.

Variables (names; also to add to `backend/.env.example`, which belongs to Part 4):

```
NOVA_MCP_URL=
NOVA_REFRESH_TOKEN=
NOVA_CLIENT_ID=
NOVA_CLIENT_SECRET=      # only if the client registration issued one
NOVA_TOKEN_ENDPOINT=     # optional: discovered from NOVA_MCP_URL when empty
NOVA_RESOURCE=           # optional: same
NOVA_TOKEN_FILE=/data/nova_token.json
```

- **Volume:** mount a Railway volume at `/data` and point `NOVA_TOKEN_FILE` into it.
- **First use:** no file yet, so the backend builds the token from the variables, refreshes it, and
  saves the result to `NOVA_TOKEN_FILE` (mode 0600, directory created).
- **Rotation:** if Nova rotates the refresh token, the variable goes stale. That is fine: once the
  file exists it wins over the variables, so the volume is the source of truth. If the volume is
  lost after a rotation, run `nova_login` again locally and re-export the variables.
- **Failure:** a refused refresh logs only the HTTP code and `search_nova` returns `[]`.
- **Copy the values:** after `python -m app.people.nova_login`, run
  `python -m app.people.nova_auth --export-env`. It prints the variable names only and puts
  `NAME=value` lines on the clipboard with `pbcopy` (macOS). Paste into Railway's raw editor, then
  clear the clipboard. Without `pbcopy`, open the token file yourself; do not print it.
