import { test } from "node:test";
import assert from "node:assert/strict";
import { askLabel, askName, bareQuestion, topMatches } from "./brief.ts";

test("askLabel names the person, falls back for placeholders and ids", () => {
  assert.equal(askLabel("Prosper AI · Hiring"), "Ask Prosper AI · Hiring first");
  assert.equal(askLabel("Attendee"), "Ask first");
  assert.equal(askLabel("L7938938f"), "Ask first");
  assert.equal(askLabel(""), "Ask first");
  assert.equal(askName(undefined), "");
  assert.equal(askLabel("Deedee"), "Ask Deedee first");
});

test("bareQuestion strips the old prefix and quotes, keeps a plain question", () => {
  assert.equal(bareQuestion("Lucía could ask Marco: What are you building?"), "What are you building?");
  assert.equal(bareQuestion("Demo podría preguntar a Irene: ¿Cuántos días de oficina?"), "¿Cuántos días de oficina?");
  assert.equal(bareQuestion("“How many office days do you expect in Barcelona?”"), "How many office days do you expect in Barcelona?");
  assert.equal(bareQuestion("What does success look like: in 90 days?"), "What does success look like: in 90 days?");
});

test("topMatches sorts by score, keeps the input, cuts to top unless all", () => {
  const list = [
    { id: "a", is_match: true, score: 60 },
    { id: "b", is_match: false, score: 90 },
    { id: "c", is_match: true, score: 85 },
    { id: "d", is_match: true, score: 70 },
    { id: "e", is_match: true, score: 65 },
  ];
  const before = JSON.stringify(list);
  const r = topMatches(list, 3, false);
  assert.deepEqual(r.shown.map((m) => m.id), ["c", "d", "e"]);
  assert.equal(r.total, 4);
  assert.equal(topMatches(list, 3, true).shown.length, 4);
  assert.equal(JSON.stringify(list), before);
  assert.equal(topMatches(list.slice(0, 2), 3, false).total, 1);
});

test("best fit: ahead on score, or tied and better for the weaker side", async () => {
  const { bestFitId, topMatches } = await import("./brief.ts");
  const m = (id: string, score: number, a = 4, b = 4) => ({ conversation_id: id, score, is_match: true, verdict: { value_for_a: a, value_for_b: b } });
  assert.equal(bestFitId([m("a", 90), m("b", 80)]), "a");
  assert.equal(bestFitId([m("a", 80, 5, 3), m("b", 80, 4, 4)]), null); // unsorted input: the caller sorts first
  // topMatches puts the mutual one first on a score tie, so it is the one crowned
  assert.equal(bestFitId(topMatches([m("a", 80, 5, 3), m("b", 80, 4, 4)], 3, false).shown), "b");
  assert.equal(bestFitId(topMatches([m("a", 80), m("b", 80), m("c", 80, 5, 5)], 3, false).shown), "c"); // same score, c is mutual
  assert.equal(topMatches([m("a", 80), m("b", 80), m("c", 80, 5, 5)], 3, false).shown[0].conversation_id, "c");
  assert.equal(bestFitId([m("a", 80, 4, 4), m("b", 80, 5, 3)]), "a");
  assert.equal(bestFitId([m("a", 80), m("b", 80)]), null);
  assert.equal(bestFitId([m("a", 90)]), null);
  assert.equal(bestFitId([]), null);
  // the caller passes topMatches' output, sorted by score, with or without "show all"
  const list = [m("low", 60), m("top", 90), m("mid", 80), m("x", 70)];
  assert.equal(bestFitId(topMatches(list, 3, false).shown), "top");
  assert.equal(bestFitId(topMatches(list, 3, true).shown), "top");
});

test("value dots: clamped to 0..5, null when there is no number", async () => {
  const { valueDots } = await import("./brief.ts");
  assert.equal(valueDots(4), 4);
  assert.equal(valueDots(7), 5);
  assert.equal(valueDots(-1), 0);
  assert.equal(valueDots(undefined), null);
  assert.equal(valueDots(Number.NaN), null);
});

test("short names for the meters", async () => {
  const { shortName } = await import("./brief.ts");
  assert.equal(shortName("Ana López"), "Ana");
  assert.equal(shortName("Karumi · Engineering"), "Karumi");
  assert.equal(shortName("The Browser Company · Hiring"), "The Browser Company");
  assert.equal(shortName("L7938938f"), "them");
  assert.equal(shortName("Attendee"), "them");
  assert.equal(shortName(""), "them");
  assert.equal(shortName("· Hiring"), "them");
});
