import assert from "node:assert/strict";
import { test } from "node:test";
import { partnerFor, standLogo } from "./partners.ts";

test("partnerFor matches partners however they are written", () => {
  for (const [c, want] of [["Karumi AI Madrid", "Karumi"], ["  KARUMI ", "Karumi"], ["Karumi.ai", "Karumi"], ["Nova Talent", "Nova"],
    ["Prosper-AI", "Prosper"], ["Anthropic", "Claude Community"], ["Claude Community", "Claude Community"]] as const)
    assert.equal(partnerFor(c)?.name, want, c);
});

test("partnerFor never gives a partner's card to another company", () => {
  for (const c of ["Nova Scotia Power", "Nova Pharma", "Novatech", "Claude Code Meetup", "Prosper Marketplace", "Clauden", "", "AI"])
    assert.equal(partnerFor(c), undefined, c);
});

test("standLogo: a partner's stand shows its logo; anyone else keeps the initials", () => {
  assert.equal(standLogo({ name: "Prosper AI · Hiring", is_stand: true, company: "Prosper" }), "/partners/prosper.png");
  assert.equal(standLogo({ name: "Karumi · Hiring", is_stand: true }), "/partners/karumi.png"); // no company set
  assert.equal(standLogo({ name: "Acme · Hiring", is_stand: true, company: "Acme" }), undefined);
  assert.equal(standLogo({ name: "Prosper AI · Hiring", is_stand: false, company: "Prosper" }), undefined);
  assert.equal(standLogo({ name: "Ana" }), undefined);
  assert.equal(standLogo(undefined), undefined);
});
