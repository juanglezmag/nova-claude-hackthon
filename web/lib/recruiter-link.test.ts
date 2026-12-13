import assert from "node:assert/strict";
import { test } from "node:test";
import { parseRecruiterLink, recruiterLink } from "./recruiter-link.ts";

test("a link carries the code after the # and comes back the same", () => {
  const url = recruiterLink("https://x.test", "ACME-AAAA-BBBB-CCCC", "Ana María");
  assert.equal(new URL(url).search, ""); // never in the part a server sees
  assert.deepEqual(parseRecruiterLink(new URL(url).hash), { code: "ACME-AAAA-BBBB-CCCC", name: "Ana María" });
});

test("without a name the recruiter still gets one", () => {
  assert.equal(parseRecruiterLink("#code=ACME-1")?.name, "The recruiter");
});

test("other anchors are not a sign-in", () => {
  for (const h of ["", "#", "#shortlist", "#code=", "#name=Ana"]) assert.equal(parseRecruiterLink(h), null);
});
