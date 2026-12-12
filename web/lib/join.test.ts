import assert from "node:assert/strict";
import { test } from "node:test";
import { candidateStats, connectorPath, requireProfileStorage, reviewPolicy } from "./join.ts";

test("signup checks browser storage without touching an existing key", () => {
  const original = Object.getOwnPropertyDescriptor(globalThis, "localStorage");
  const items = new Map([["agent-networking.edit-token", "keep"]]);
  const storage = {
    getItem: (key: string) => items.get(key),
    setItem: (key: string, value: string) => items.set(key, value),
    removeItem: (key: string) => items.delete(key),
  };
  try {
    Object.defineProperty(globalThis, "localStorage", { value: storage, configurable: true });
    requireProfileStorage();
    assert.deepEqual([...items], [["agent-networking.edit-token", "keep"]]);
    Object.defineProperty(globalThis, "localStorage", { get() { throw new Error("blocked"); }, configurable: true });
    assert.throws(requireProfileStorage, /manage and delete your profile/);
  } finally {
    if (original) Object.defineProperty(globalThis, "localStorage", original);
    else Reflect.deleteProperty(globalThis, "localStorage");
  }
});

test("candidate counts separate demo data, stands and external suggestions", () => {
  const stats = candidateStats([
    { source: "live" }, { source: "live", is_stand: true }, { source: "dataset" },
    { source: "simulated" }, { source: "nova" }, { source: "dataset", is_stand: true },
  ]);
  assert.deepEqual(stats, { live: 1, demo: 2, label: "1 candidate joined · 2 demo profiles" });
  assert.equal(candidateStats([]).label, "0 candidates joined");
});

test("the reviewed card can keep prior CV details only if every item stays public", () => {
  const visible = { item: { tier: "public" }, removed: false } as const;
  assert.deepEqual(reviewPolicy([visible]), { publicCount: 1, keepProfile: true });
  assert.deepEqual(reviewPolicy([]), { publicCount: 0, keepProfile: false });
  for (const tier of ["ask", "secret"] as const) {
    const restricted = { item: { tier }, removed: false };
    assert.deepEqual(reviewPolicy([visible, restricted]), { publicCount: 1, keepProfile: false });
    assert.deepEqual(reviewPolicy([restricted]), { publicCount: 0, keepProfile: false });
  }
  assert.equal(reviewPolicy([visible, { ...visible, removed: true }]).keepProfile, false);
});

test("both connectors stay in the event named in the invitation", () => {
  for (const kind of ["agent", "instinct"] as const) {
    assert.equal(connectorPath(kind), `/profiles/${kind}`);
    assert.equal(connectorPath(kind, "madrid-fair"), `/profiles/${kind}?event=madrid-fair`);
  }
});
