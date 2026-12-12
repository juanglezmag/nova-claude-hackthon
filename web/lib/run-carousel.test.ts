import { test } from "node:test";
import assert from "node:assert/strict";
import {
  circularOffset,
  faceNames,
  narratorCopy,
  narratorVisible,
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

test("statusCopy says who is doing what, by stage", () => {
  assert.deepEqual(statusCopy("talking", { first: "Sara", myTurnNext: true }), { lead: "Your agent is writing", rest: " to Sara's agent." });
  assert.deepEqual(statusCopy("talking", { first: "Sara", myTurnNext: false }), { lead: "Sara's agent is answering", rest: " for Sara." });
  assert.deepEqual(statusCopy("waiting", { first: "Sara", myTurnNext: true }), { lead: "Up next.", rest: " Your agent will talk to Sara's agent." });
  assert.deepEqual(statusCopy("judging", { first: "Sara", myTurnNext: true }), { lead: "Your agent is deciding", rest: " from the whole conversation." });
  assert.deepEqual(statusCopy("match", { first: "Sara", reason: "Wants to co-found", myTurnNext: true }), { lead: "Worth meeting.", rest: " Wants to co-found." });
  assert.deepEqual(statusCopy("nomatch", { first: "Marc", reason: "Looking for investors", myTurnNext: true }), { lead: "Said no for you.", rest: " Looking for investors." });
  assert.deepEqual(statusCopy("failed", { first: "Sara", myTurnNext: true }), { lead: "This conversation could not finish.", rest: "" });
});

test("statusCopy does not double the full stop of a reason", () => {
  assert.deepEqual(statusCopy("match", { first: "Sara", reason: "Wants to co-found.", myTurnNext: true }), { lead: "Worth meeting.", rest: " Wants to co-found." });
});

test("steps follow the run: picking, talking, results", () => {
  const states = (o: Parameters<typeof steps>[0]) => steps(o).map((s) => s.state);
  assert.deepEqual(states({ total: 0, finished: 0, live: 0, matches: 0, done: false }), ["active", "pending", "pending"]);
  assert.deepEqual(states({ total: 6, finished: 0, live: 0, matches: 0, done: false }), ["done", "active", "pending"]);
  const running = steps({ total: 6, finished: 0, live: 4, matches: 0, done: false });
  assert.deepEqual(running.map((s) => s.state), ["done", "active", "pending"]);
  assert.equal(running[1].sub, "0 of 6 finished · 4 talking now.");
  const done = steps({ total: 6, finished: 6, live: 0, matches: 3, done: true });
  assert.deepEqual(done.map((s) => s.state), ["done", "done", "active"]);
  assert.equal(done[2].sub, "3 worth meeting. You decide whether to meet.");
  assert.equal(done[0].title, "Picked 6 people for you");
});

test("narratorCopy talks about the one in focus and counts the rest", () => {
  const base = { first: "Lucía", myTurnNext: true, finished: 2, total: 6 };
  const c = narratorCopy("judging", { ...base, othersLive: 3 });
  assert.equal(c.say, "Your agent is reading its conversation with Lucía's agent to decide.");
  assert.equal(c.sub, "2 of 6 finished · 3 more talking now.");
  assert.equal(narratorCopy("judging", { ...base, othersLive: 0 }).sub, "2 of 6 finished.");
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
