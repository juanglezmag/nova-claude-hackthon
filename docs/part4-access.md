# Part 4: who can see and do what

`POST /profiles` returns an `edit_token` once. The front keeps it on that device and sends it as the `X-Edit-Token` header. Only a sha256 of it is stored. Check it with `app.platform.auth.require_owner(pid, token)`, which raises 403 with `{"code": "not_owner"}`; Parts 3 and 4 reuse it for the interview and the reveal.

| Route | Who |
|---|---|
| `GET /event`, `/event/attendees`, `/health`, `/ready` | anyone (attendees: public fields, never Nova people) |
| `GET /profiles/{pid}/card` | anyone gets public fields; the owner gets the full card |
| `POST /profiles/{pid}/intro` | owner |
| `DELETE /profiles/{pid}` | owner. 204, always (a run in flight is cancelled, never a 409); see below |
| `GET /profiles/{pid}/matches` | owner (verdicts, reasons, conversation ids) |
| `GET /profiles/{pid}/intros` | owner (who asked whom) |
| `POST /matches/{mid}/request`, `POST /intros/{iid}/accept\|decline` | the owner of `by` |
| `GET /profiles/{pid}/run`, `POST /profiles/{pid}/runs` | owner (#267), or the organiser's admin bearer (`scripts/warm.sh` on seeded attendees). A 403 starts nothing |
| `GET /conversations/{cid}` | one of its two people (their edit token); 403 for anyone else and for an unknown id |
| `GET /runs/{rid}`, `/runs/{rid}/stream` | anyone holding the random run id (48 bits): only the owner's POST returns it (`EventSource` cannot send headers) |

Attendees nobody signs in for (seeded, simulated) have no token. Their agent answers an intro request at once with yes (a request is only possible on a match). With `UNOWNED_ANSWER=none` the request stays pending, nobody can answer it, and after 4 such requests that attendee is capped.

Deploying this over an existing database: live profiles created before it have no token and would behave as unowned. Wipe the database (or recreate those profiles) when it goes out.


## Delete my profile and the tombstone

`DELETE /profiles/{pid}` sets a tombstone for the id first (memory plus the `erased_ids` table, so it survives a restart), cancels that profile's run in flight, and then deletes: person, card, results, conversations, intros, runs, run events, stage rows, `pair_cache`, Part 3's vault entry (`app.matching.vault.delete`) and, when Part 3 adds it, its interviews (`app.interview.routes.forget(pid)`, ask #143). Other people's runs that name the profile lose its events and its shortlist entry. From the tombstone on, run events, conversations, results, pair cache rows, run rows and stage rows about that id are refused, so a run that was already going cannot write it back; `POST /profiles/{pid}/runs` and `GET /profiles/{pid}/run` answer 403 (the token of an erased profile is no longer valid). The front clears the saved id and token after any 204, and after a 403 whose card then answers 404.

## Front setting: `NEXT_PUBLIC_SITE_URL`

Public address of the front, used by the `/room` QR (`https://host`, no path; no scheme means https). Set it on Vercel. Without it the QR uses the page's own origin, and `/room` shows a warning when that host is localhost or a private IP.
