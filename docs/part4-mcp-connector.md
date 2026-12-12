# MCP connector URL (Part 4, E1)

The user's own assistant (claude.ai, Claude Code, ChatGPT) joins the event through an MCP server at
`/mcp/a/<token>`.

**Connector URL.** The URL is the credential: whoever holds it can use the MCP tools of that profile, and nothing else
(it is not the edit token and opens no edit endpoint). The app never logs the path, but an edge or proxy in front of it
(Railway, a CDN) may record it in its own logs, so treat the URL like a password and do not paste it in public places.

- Issue: `POST /profiles/agent` with `{"consent": true}` creates a profile shell (no card yet) and returns
  `{profile_id, edit_token, connector_url}`. Without consent it answers 422.
- Rotate: `POST /profiles/{pid}/connector` with `X-Edit-Token` (owner only) replaces the URL; the old one answers 404
  at once. Only one connector token is live per profile, and the new URL is shown only in that response.
- It dies with the profile: `DELETE /profiles/{pid}` removes the token and the URL answers 404.
- Base of the URL: env `PUBLIC_API_URL`, else the request's base URL with the scheme from `X-Forwarded-Proto`.

Env: `MCP_ALLOWED_HOSTS` and `MCP_ALLOWED_ORIGINS` (comma lists) switch on DNS rebinding protection; with
`MCP_ALLOWED_HOSTS` unset a warning is logged at startup. `/health` reports `"mcp": true|false`.
