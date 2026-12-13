import assert from "node:assert/strict";
import { test } from "node:test";
import { karumiDemoUrl } from "./features.ts";

test("only a karumi.ai link makes the Karumi demo button", () => {
  assert.equal(karumiDemoUrl("https://karumi.ai/d/abc"), "https://karumi.ai/d/abc");
  assert.equal(karumiDemoUrl("https://app.karumi.ai/demo/x"), "https://app.karumi.ai/demo/x");
  assert.equal(karumiDemoUrl(""), null);
  assert.equal(karumiDemoUrl("https://karumi.ai.evil.com/x"), null);
  assert.equal(karumiDemoUrl("javascript:alert(1)"), null);
});
