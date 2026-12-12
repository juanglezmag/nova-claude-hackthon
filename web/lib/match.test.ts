import assert from "node:assert/strict";
import { test } from "node:test";
import { heroOf, matchCopy, matchState } from "./match.ts";

const at = (h: number) => `2026-12-13T${String(h).padStart(2, "0")}:00:00+01:00`;
const intro = (id: string, meeting: object | null, extra: object = {}) =>
  ({ id, other_id: id, other_name: id, direction: "sent", status: "accepted", created_at: at(9), decided_at: null,
     meeting: meeting && { place: "Stand 1", by_agents: true, proposed_by_you: true, updated_at: at(9), ...meeting }, ...extra }) as never;

test("a confirmed meeting beats an earlier proposed one", () => {
  const hero = heroOf([intro("a", { at: at(10), status: "proposed" }), intro("b", { at: at(12), status: "confirmed" })]);
  assert.equal((hero as { id: string }).id, "b");
});

test("same state: the earliest wins", () => {
  const hero = heroOf([intro("late", { at: at(14), status: "confirmed" }), intro("early", { at: at(11), status: "confirmed" })]);
  assert.equal((hero as { id: string }).id, "early");
});

test("cancelled meetings, beers, pending intros and an empty list never make a hero", () => {
  assert.equal(heroOf([]), undefined);
  assert.equal(heroOf([intro("c", { at: at(10), status: "cancelled" })]), undefined);
  assert.equal(heroOf([intro("beer", { at: at(20), status: "confirmed" }, { kind: "beer" })]), undefined);
  assert.equal(heroOf([intro("p", { at: at(10), status: "proposed" }, { status: "requested" })]), undefined);
  assert.equal(heroOf([intro("none", null)]), undefined);
});

test("a bad time sorts last instead of breaking the order", () => {
  const hero = heroOf([intro("bad", { at: "not a date", status: "confirmed" }), intro("ok", { at: at(15), status: "confirmed" })]);
  assert.equal((hero as { id: string }).id, "ok");
});

test("the words follow the meeting's state", () => {
  assert.equal(matchState({ status: "confirmed", proposed_by_you: true }), "held");
  assert.equal(matchState({ status: "proposed", proposed_by_you: true }), "waiting");
  assert.equal(matchState({ status: "proposed", proposed_by_you: false }), "confirm");
  assert.match(matchCopy("held", "Ana").note, /held/);
  assert.doesNotMatch(matchCopy("waiting", "Ana").note, /held/);
  assert.match(matchCopy("waiting", "Ana").note, /Waiting for Ana/);
  assert.equal(matchCopy("confirm", "Ana").link, "Confirm in Meetings");
  assert.doesNotMatch(matchCopy("waiting", "Ana").title, /You're meeting/);
});
