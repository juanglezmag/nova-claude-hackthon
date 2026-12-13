# Style comparison (`/styles`, #356)

The same four screens, with the same invented people, in several styles. The real app does not use anything from this folder.

**To build a version,** replace one file in `versions/` and nothing else. Copy from `versions/today.tsx`.

- Default export: a `StyleVersion` (see `types.ts`) with the name, the idea in one sentence, three differences and four screens.
- `results` and `match` are the job seeker's side, `shortlist` and `brief` the recruiter's.
- Show all the data of `sample.ts` that today's version shows. Never change the sample to fit a style.
- `go("match")` opens another screen in the same frame. Every screen needs its way back.
- The root element fills the frame: `min-h-full`, with its own background and text colour.
- Use container sizes (`@2xl:`), not window sizes (`md:`): the frame is 375 px wide on "Phone".
- No `position: fixed`, no global CSS, no new packages, no network calls, no real people or companies.
- Text contrast of at least 4.5 to 1, buttons at least 44 px high, and no motion when the device asks for less.
