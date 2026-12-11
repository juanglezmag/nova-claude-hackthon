# Part 4: who can see and do what

`POST /profiles` returns an `edit_token` once. The front keeps it on that device and sends it as the `X-Edit-Token` header. Only a sha256 of it is stored. Check it with `app.platform.auth.require_owner(pid, token)`, which raises 403 with `{"code": "not_owner"}`; Parts 3 and 4 reuse it for the interview and the reveal.

| Route | Who |
|---|---|
| `GET /event`, `/event/attendees`, `/health`, `/ready` | anyone (attendees: public fields, never Nova people) |
| `GET /profiles/{pid}/card` | anyone gets public fields; the owner gets the full card |
| `POST /profiles/{pid}/intro` | owner |
| `GET /profiles/{pid}/matches` | owner (verdicts, reasons, conversation ids) |
| `GET /profiles/{pid}/intros` | owner (who asked whom) |
| `POST /matches/{mid}/request`, `POST /intros/{iid}/accept\|decline` | the owner of `by` |
| `GET /profiles/{pid}/run`, `POST /profiles/{pid}/runs` | anyone who knows the profile id. `EventSource` cannot send headers; `MAX_RUNS` and one run per profile cap the cost |
| `GET /runs/{rid}`, `/runs/{rid}/stream`, `GET /conversations/{cid}` | anyone holding the random id (48 bits for runs, uuid for conversations): ids only reach the owner's run |

Attendees nobody signs in for (seeded, simulated) have no token. Their agent answers an intro request at once with yes (a request is only possible on a match). With `UNOWNED_ANSWER=none` the request stays pending, nobody can answer it, and after 4 such requests that attendee is capped.

Deploying this over an existing database: live profiles created before it have no token and would behave as unowned. Wipe the database (or recreate those profiles) when it goes out.

Open for the team: whether `/run` should also need the token (it would need a fetch-based stream in the front instead of `EventSource`).
