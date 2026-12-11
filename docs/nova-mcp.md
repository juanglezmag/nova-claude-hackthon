# Nova Recruiter MCP (staging)

Status 2026-12-11: tools and fields known from live calls through Claude Code's connector. The
backend client (`backend/app/people/nova.py`) follows the same flow; it still needs its own OAuth
token (see Login) for live calls from the server.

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
(mode 0600, outside the repo). `app/people/nova_auth.py` refreshes it when under 2 minutes are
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
| `matchPercentage` | `93` | `extra.match_percentage`, `why` |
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

## Behaviour in the backend

- `search_nova(query, limit)` in `app/people/__init__.py` delegates to `nova.search`.
  `pipeline._outside` calls it with the attendee's `wants` joined, once per run.
- Each new query creates one private DRAFT search in the account and spends one execution.
  Results are cached per normalised query for `NOVA_CACHE_S` (6 h) in the process.
- The saved search title is fixed (`hackathon: people worth inviting`), never the attendee's words.
- Budget `NOVA_TIMEOUT_S` (30 s). Any failure logs only the error class and returns `[]`.
- Nova people never get an agent or a conversation: they appear in the brief as people outside the
  room worth inviting.
- Live test: `NOVA_LIVE=1 pytest -q -m live` (skipped otherwise).
- Searches left in the staging account by discovery: #3592, #3593, #3594 (private).
