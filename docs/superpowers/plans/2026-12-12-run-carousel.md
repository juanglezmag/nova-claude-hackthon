# Live run carousel Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the two-column grid of full transcripts on `/run/{pid}` with three live steps, a narrator line, a circular focus carousel with faces underneath, and a sheet to read any conversation in full.

**Architecture:** Pure logic (stages, copy, circular offsets, steps) lives in `web/lib/run-carousel.ts` and is unit tested with Node's built-in test runner. Presentation lives in three new client components. `run-view.tsx` keeps its reducer, effect and SSE handling untouched (PR #205 edits them) and only swaps the JSX it renders.

**Tech Stack:** Next.js 16.5 (App Router), React 19.3, Tailwind 4.3, TypeScript. Tests: `node --test` (Node 25 strips TypeScript types natively; no new dependency).

**Spec:** `docs/superpowers/specs/2026-12-12-run-carousel-design.md` (prototype: `docs/superpowers/specs/2026-12-12-run-carousel-prototype.html`, tab A4).

## Global Constraints

- Nothing moves on its own: focus changes only on click, arrow, swipe or keyboard.
- Brand on `main`: ink `#0b0d12`, cobalt `#1f3bff` means "yes", `bg-wash` for a highlighted match row. Never mint (the `mint` token is a legacy alias of cobalt). Font is Geist via `font-sans`/`font-display`.
- Copy is in English, exactly as written in the spec's Design section.
- Do not touch the reducer, `useEffect`, `begin`, `follow`, `resume` or the `run` ref in `run-view.tsx`.
- Respect `SHOW_CONVERSATIONS` from `@/lib/features`: when false, no "Read all" and no sheet.
- `prefers-reduced-motion: reduce`: no slide or pulse animation (the global rule in `globals.css` already disables transitions; reuse it).
- Ownership: `web/` is shared and Emilio edits it. The PR needs his review before merge.

## Review Focus

- A run with 1 or 2 conversations: circular sides must not show the same card twice (1: no sides; 2: right side only). Tested in Task 1.
- A conversation that fails (`error`): status line "This conversation could not finish.", face state "Failed", no "Read all" until it has turns. Tested in Task 1 (copy) and checked in Task 5.
- Threads arrive one by one during the shortlist and on reconnect: focus is kept by `person_id`, not by index, so it does not jump when `order` grows. Checked in Task 3.
- Long names and long messages on a 390px screen: names truncate, the card keeps its fixed height. Checked in Task 5 (phone screenshot).
- The run drops (`phase: "lost"`) while the sheet is open: the sheet keeps showing what it has and the error box still shows under the steps. Checked in Task 5.

---

### Task 1: Pure logic and its tests

**Files:**
- Create: `web/lib/run-carousel.ts`
- Create: `web/lib/run-carousel.test.ts`
- Modify: `web/package.json` (script `"test": "node --test lib/"`)
- Modify: `web/tsconfig.json` (add `"**/*.test.ts"` to `exclude`, so `next build` ignores the `.ts` import in tests)

**Interfaces:**
- Produces (all exported from `web/lib/run-carousel.ts`, no imports except `import type { MatchResult, Turn } from "@/lib/api"`):
  - `type Stage = "waiting" | "talking" | "judging" | "match" | "nomatch" | "failed"`
  - `interface ThreadLike { turns: Turn[]; judging: boolean; result: MatchResult | null; error: string | null }`
  - `stageOf(t: ThreadLike): Stage` (same rules as today's `stageOf` in `run-view.tsx`)
  - `isFinished(s: Stage): boolean` (match, nomatch, failed)
  - `isLive(s: Stage): boolean` (talking, judging)
  - `firstName(name: string): string`
  - `circularOffset(i: number, focus: number, n: number): number` returns the shortest signed distance; for `n === 2` the other card is `+1`
  - `visibleOffsets(n: number): number[]` returns `[]` for 1, `[1]` for 2, `[-1, 1]` for 3 or more
  - `nextSpeakerIsMe(turns: Turn[], me: string): boolean` (true when there are no turns or the last speaker is not `me`)
  - `statusCopy(stage: Stage, o: { first: string; reason?: string; myTurnNext: boolean }): { lead: string; rest: string }`
  - `SHORT_STATE: Record<Stage, string>` = Up next, Talking, Deciding, Worth meeting, Said no, Failed
  - `type StepState = "done" | "active" | "pending"`
  - `steps(o: { total: number; finished: number; live: number; matches: number; done: boolean }): { state: StepState; title: string; sub: string }[]`
  - `narratorVisible(phase: string, stages: Stage[]): boolean` (true only when `phase === "running"` and at least one stage is not finished)
  - `narratorCopy(stage: Stage, o: { first: string; reason?: string; myTurnNext: boolean; finished: number; total: number; othersLive: number }): { say: string; sub: string }`

- [ ] **Step 1: Write the failing tests** in `web/lib/run-carousel.test.ts` (import from `./run-carousel.ts`):
  - `circularOffset`: `(5, 0, 6) === -1`, `(1, 0, 6) === 1`, `(3, 0, 6) === 3`, `(1, 0, 2) === 1`, `(0, 0, 1) === 0`.
  - `visibleOffsets`: `(1)` deep-equals `[]`, `(2)` `[1]`, `(6)` `[-1, 1]`.
  - `nextSpeakerIsMe`: `([], "me") === true`; last speaker `"me"` gives `false`; last speaker `"x"` gives `true`.
  - `statusCopy("talking", {first:"Sara", myTurnNext:true})` is `{lead:"Your agent is writing", rest:" to Sara's agent."}`; with `myTurnNext:false` it is `{lead:"Sara's agent is answering", rest:" for Sara."}`; `"waiting"` is `{lead:"Up next.", rest:" Your agent will talk to Sara's agent."}`; `"judging"` is `{lead:"Your agent is deciding", rest:" from the whole conversation."}`; `"match"` with reason `"Wants to co-found"` is `{lead:"Worth meeting.", rest:" Wants to co-found."}`; `"nomatch"` is `{lead:"Said no for you.", rest:" <reason>."}`; `"failed"` is `{lead:"This conversation could not finish.", rest:""}`; a reason that already ends in `.` is not doubled.
  - `steps({total:6, finished:0, live:0, matches:0, done:false})` states are `["active","pending","pending"]`; with `live:4` they are `["done","active","pending"]` and step 2 sub is `"0 of 6 finished · 4 talking now."`; with `done:true, finished:6, matches:3` they are `["done","done","active"]`, step 3 sub `"3 worth meeting. You decide whether to meet."`, step 1 title `"Picked 6 people for you"`.
  - `narratorCopy("judging", {first:"Lucía", ..., finished:2, total:6, othersLive:3})` gives `say: "Your agent is reading its conversation with Lucía's agent to decide."`, `sub: "2 of 6 finished · 3 more talking now."`; with `othersLive:0` the sub is `"2 of 6 finished."`.
  - `stageOf` returns `"failed"` when `error` is set even if `result` exists.
  - `narratorVisible("running", ["talking","match"]) === true`; `("running", ["match","nomatch"]) === false`; `("connecting", [])`, `("lost", ["talking"])` and `("done", ["match"])` are all `false`.

- [ ] **Step 2: Run them and see them fail**
  Run: `cd web && npm test`
  Expected: FAIL, cannot find module `./run-carousel.ts`.

- [ ] **Step 3: Implement `web/lib/run-carousel.ts`** with the signatures above. Copy for `steps` and `narratorCopy` is in the spec's Design points 1 and 3; the prototype's `stepsHTML()` and the A2 narrator in `update()` are the reference for wording.

- [ ] **Step 4: Run the tests and see them pass**
  Run: `cd web && npm test`
  Expected: all pass, 0 fail.

- [ ] **Step 5: Commit**
  ```bash
  git add web/lib/run-carousel.ts web/lib/run-carousel.test.ts web/package.json web/tsconfig.json
  git commit -m "run carousel: pure logic for stages, copy and circular focus, with node tests"
  ```

### Task 2: Steps and "What's happening here?"

**Files:**
- Create: `web/components/run-steps.tsx`

**Interfaces:**
- Consumes: `steps()`, `StepState` from Task 1.
- Produces: `RunSteps({ total, finished, live, matches, done }: { total: number; finished: number; live: number; matches: number; done: boolean })` and `WhatsHappening()`.

- [ ] **Step 1: Implement `RunSteps`**: an `<ol>` grid of 3 (`grid-cols-1 sm:grid-cols-3`). Each step: circle (✓ when done, the number otherwise), title, sub. Active: `border-ink`, white, small shadow, a ring animation on the circle. Pending: title `text-neutral-500`. Below `sm`, steps have no border and only the active one shows its sub.
- [ ] **Step 2: Implement `WhatsHappening`**: a `<details>` with summary "What's happening here?" and the four `<li>` lines from the prototype, closed by default.
- [ ] **Step 3: Type check**
  Run: `cd web && npx tsc --noEmit`
  Expected: no errors.
- [ ] **Step 4: Commit** `git add web/components/run-steps.tsx && git commit -m "run carousel: live steps and on-demand help"`

### Task 3: Carousel, card, faces and narrator

**Files:**
- Create: `web/components/run-carousel.tsx`
- Modify: `web/app/globals.css` (only if a keyframe is missing: `ring` for the active step)

**Interfaces:**
- Consumes: Task 1 (`stageOf`, `circularOffset`, `visibleOffsets`, `statusCopy`, `narratorCopy`, `nextSpeakerIsMe`, `SHORT_STATE`, `isLive`, `isFinished`, `firstName`); `Avatar` from `@/components/ui`; `SHOW_CONVERSATIONS` from `@/lib/features`.
- Produces:
  - `interface CarouselThread { id: string; name: string; headline?: string; t: ThreadLike & { candidate: { why?: string } } }`
  - `RunCarousel({ pid, threads, showNarrator, onOpen }: { pid: string; threads: CarouselThread[]; showNarrator: boolean; onOpen: (id: string) => void })`
  - `StatusLine({ stage, first, reason, myTurnNext })` (reused by the sheet)
  - `Bubbles({ pid, name, turns, typing, myTurnNext })` (reused by the sheet; labels the first message of each side "· speaks for you" / "· speaks for {first}")

- [ ] **Step 1: Focus state.** `const [focusId, setFocusId] = useState<string | null>(null)`; the focused index is `threads.findIndex(x => x.id === focusId)`, falling back to 0. Never store an index.
- [ ] **Step 2: Layout.** Measure the container width with a `ResizeObserver` in a small `useWidth(ref)` hook inside this file. Desktop (width ≥ 640): centre card `min(500, 0.46 * W)`, side cards fill the rest minus two 14px gaps, centre height 450, sides 390 vertically centred. Phone: centre `0.8 * W`, sides `0.9 * centre`, heights 460 and 400. Cards are absolutely positioned with `transform: translate(x, y)` and `transition: transform, width, height 550ms cubic-bezier(.2,.75,.2,1)`. Cards whose `circularOffset` is not 0 and not in `visibleOffsets(n)` get `opacity-0 pointer-events-none`.
- [ ] **Step 3: Card.** Header (Avatar `lit` on match, name, headline, both truncate), `StatusLine` (match on `bg-wash` with a cobalt dot; no match on `bg-neutral-100`; live with a pulsing ink dot), `Bubbles` bottom-anchored with a 44px top fade mask, footer "x of y messages" (hidden on side cards) and "Read all →" (hidden when `!SHOW_CONVERSATIONS`). Side cards are `cursor-pointer` and clicking them sets focus.
- [ ] **Step 4: Faces.** One button per thread in order: Avatar 32px with a status dot (pulsing ink live, cobalt match, ink no match, red failed, grey waiting), first name, `SHORT_STATE`. The focused one has `bg-neutral-100` and bold name. Prev and next arrows wrap around. Under them: "`{i+1} of {n} · {name}`".
- [ ] **Step 5: Narrator.** When `showNarrator`, an ink box with a "Right now" label, `narratorCopy` for the focused thread, and when the focused one is finished and another is live, a cobalt button "Next: {first} is talking →" that sets focus to the first live thread.
- [ ] **Step 6: Input.** Swipe on the track (pointerdown/pointerup, 45px threshold), and ←/→ on `window` while no sheet is open (the parent passes `onOpen`; ignore keys when `document.activeElement` is an input or textarea).
- [ ] **Step 7: Type check and lint**
  Run: `cd web && npx tsc --noEmit && npm run lint`
  Expected: no errors.
- [ ] **Step 8: Commit** `git add web/components/run-carousel.tsx web/app/globals.css && git commit -m "run carousel: circular focus carousel with faces and narrator"`

### Task 4: Conversation sheet

**Files:**
- Create: `web/components/conversation-sheet.tsx`

**Interfaces:**
- Consumes: `CarouselThread`, `StatusLine`, `Bubbles` from Task 3.
- Produces: `ConversationSheet({ pid, threads, openId, onClose, onMove }: { pid: string; threads: CarouselThread[]; openId: string | null; onClose: () => void; onMove: (id: string) => void })`

- [ ] **Step 1: Implement.** `role="dialog"`, `aria-modal`, labelled by the name. Right panel `w-[min(560px,100%)]` from `sm` up; bottom sheet `h-[88vh] rounded-t-2xl` below `sm`. Header: avatar, name, headline, "`{i+1}/{n}`" with ← → (wrap around, call `onMove`) and ✕. Then `StatusLine`, all turns via `Bubbles`, and when there is a result a box "Worth meeting · {score}/100" (`bg-wash`) or "Your agent said no · {score}/100" (`bg-neutral-50`) with every reason as a list, plus "Open as a page →" to `/conversations/{conversation_id}`. Esc and the scrim call `onClose`; ←/→ inside call `onMove`. Focus the close button on open and return focus to the "Read all" button on close. Keep the scroll at the bottom only if it already was (new turns arrive live).
- [ ] **Step 2: Type check and lint**
  Run: `cd web && npx tsc --noEmit && npm run lint`
  Expected: no errors.
- [ ] **Step 3: Commit** `git add web/components/conversation-sheet.tsx && git commit -m "run carousel: sheet to read a conversation in full, live"`

### Task 5: Wire into the run view and check it end to end

**Files:**
- Modify: `web/components/run-view.tsx` (imports; replace the local `Stage`, `stageOf`, `STAGE_CHIP`, `SEGMENT` and `ConversationCard` with the new modules; replace the segment bar and the grid in `RunView`'s JSX)

**Interfaces:**
- Consumes: `RunSteps`, `WhatsHappening` (Task 2), `RunCarousel` (Task 3), `ConversationSheet` (Task 4), `stageOf`, `isFinished`, `isLive`, `narratorVisible` (Task 1).

- [ ] **Step 1: Swap the JSX.** Under `PageTitle`: `WhatsHappening`; then `RunSteps` (from `total`, `finished`, live count, `matches`, `state.phase === "done"`); then the error boxes and empty state as today; then, when `total > 0`, `RunCarousel` with `threads = state.order.map(id => ({ id, name: nameOf(byId, id), headline: byId[id]?.headline, t: state.threads[id] }))` and `showNarrator={narratorVisible(state.phase, stages)}`; then `ConversationSheet` controlled by `const [openId, setOpenId] = useState<string | null>(null)`; then `OutsideRoom` as today. Remove the segment bar and the grid. Keep the subtitle text and title logic exactly as they are.
- [ ] **Step 2: Static checks**
  Run: `cd web && npm test && npx tsc --noEmit && npm run lint && npm run build`
  Expected: tests pass, no type or lint errors, build succeeds.
- [ ] **Step 3: Real run on the local stack** (follow the `verificar-entorno` skill). API with stubs: `cd backend && .venv/bin/uvicorn app.main:app --port 8765`; front: `cd web && npm run dev`. Join, finish or skip the interview, reach `/run/{pid}`. Take headless Chrome screenshots at 1400px and 390px wide: mid-run and when done. Look for: left side card is the last conversation; narrator gone when done; faces states match the cards; a long name truncates; "Read all" opens the sheet and ← → moves through conversations.
- [ ] **Step 4: Same with `NEXT_PUBLIC_SHOW_CONVERSATIONS=0`**: no "Read all", no sheet.
- [ ] **Step 5: Commit** `git add web/components/run-view.tsx && git commit -m "run carousel: live run shows steps, narrator and the focus carousel instead of the grid"`
