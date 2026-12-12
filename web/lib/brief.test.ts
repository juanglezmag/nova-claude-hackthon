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

test("best fit: the first only when it beats the second outright", async () => {
  const { bestFitId } = await import("./brief.ts");
  const m = (id: string, score: number) => ({ conversation_id: id, score });
  assert.equal(bestFitId([m("a", 90), m("b", 80)]), "a");
  assert.equal(bestFitId([m("a", 80), m("b", 80)]), null);
  assert.equal(bestFitId([m("a", 90)]), null);
  assert.equal(bestFitId([]), null);
});

test("value dots are clamped to 0..5", async () => {
  const { valueDots } = await import("./brief.ts");
  assert.equal(valueDots(4), 4);
  assert.equal(valueDots(7), 5);
  assert.equal(valueDots(-1), 0);
  assert.equal(valueDots(undefined), 0);
  assert.equal(valueDots(Number.NaN), 0);
});
