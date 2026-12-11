"use client";

import { useSyncExternalStore } from "react";

// The profile id of this browser's attendee. Convenience only: the app works without it.
const KEY = "agent-networking.profile-id";

export function saveProfileId(id: string) {
  try {
    localStorage.setItem(KEY, id);
  } catch {
    // storage blocked
  }
}

function read(): string | null {
  try {
    return localStorage.getItem(KEY);
  } catch {
    return null;
  }
}

const noop = () => () => {};

/** The saved profile id, or null on the server and when nothing is saved. */
export function useMyProfileId(): string | null {
  return useSyncExternalStore(noop, read, () => null);
}
