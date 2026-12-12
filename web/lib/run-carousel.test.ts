import { test } from "node:test";
import assert from "node:assert/strict";
import type { RunSummary } from "./api.ts";
import {
  circularOffset,
  faceNames,
  narratorCopy,
  narratorVisible,
  runFacts,
  runOutcome,
  runSummary,
  nextSpeakerIsMe,
  stageOf,
  statusCopy,
  steps,
  visibleOffsets,
  wraps,
} from "./run-carousel.ts";

test("circularOffset gives the shortest signed distance around the ring", () => {
  assert.equal(circularOffset(5, 0, 6), -1); // the last one sits left of the first
  assert.equal(circularOffset(1, 0, 6), 1);
  assert.equal(circularOffset(3, 0, 6), 3);
  assert.equal(circularOffset(1, 0, 2), 1); // with two, the other one is on the right
  assert.equal(circularOffset(0, 0, 1), 0);
});

test("visibleOffsets never shows the same card on both sides", () => {
  assert.deepEqual(visibleOffsets(1), []);
  assert.deepEqual(visibleOffsets(2), [1]);
  assert.deepEqual(visibleOffsets(6), [-1, 1]);
});

test("nextSpeakerIsMe is the side that did not speak last", () => {
  assert.equal(nextSpeakerIsMe([], "me"), true);
  assert.equal(nextSpeakerIsMe([{ speaker: "me", text: "hi" }], "me"), false);
  assert.equal(nextSpeakerIsMe([{ speaker: "me", text: "hi" }, { speaker: "x", text: "yo" }], "me"), true);
});

test("statusCopy shows the next turn without claiming the server is generating it live", () => {
  assert.deepEqual(statusCopy("talking", { first: "Sara", myTurnNext: true }), { lead: "Your agent replies next", rest: "…" });
  assert.deepEqual(statusCopy("talking", { first: "Sara", myTurnNext: false }), { lead: "Sara’s agent replies next", rest: "…" });
  assert.deepEqual(statusCopy("waiting", { first: "Sara", myTurnNext: true }), { lead: "Up next.", rest: " A conversation with Sara’s agent." });
  assert.deepEqual(statusCopy("judging", { first: "Sara", myTurnNext: true }), { lead: "Checking the fit", rest: "…" });
  assert.deepEqual(statusCopy("match", { first: "Sara", reason: "Wants to co-found", myTurnNext: true }), { lead: "Worth meeting.", rest: " Wants to co-found." });
  assert.deepEqual(statusCopy("nomatch", { first: "Marc", reason: "Looking for investors", myTurnNext: true }), { lead: "No match.", rest: " Looking for investors." });
  assert.deepEqual(statusCopy("failed", { first: "Sara", myTurnNext: true }), { lead: "This conversation could not finish.", rest: "" });
});

test("statusCopy does not double the full stop of a reason", () => {
  assert.deepEqual(statusCopy("match", { first: "Sara", reason: "Wants to co-found.", myTurnNext: true }), { lead: "Worth meeting.", rest: " Wants to co-found." });
});

test("steps follow the run: picking, talking, results", () => {
  const states = (o: Parameters<typeof steps>[0]) => steps(o).map((s) => s.state);
  assert.deepEqual(states({ total: 0, finished: 0, live: 0, matches: 0, done: false }), ["active", "pending", "pending"]);
  assert.deepEqual(states({ total: 6, finished: 0, live: 0, matches: 0, done: false }), ["done", "active", "pending"]);
  assert.equal(steps({ total: 6, finished: 0, live: 0, matches: 0, done: false })[1].sub, "A short chat for each potential match.");
  const running = steps({ total: 6, finished: 0, live: 4, matches: 0, done: false });
  assert.deepEqual(running.map((s) => s.state), ["done", "active", "pending"]);
  assert.equal(running[1].sub, "0 of 6 assessed · 4 in progress.");
  const done = steps({ total: 6, finished: 6, live: 0, matches: 3, done: true });
  assert.deepEqual(done.map((s) => s.state), ["done", "done", "active"]);
  assert.equal(done[2].sub, "3 worth meeting. You decide whether to meet.");
  assert.equal(done[0].title, "Picked 6 people for you");
});

test("narratorCopy tells the story of the one in focus in one plain sentence", () => {
  const o = { first: "Lucía", myTurnNext: true };
  assert.equal(narratorCopy("talking", o), "What would make a meeting with Lucía worthwhile?");
  assert.equal(narratorCopy("judging", o), "Your agent is deciding whether Lucía is worth your time.");
  assert.equal(narratorCopy("match", { ...o, reason: "Both building hiring tools." }), "Lucía is worth meeting. Both building hiring tools.");
  assert.equal(narratorCopy("nomatch", { ...o, reason: "Looking for investors" }), "Not Lucía this time. Looking for investors.");
  assert.equal(narratorCopy("waiting", o), "Lucía is next.");
  assert.equal(narratorCopy("failed", o), "The conversation with Lucía's agent could not finish.");
});

test("runSummary says what is happening and what the person has to do, once", () => {
  assert.equal(runSummary("connecting", { total: 0, matches: 0 }), "Checking your profile and latest run…");
  assert.equal(
    runSummary("running", { total: 4, matches: 0 }),
    "Checking the shortlist. Saved conversations can be reused when the two cards are unchanged.",
  );
  assert.equal(runSummary("done", { total: 6, matches: 2 }), "6 of 6 assessed. 4 weren’t matches.");
  assert.equal(runSummary("done", { total: 4, matches: 4 }), "4 of 4 assessed. All assessed profiles matched.");
  assert.equal(runSummary("done", { total: 1, matches: 1 }), "1 of 1 assessed. All assessed profiles matched.");
  assert.equal(runSummary("done", { total: 3, matches: 0 }), "3 of 3 assessed. 3 weren’t matches.");
  assert.equal(runSummary("done", { total: 0, matches: 0 }), "");
  assert.equal(runSummary("lost", { total: 4, matches: 1, busy: true }), "Nothing has started yet.");
  assert.equal(runSummary("lost", { total: 4, matches: 1 }), "Results so far may be incomplete.");
});

test("a failed check is neither a decision nor a rejection", () => {
  const outcome = runOutcome(["failed", "match", "nomatch"], 1);
  assert.equal(outcome.finished, 2);
  assert.equal(outcome.failedRun, false);
  assert.equal(runSummary("done", outcome), "2 of 3 assessed. 1 wasn’t a match. 1 check failed before a decision.");
  assert.equal(steps({ ...outcome, done: true })[1].sub, "2 decisions · 1 failed.");
  const running = runOutcome(["failed", "waiting", "talking", "judging", "match"], 1);
  assert.equal(steps({ ...running, done: false })[1].sub, "1 of 5 assessed · 1 failed · 2 in progress.");
});

test("a failed run offers retry even before the shortlist, an empty shortlist stays empty", () => {
  for (const outcome of [runOutcome([], 1), runOutcome(["failed", "failed"], 2)]) {
    assert.equal(outcome.failedRun, true);
    assert.match(runSummary("done", outcome), /No decisions.*Try again/);
  }
  assert.equal(runOutcome([], 0).failedRun, false);
  assert.equal(runSummary("done", runOutcome([], 0)), "");
});

test("a global Nova error cannot cancel a completed decision", () => {
  const outcome = runOutcome(["nomatch"], 1);
  assert.equal(outcome.failedRun, false);
  assert.equal(outcome.failed, 0);
  assert.equal(outcome.finished, 1);
  assert.equal(runSummary("done", outcome), "1 of 1 assessed. 1 wasn’t a match.");
});

test("run facts count each chat once, excluding failed converse calls and repeated judge cache hits", () => {
  const report: RunSummary = {
    run_id: "r", status: "done", started_at: "2026-06-05T09:00:00Z", finished_at: "2026-06-05T09:00:12Z",
    duration_ms: 12_120, candidates: 4, conversations: 3, matches: 2, errors: 1, cached: false,
    stages: { converse: { calls: 4, errors: 1, cached: 2 }, judge: { calls: 3, errors: 0, cached: 2 } },
  };
  assert.equal(runFacts(report), "12.1 s · 1 new chat · 2 from cache · 1 error");
  assert.equal(runFacts({ ...report, duration_ms: 35, cached: true, errors: 0, stages: {
    converse: { calls: 4, errors: 0, cached: 4 },
  } }), "35 ms · 0 new chats · 4 from cache · 0 errors");
  assert.equal(runFacts({ ...report, stages: { converse: { calls: 4, errors: 0, cached: 0 } } }),
    "12.1 s · 4 new chats · 0 from cache · 1 error");
  assert.equal(runFacts({ ...report, stages: { converse: { calls: 4, errors: 0, cached: 0, models: ["fake"] } } }),
    "12.1 s · 4 simulated chats · 0 from cache · 1 error");
  assert.equal(runFacts({ ...report, duration_ms: null, stages: {} }),
    "Duration unavailable · Chat source unavailable · 1 error");
  assert.equal(runFacts({ ...report, conversations: 0, stages: {} }), "12.1 s · No completed chats · 1 error");
});

test("the narrator only shows while conversations are going", () => {
  assert.equal(narratorVisible("running", ["talking", "match"]), true);
  assert.equal(narratorVisible("running", ["match", "nomatch"]), false);
  assert.equal(narratorVisible("connecting", []), false);
  assert.equal(narratorVisible("lost", ["talking"]), false);
  assert.equal(narratorVisible("done", ["match"]), false);
});

test("stageOf says failed when there is an error, even with a result", () => {
  const result = { a_id: "a", b_id: "b", is_match: true, score: 80, conversation_id: "c", verdict: { a_id: "a", b_id: "b", value_for_a: 1, value_for_b: 1, evidence: [], first_question: "", reasons: [] } };
  assert.equal(stageOf({ turns: [], judging: false, result, error: "judge failed" }), "failed");
  assert.equal(stageOf({ turns: [], judging: false, result, error: null }), "match");
  assert.equal(stageOf({ turns: [{ speaker: "a", text: "hi" }], judging: false, result: null, error: null }), "talking");
  assert.equal(stageOf({ turns: [], judging: false, result: null, error: null }), "waiting");
});

test("steps with nobody picked and the run done: only the last step is active", () => {
  const states = steps({ total: 0, finished: 0, live: 0, matches: 0, done: true }).map((s) => s.state);
  assert.deepEqual(states, ["done", "done", "active"]);
});

test("statusCopy after the connection drops does not claim anyone is still talking", () => {
  const off = { first: "Sara", myTurnNext: true, connected: false };
  assert.deepEqual(statusCopy("talking", off), { lead: "Connection dropped.", rest: " This is what was said so far." });
  assert.deepEqual(statusCopy("judging", off), { lead: "Connection dropped.", rest: " This is what was said so far." });
  assert.deepEqual(statusCopy("waiting", off), { lead: "Connection dropped.", rest: " This conversation had not started." });
  assert.deepEqual(statusCopy("match", { ...off, reason: "Co-founder" }), { lead: "Worth meeting.", rest: " Co-founder." });
});

test("faceNames adds the surname initial only when a first name repeats", () => {
  assert.deepEqual(faceNames(["Prueba Carrusel", "Prueba Castro", "Ana López", "Luis"]), ["Prueba C.", "Prueba C.", "Ana", "Luis"]);
  assert.deepEqual(faceNames(["Sara Pérez", "Sara Gómez", "Sara"]), ["Sara P.", "Sara G.", "Sara"]);
  assert.deepEqual(faceNames([]), []);
});

test("wraps is true when a card would jump more than one place (it must not slide across the centre)", () => {
  assert.equal(wraps(undefined, 1), false);
  assert.equal(wraps(-1, 0), false);
  assert.equal(wraps(0, 1), false);
  assert.equal(wraps(-1, 1), true);
  assert.equal(wraps(-1, 2), true);
  assert.equal(wraps(2, -2), true);
});
