import assert from "node:assert/strict";
import { test } from "node:test";
import { SAMPLE_PID, SAMPLE_RUN, SAMPLE_STAR, sampleCaption, toEvent } from "./sample-run.ts";

test("the sample run plays a whole run, in order, with nobody from outside the room", () => {
  assert.equal(SAMPLE_RUN[0].ev.type, "shortlist");
  assert.equal(SAMPLE_RUN.at(-1)!.ev.type, "done");
  for (let i = 1; i < SAMPLE_RUN.length; i++) assert.ok(SAMPLE_RUN[i].at >= SAMPLE_RUN[i - 1].at);
  const sl = SAMPLE_RUN[0].ev;
  assert.ok(sl.type === "shortlist" && sl.outside.length === 0 && sl.candidates.length > 0);
  assert.ok(SAMPLE_RUN.some((t) => t.ev.type === "result" && t.ev.result.is_match));
});

test("raw events map like the live stream, unknown ones are skipped", () => {
  assert.deepEqual(toEvent({ at: 0, event: "verdict", data: { b_id: "x" } })?.type, "verdict");
  assert.equal((toEvent({ at: 0, event: "result", data: { b_id: "x" } }) as { with: string }).with, "x");
  assert.equal(toEvent({ at: 0, event: "redacted", data: {} }), null);
});

test("the sample run holds only the fair's stands, simulated attendees and the invented Lucía", () => {
  const stands = new Set(["L6a255539", "Lf6214295", "L4728edba", "L8b25d858"]);
  const ok = (id: string) => stands.has(id) || /^H\d+$/.test(id) || id === SAMPLE_PID;
  for (const { ev } of SAMPLE_RUN) {
    if (ev.type === "shortlist") ev.candidates.forEach((c) => assert.ok(ok(c.person_id), c.person_id));
    if (ev.type === "turn") assert.ok(ok(ev.turn.speaker) && ok(ev.with), ev.turn.speaker);
    if (ev.type === "verdict" || ev.type === "result") assert.ok(ok(ev.with), ev.with);
  }
});

test("the star of the sample run is a match with reasons and a first question", () => {
  const r = SAMPLE_RUN.find((t) => t.ev.type === "result" && t.ev.with === SAMPLE_STAR)?.ev;
  assert.ok(r && r.type === "result" && r.result.is_match);
  assert.ok(r.result.verdict.reasons.length >= 2 && r.result.verdict.first_question);
});

test("the narrator follows the run in order", () => {
  const at = (o: Partial<Parameters<typeof sampleCaption>[0]>) =>
    sampleCaption({ phase: "running", picked: 12, starTalking: false, starResult: null, ...o });
  assert.match(at({ phase: "connecting", picked: 0 }), /reads her profile/);
  assert.match(at({}), /talks to 12 agents/);
  assert.match(at({ starTalking: true }), /talking to Karumi/);
  assert.match(at({ starResult: "match" }), /said yes\. The other/);
  assert.match(at({ phase: "done", starResult: "match" }), /Both agents said yes/);
  assert.doesNotMatch(at({ phase: "done", starResult: null }), /said yes/);
});
