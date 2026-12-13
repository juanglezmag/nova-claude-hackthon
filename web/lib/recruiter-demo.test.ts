import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { DEMO_CANDIDATES, SLOT_COUNT, accept, cancel, decline, meetingTime, notThisTime, schedule, shortlist, startDemo, stats, undo, waitlist, type DemoState } from "./recruiter-demo.ts";

const NOW = new Date(2026, 5, 1, 9, 50);
const fresh = () => startDemo("Anything", "Me", NOW);
const best = (s: DemoState) => shortlist(s).map((c) => c.id);

test("slots start at the next quarter hour, 15 minutes apart", () => {
  assert.deepEqual(schedule(fresh()).map((x) => x.time), ["10:00", "10:15", "10:30", "10:45", "11:00"]);
  assert.equal(schedule(startDemo("A", "B", new Date(2026, 5, 1, 10, 0)))[0].time, "10:15");
});

test("deterministic: same input, same state", () => {
  assert.deepEqual(fresh(), fresh());
  assert.deepEqual(accept(fresh(), "c1"), accept(fresh(), "c1"));
});

test("shortlist is best first and ten invented candidates exist", () => {
  const scores = shortlist(fresh()).map((c) => c.score);
  assert.equal(scores.length, 10);
  assert.deepEqual(scores, [...scores].sort((a, b) => b - a));
  for (const c of DEMO_CANDIDATES) assert.ok(c.why.length >= 1 && c.why.length <= 3 && c.check && c.ask);
});

test("accept fills the slots in order, the sixth goes to the waitlist", () => {
  let s = fresh();
  const ids = best(s);
  ids.slice(0, SLOT_COUNT).forEach((id, n) => {
    const r = accept(s, id);
    s = r.state;
    assert.deepEqual(r.event.kind, "booked");
    assert.equal(meetingTime(s, id), schedule(fresh())[n].time);
  });
  const r = accept(s, ids[SLOT_COUNT]);
  assert.equal(r.event.kind, "waitlisted");
  assert.deepEqual(waitlist(r.state), [ids[SLOT_COUNT]]);
  assert.equal(meetingTime(r.state, ids[SLOT_COUNT]), "");
});

test("the waitlist is in score order, not arrival order", () => {
  let s = fresh();
  for (const id of best(s).slice(0, SLOT_COUNT)) s = accept(s, id).state;
  s = accept(s, "c9").state;
  s = accept(s, "c6").state;
  s = accept(s, "c8").state;
  assert.deepEqual(waitlist(s), ["c6", "c8", "c9"]);
});

test("cancel promotes the best person on the waitlist into the freed slot", () => {
  let s = fresh();
  for (const id of ["c1", "c2", "c3", "c4", "c5"]) s = accept(s, id).state;
  s = accept(s, "c9").state;
  s = accept(s, "c6").state;
  const r = cancel(s, "c2");
  assert.deepEqual(r.event, { kind: "cancelled", id: "c2", promoted: "c6", at: "10:15" });
  assert.equal(meetingTime(r.state, "c6"), "10:15");
  assert.deepEqual(waitlist(r.state), ["c9"]);
  assert.deepEqual(notThisTime(r.state).map((c) => c.id), ["c2"]);
});

test("cancel with an empty waitlist frees the slot and nobody is booked on their own", () => {
  const s = accept(fresh(), "c1").state;
  const r = cancel(s, "c1");
  assert.equal(r.state.slots.filter((x) => x.id).length, 0);
  assert.equal(stats(r.state).meetings, 0);
  assert.equal(cancel(r.state, "c1").event.kind, "none");
});

test("decline moves to Not this time and undo brings back", () => {
  const d = decline(fresh(), "c3").state;
  assert.ok(!best(d).includes("c3"));
  assert.deepEqual(notThisTime(d).map((c) => c.id), ["c3"]);
  assert.equal(accept(d, "c3").event.kind, "none");
  const u = undo(d, "c3").state;
  assert.deepEqual(u.status, fresh().status);
});

test("no duplicates: answering twice changes nothing", () => {
  const a = accept(fresh(), "c1").state;
  assert.equal(accept(a, "c1").event.kind, "none");
  assert.equal(decline(a, "c1").event.kind, "none");
  assert.equal(a.slots.filter((x) => x.id === "c1").length, 1);
});

test("stats come from the lists", () => {
  let s = accept(fresh(), "c1").state;
  for (const id of ["c2", "c3", "c4", "c5", "c6"]) s = accept(s, id).state;
  assert.deepEqual(stats(s), { talked: 10, goodFits: 5, meetings: 5, waiting: 1 });
});

test("the module imports nothing and never calls the API", () => {
  const src = readFileSync(new URL("./recruiter-demo.ts", import.meta.url), "utf8");
  assert.ok(!/^\s*import\s/m.test(src));
  assert.ok(!/fetch\(|XMLHttpRequest|@\/lib\/(api|recruiter)/.test(src));
});
