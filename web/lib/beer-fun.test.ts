import assert from "node:assert/strict";
import { test } from "node:test";
import { emojiOf, gradientFor, hobbyEmoji, initialsOf, readPassed, swipeOf, tiltOf } from "./beer-fun.ts";

test("hobbies get an emoji, accents and case ignored, 🎯 by default", () => {
  assert.equal(hobbyEmoji("Escalada en el rocódromo los martes"), "🧗");
  assert.equal(hobbyEmoji("Hace pan de masa madre; la masa se llama Pepa"), "🍞");
  assert.equal(hobbyEmoji("Tiene una gata llamada Kubernetes"), "🐈");
  assert.equal(hobbyEmoji("Juega al mus en el bar del barrio"), "🃏");
  assert.equal(hobbyEmoji("Coleccionar sellos"), "🎯");
  assert.equal(hobbyEmoji("Plays the bagpipes in a band"), "🎶");
  assert.equal(hobbyEmoji("Has a cat called Kubernetes"), "🐈");
  assert.equal(hobbyEmoji("Bakes sourdough bread; the starter is called Pepa"), "🍞");
  assert.equal(hobbyEmoji("Plays mus (a Spanish card game) at the neighbourhood bar"), "🃏");
  assert.deepEqual(emojiOf([]), ["🍻"]);
  assert.deepEqual(emojiOf(["Escalada", "Bouldering y café", "Surf"]), ["🧗", "🏄"]);
});

test("a person always gets the same gradient", () => {
  assert.deepEqual(gradientFor("H001"), gradientFor("H001"));
});

test("initials, swipe threshold and tilt", () => {
  assert.equal(initialsOf("Lucía Zabaleta Irigoyen"), "LI");
  assert.equal(initialsOf("李"), "李");
  assert.equal(initialsOf(" "), "?");
  assert.equal(swipeOf(150), "cheers");
  assert.equal(swipeOf(-150), "pass");
  assert.equal(swipeOf(40), null);
  assert.equal(tiltOf(1000), 18);
});

test("passed ids read safely", () => {
  assert.deepEqual(readPassed('["a","b"]'), ["a", "b"]);
  assert.deepEqual(readPassed("nope"), []);
  assert.deepEqual(readPassed(null), []);
});
