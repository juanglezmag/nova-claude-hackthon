import assert from "node:assert/strict";
import { test } from "node:test";
import { barLine, byTime, firstName, freeBarSlot, orderHighlights, splitBeers, type Highlight } from "./beer-shape.ts";

test("bar slots leave 30 minutes on either side and never recycle a full slot", () => {
  const slots = ["20:00", "20:15", "20:30", "20:45", "21:00"].map(t => `2026-12-13T${t}:00+01:00`);
  assert.equal(freeBarSlot(slots, [slots[0], slots[4]]), slots[2]);
  assert.equal(freeBarSlot(slots, [slots[1], slots[3]]), null);
});

test("highlights read funny, in common, curious, keeping their order within a kind", () => {
  const list: Highlight[] = [
    { kind: "curious", text: "c" },
    { kind: "common", text: "m1" },
    { kind: "funny", text: "f" },
    { kind: "common", text: "m2" },
  ];
  assert.deepEqual(orderHighlights(list).map((h) => h.text), ["f", "m1", "m2", "c"]);
});

test("empty, blank or unknown highlights are dropped, and none is fine", () => {
  assert.deepEqual(orderHighlights(null), []);
  const odd = [{ kind: "funny", text: "  " }, { kind: "secret", text: "x" }] as unknown as Highlight[];
  assert.deepEqual(orderHighlights(odd), []);
});

test("the bar line shows the place and the Madrid time", () => {
  assert.equal(barLine({ place: "Bar after the event", at: "2026-12-13T19:30:00Z" }), "Bar after the event · 20:30");
  assert.equal(barLine({ place: "", at: "2026-12-13T19:30:00Z" }), "Bar after the event · 20:30");
});

test("beers are kept apart from professional meetings", () => {
  const { work, beers } = splitBeers([{ id: "a" }, { id: "b", kind: "beer" as const }, { id: "c", kind: undefined }]);
  assert.deepEqual(work.map((i) => i.id), ["a", "c"]);
  assert.deepEqual(beers.map((i) => i.id), ["b"]);
});

test("beers sort by time, the ones without a time last", () => {
  const list = [
    { id: "late", meeting: { at: "2026-12-13T20:45:00Z" } },
    { id: "none", meeting: null },
    { id: "early", meeting: { at: "2026-12-13T19:15:00Z" } },
  ];
  assert.deepEqual(byTime(list).map((i) => i.id), ["early", "late", "none"]);
});

test("first name of a full name", () => {
  assert.equal(firstName("  Lucía Fernández "), "Lucía");
  assert.equal(firstName("李"), "李");
});
