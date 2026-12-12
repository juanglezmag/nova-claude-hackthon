import assert from "node:assert/strict";
import { test } from "node:test";
import type { Attendee } from "./api";
import { byCompany, standNumber } from "./stands.ts";

test("standNumber reads the stand of a company meeting, as the server writes it", () => {
  assert.equal(standNumber("Stand 2 · Prosper"), 2);
  assert.equal(standNumber("Stand 12 · Karumi"), 12);
  assert.equal(standNumber("Stand 3"), 3); // booked before the company was in the place
  assert.equal(standNumber("  Stand 1 ·  Nova "), 1);
  for (const place of ["Mesa 1, zona central", "Terraza", "Standing desk", "Stand", "", null, undefined])
    assert.equal(standNumber(place), null, String(place));
});

test("byCompany numbers the companies in the organiser's order, as the server's Stand N", () => {
  const s = (id: string, company: string, order: number) => ({ id, name: id, is_stand: true, company, stand_order: order }) as Attendee;
  const got = byCompany([s("pe", "Prosper", 3), s("kh", "Karumi", 0), s("ph", "prosper", 2), s("ke", "Karumi", 1)]);
  assert.deepEqual(got.map(([c, team]) => [c, team.map((t) => t.id)]), [["Karumi", ["kh", "ke"]], ["prosper", ["ph", "pe"]]]);
});
