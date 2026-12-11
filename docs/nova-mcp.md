# Nova Recruiter MCP (staging)

Status 2026-12-11: **auth blocked**. The endpoint, transport and auth scheme are known. Tools and
`search_results` fields are not yet, because no accepted token exists. Client code and offline
tests are ready in `backend/app/people/nova.py` and `backend/tests/test_nova.py`.

## Transport

- Endpoint: `https://staging-parallax.preview.novatalent.com/recruiter/mcp` (value of `NOVA_MCP_URL`).
- MCP over streamable HTTP (POST JSON-RPC, `Accept: application/json, text/event-stream`).
- Client: Python SDK `mcp` 2.x (`streamable_http_client` + `ClientSession`), pinned `mcp>=2.3,<3`.

## Auth

OAuth 2.1 bearer tokens. The token is **not** in the URL, and API-key headers are not accepted.

- Without a token: `401 {"error":"unauthorized","error_description":"Bearer token required."}` with
  `WWW-Authenticate: Bearer resource_metadata=".../.well-known/oauth-protected-resource"`.
- Protected resource metadata: authorization server is the same host.
- Authorization server metadata (`/.well-known/oauth-authorization-server`):
  - `authorization_endpoint` `/oauth/authorize`, `token_endpoint` `/oauth/token`,
    `registration_endpoint` `/oauth/register` (dynamic client registration), `revocation_endpoint` `/oauth/revoke`
  - `grant_types_supported`: `authorization_code`, `refresh_token` only (no `client_credentials`)
  - `code_challenge_methods_supported`: `S256` (PKCE)

The value currently in `NOVA_MCP_TOKEN` is shaped like `<prefix>_<id>:<secret>` (an API key pair,
not an OAuth access token). Sent as `Authorization: Bearer <value>` (whole value, or either part)
the server answers `401 Token is invalid or expired.` Basic auth, `X-API-Key` and the token as a
query parameter (`?token=`, `?access_token=`, `?api_key=`, `?key=`) all get `Bearer token required.`

A second token issued at 22:03 the same evening has the same `<prefix>_<id>:<secret>` shape and gets
the same `401 Token is invalid or expired.` Two fresh credentials from the same source failing the
same way means that source issues a credential of a different kind (most likely an API key or OAuth
client credential for another Nova API), not an MCP access token.

What unblocks it: an OAuth access token (plus refresh token) obtained once through the
authorization code + PKCE flow, logging in with the staging Recruiter account. The backend then
sends it as `Authorization: Bearer ...`. The Messages API MCP connector needs the same access
token (`authorization_token`), so it is not an alternative route around this.

## Login (one time, a person with the staging Recruiter account)

```bash
cd backend && .venv/bin/python -m app.people.nova_login
```

Registers a public OAuth client once (reused from `~/.config/nova-hackathon/client.json`), opens
the browser on `/oauth/authorize` with PKCE and a callback on `http://127.0.0.1:53682/callback`
(`NOVA_CALLBACK_PORT`), exchanges the code and writes `~/.config/nova-hackathon/token.json`
(mode 0600, outside the repo). `app/people/nova_auth.py` refreshes it when under 2 minutes are
left. On a server, point `NOVA_TOKEN_FILE` at a persistent path. If the token file is missing,
`nova.py` falls back to `NOVA_MCP_TOKEN`. The script prints only OAuth error fields, never tokens.

## Tools

Not listed yet (needs an accepted token). The client only ever calls:

| Tool | Use | Notes |
|---|---|---|
| `search_create` | start a search from a free-text description | query argument name read from the advertised `input_schema` (first of `query`, `description`, `prompt`, ...) |
| `search_results` | fetch profiles for a search id | id argument read from the schema (`search_id`, `searchId`, `id`, ...) |

Any other tool raises `ForbiddenToolError` before a request is sent. Campaign and message tools
are never called on staging.

## Fields returned by `search_results`

To fill in after the first accepted call. The mapper in `nova.py` is tolerant meanwhile:

| Person field | Taken from the first present of |
|---|---|
| `id` | `"N" + (id, profile_id, uuid, candidate_id)`, else `N<index>` |
| `display_name` | display_name, name, full_name, first_name, else `Nova profile <n>` |
| `headline` | headline, title, current_title, role, position |
| `city` | city, location (string or `{city}`) |
| `cv_text` | summary, bio, about, description, experience, work_history, career, education, skills |
| `extra` | every other key, plus `nova_id` |

Masked example (fixture in `tests/test_nova.py`, invented values):

```json
{"search_id": "s-0001",
 "results": [{"id": "a1b2", "name": "A*** P***", "headline": "Senior Product Manager",
              "location": {"city": "Madrid"}, "summary": "Product lead in payments.",
              "skills": ["payments", "B2B"], "seniority": "senior"}]}
```

## Behaviour in the backend

- `search_nova(query, limit)` in `app/people/__init__.py` delegates to `nova.search`.
- Budget `NOVA_TIMEOUT_S` (default 20 s). Any failure (auth, network, timeout, unexpected
  payload) logs only the error class and returns `[]`, so the demo keeps running.
- Nova people never get an agent or a conversation: they appear in the brief as people outside the
  room worth inviting.
- Live test: `NOVA_MCP_URL=... NOVA_MCP_TOKEN=... pytest -q -m live` (skipped without env).
