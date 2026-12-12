"use client";

import { useSyncExternalStore } from "react";
import { ApiError, getMatches } from "@/lib/api";
import { getEditToken } from "@/lib/edit-token";

// Marks the profile this device created through "Connect your own agent". Such a profile starts as a shell
// with no card until the user's assistant sends it, so a 404 on its card means "still waiting", not "gone".
// Convenience storage, keyed by profile id: a stale value for another id is harmless.
const KEY = "agent-networking.agent-profile";
// The id of the agent profile whose card has been seen at least once (the assistant sent it).
const CARD_KEY = "agent-networking.agent-card-seen";
const listeners = new Set<() => void>();

export function markAgentProfile(id: string) {
  try {
    localStorage.setItem(KEY, id);
  } catch {
    // storage blocked
  }
  listeners.forEach((l) => l());
}

export function isAgentProfile(id: string): boolean {
  try {
    return localStorage.getItem(KEY) === id;
  } catch {
    return false;
  }
}

export function forgetAgentProfile(id: string) {
  try {
    if (localStorage.getItem(KEY) === id) localStorage.removeItem(KEY);
    if (localStorage.getItem(CARD_KEY) === id) localStorage.removeItem(CARD_KEY);
  } catch {
    // storage blocked
  }
  listeners.forEach((l) => l());
}

/** Call when the card of an agent profile arrives: from then on results and requests make sense. */
export function markAgentCardSeen(id: string) {
  try {
    if (localStorage.getItem(KEY) !== id || localStorage.getItem(CARD_KEY) === id) return;
    localStorage.setItem(CARD_KEY, id);
  } catch {
    return;
  }
  listeners.forEach((l) => l());
}

function subscribe(l: () => void) {
  listeners.add(l);
  window.addEventListener("storage", l);
  return () => {
    listeners.delete(l);
    window.removeEventListener("storage", l);
  };
}

/** True while `id` is an agent profile whose card has not arrived yet (false on the server). */
export function useAwaitingCard(id: string | null): boolean {
  return useSyncExternalStore(
    subscribe,
    () => {
      if (!id) return false;
      try {
        return localStorage.getItem(KEY) === id && localStorage.getItem(CARD_KEY) !== id;
      } catch {
        return false;
      }
    },
    () => false,
  );
}

/**
 * True when the server no longer knows this agent profile: the matches call answers 403 although this device
 * holds an edit token (the server gives 403, not 404, for unknown profiles). Anything else proves nothing.
 */
export async function serverLostProfile(id: string): Promise<boolean> {
  if (!getEditToken(id)) return false;
  try {
    await getMatches(id);
    return false;
  } catch (e) {
    return e instanceof ApiError && e.status === 403 && e.code === "not_owner";
  }
}
