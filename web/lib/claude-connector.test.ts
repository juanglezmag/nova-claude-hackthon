import assert from "node:assert/strict";
import { test } from "node:test";
import { claudeAddConnectorUrl } from "./claude-connector.ts";

test("the claude.ai link carries the name and the encoded connector URL", () => {
  const u = new URL(claudeAddConnectorUrl("https://api.example.com/mcp/a/t0k?x=1&y=2"));
  assert.equal(u.origin + u.pathname, "https://claude.ai/customize/connectors");
  assert.equal(u.searchParams.get("modal"), "add-custom-connector");
  assert.equal(u.searchParams.get("connectorName"), "Beforehand");
  assert.equal(u.searchParams.get("connectorUrl"), "https://api.example.com/mcp/a/t0k?x=1&y=2");
});
