"use client";

import { useSyncExternalStore } from "react";
import { forgetEditToken, saveEditToken } from "@/lib/edit-token";

// The profile id of this browser's attendee. Convenience only: the app works without it.
const KEY = "agent-networking.profile-id";
const listeners = new Set<() => void>();

export function saveProfileId(id: string, editToken?: string) {
  if (editToken) saveEditToken(id, editToken);
  try {
    localStorage.setItem(KEY, id);
  } catch {
    // storage blocked
  }
  listeners.forEach((l) => l());
}

/** Drops the saved id if it is `id`: the server no longer knows that profile. */
export function forgetProfileId(id: string) {
  try {
    if (localStorage.getItem(KEY) !== id) return;
    localStorage.removeItem(KEY);
    forgetEditToken(id);
  } catch {
    return;
  }
  listeners.forEach((l) => l());
}

function read(): string | null {
  try {
    return localStorage.getItem(KEY);
  } catch {
    return null;
  }
}

function subscribe(l: () => void) {
  listeners.add(l);
  window.addEventListener("storage", l); // other tabs
  return () => {
    listeners.delete(l);
    window.removeEventListener("storage", l);
  };
}

/** The saved profile id, or null on the server and when nothing is saved. */
export function useMyProfileId(): string | null {
  return useSyncExternalStore(subscribe, read, () => null);
}
