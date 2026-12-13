// Holds the demo stand of this tab: sessionStorage when it works, memory when it is blocked. Never touches the real
// recruiter session and never calls the API.

import { useSyncExternalStore } from "react";
import { loadDemo, saveDemo, type DemoState } from "@/lib/recruiter-demo";

const listeners = new Set<() => void>();
let current: DemoState | null | undefined; // undefined: not read yet

function snapshot(): DemoState | null {
  if (current === undefined) current = loadDemo();
  return current;
}

/** Replaces the demo stand (null leaves the demo). */
export function setDemo(next: DemoState | null) {
  current = next;
  saveDemo(next);
  listeners.forEach((l) => l());
}

function subscribe(l: () => void) {
  listeners.add(l);
  return () => {
    listeners.delete(l);
  };
}

/** The demo stand: null when there is none, undefined on the server and the first render. */
export function useDemo(): DemoState | null | undefined {
  return useSyncExternalStore(subscribe, snapshot, () => undefined);
}
