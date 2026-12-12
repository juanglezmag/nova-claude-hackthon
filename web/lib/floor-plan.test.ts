import assert from "node:assert/strict";
import { test } from "node:test";
import { SLOTS, fit, route, slotFor } from "./floor-plan.ts";

test("stands are numbered from 1 and past the last slot have no place", () => {
  assert.equal(slotFor(1), SLOTS[0]);
  assert.equal(slotFor(SLOTS.length), SLOTS.at(-1));
  assert.equal(slotFor(0), undefined);
  assert.equal(slotFor(SLOTS.length + 1), undefined);
});

test("no two stands overlap", () => {
  for (const [i, a] of SLOTS.entries())
    for (const b of SLOTS.slice(i + 1))
      assert.ok(a.x + a.w <= b.x || b.x + b.w <= a.x || a.y + a.h <= b.y || b.y + b.h <= a.y, `${a.where} / ${b.where}`);
});

test("every route starts at the entrance and ends at the stand's open side", () => {
  for (const s of SLOTS) {
    const d = route(s);
    assert.match(d, /^M500 598 /);
    const end = Number(d.split(" ").at(-1)!.slice(1));
    const want = { b: s.y + s.h + 4, r: s.x + s.w + 4, l: s.x - 4 }[s.face];
    assert.equal(end, want, s.where);
  }
});

test("fit cuts long names with an ellipsis and leaves short ones alone", () => {
  assert.equal(fit("Karumi", 16), "Karumi");
  assert.equal(fit("Northwind Industries Holdings", 16), "Northwind Indus…");
  assert.equal(fit("Northwind Industries Holdings", 16).length, 16);
  assert.equal(fit("  Nova  ", 16), "Nova");
});
