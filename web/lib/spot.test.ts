import assert from "node:assert/strict";
import { test } from "node:test";
import { countdownText, looksLikeEmail, offerChoice, slotLabel } from "./spot.ts";

test("countdown runs down to 0:00 and stays there", () => {
  const now = Date.parse("2026-12-13T10:00:00Z");
  assert.equal(countdownText("2026-12-13T10:15:00Z", now), "15:00");
  assert.equal(countdownText("2026-12-13T10:14:32Z", now), "14:32");
  assert.equal(countdownText("2026-12-13T10:00:05Z", now), "0:05");
  assert.equal(countdownText("2026-12-13T09:59:00Z", now), "0:00");
});

test("a slot on the day of now reads Today, in Madrid time", () => {
  const now = Date.parse("2026-12-13T10:00:00Z");
  assert.equal(slotLabel("2026-12-13T11:30:00Z", now), "Today, 12:30");
  assert.match(slotLabel("2026-12-14T11:30:00Z", now), /^Monday 14 December, 12:30$/);
});

test("email check is basic: one @, a dot after it, no spaces", () => {
  assert.ok(looksLikeEmail(" ana@example.com "));
  assert.ok(!looksLikeEmail("ana@example"));
  assert.ok(!looksLikeEmail("ana example@x.com"));
  assert.ok(!looksLikeEmail(`${"a".repeat(120)}@x.com`));
});

test("an offer with no free slots has nothing to book", () => {
  assert.deepEqual(offerChoice([]), { kind: "none" });
  const slots = [{ at: "2026-12-13T11:30:00Z", place: "Stand 4 · Karumi" }];
  assert.deepEqual(offerChoice(slots), { kind: "pick", slots });
});
