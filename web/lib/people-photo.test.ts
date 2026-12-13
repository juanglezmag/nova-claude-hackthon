import assert from "node:assert/strict";
import { test } from "node:test";
import { isWoman, photoFor } from "./people-photo.ts";

test("the first name picks the set, the whole name picks the photo, always the same", () => {
  assert.ok(isWoman("Lucía Valcárcel") && isWoman("Carmen Ruiz") && isWoman("Esther"));
  assert.ok(!isWoman("Víctor Mena") && !isWoman("Andrés Cifuentes") && !isWoman("Luca Bianchi"));
  assert.equal(photoFor("Marta Salvador"), photoFor("Marta Salvador"));
  assert.match(photoFor("Marta Salvador"), /^\/people\/w(0[1-9]|[12]\d|30)\.jpg$/);
  assert.match(photoFor("Andrés Cifuentes"), /^\/people\/m\d\d\.jpg$/);
});

test("no face for what is not a person's name", () => {
  assert.equal(photoFor(""), null);
  assert.equal(photoFor("Karumi · Hiring"), null);
  assert.equal(photoFor("H001"), null);
  assert.equal(photoFor("Lf6214295"), null);
  assert.match(photoFor("Edda") ?? "", /^\/people\//);
});
