"use client";

import { useSyncExternalStore } from "react";
import { forgetAgentProfile, isAgentProfile } from "@/lib/agent-profile";
import { forgetEditToken, saveEditToken } from "@/lib/edit-token";
import { forgetRun } from "@/lib/last-run";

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

/**
 * Drops the saved id if it is `id`: the server no longer knows that profile. A profile made with "Connect your
 * own agent" is kept (its card 404s until the assistant sends it) unless `force` says the server lost it.
 */
export function forgetProfileId(id: string, force = false) {
  if (!force && isAgentProfile(id)) return;
  try {
    if (localStorage.getItem(KEY) !== id) return;
    localStorage.removeItem(KEY);
    forgetEditToken(id);
  } catch {
    return;
  }
  listeners.forEach((l) => l());
}

/** Forgets the profile on this device (id, edit token, agent flags). Use after the server confirmed it is gone. */
export function removeProfileFromDevice(id: string) {
  forgetEditToken(id); // always: the token is worthless once the profile is gone
  forgetRun(id); // its last run went with it
  forgetProfileId(id, true);
  forgetAgentProfile(id);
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
