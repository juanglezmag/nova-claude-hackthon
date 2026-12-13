import assert from "node:assert/strict";
import { test } from "node:test";
import { gradientFor, initialsOf, noEmoji } from "./beer-fun.ts";

test("noEmoji strips emoji and keeps the words", () => {
  assert.equal(noEmoji("Plays the bagpipes 🎶 in a band"), "Plays the bagpipes in a band");
  assert.equal(noEmoji("🍻🧗‍♀️🇪🇸"), "");
  assert.equal(noEmoji("Café, ñandú y 李"), "Café, ñandú y 李");
  assert.equal(noEmoji(""), "");
});

test("a person always gets the same gradient", () => {
  assert.deepEqual(gradientFor("H001"), gradientFor("H001"));
});

test("initials", () => {
  assert.equal(initialsOf("Lucía Zabaleta Irigoyen"), "LI");
  assert.equal(initialsOf("李"), "李");
  assert.equal(initialsOf(" "), "?");
});
