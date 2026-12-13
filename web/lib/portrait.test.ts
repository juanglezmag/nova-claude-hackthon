import assert from "node:assert/strict";
import { test } from "node:test";
import { portraitUri } from "./portrait.ts";

test("a portrait is the same for the same seed and different for another", () => {
  assert.equal(portraitUri("H001"), portraitUri("H001"));
  assert.notEqual(portraitUri("H001"), portraitUri("H002"));
  assert.match(portraitUri(""), /^data:image\/svg\+xml/);
});
