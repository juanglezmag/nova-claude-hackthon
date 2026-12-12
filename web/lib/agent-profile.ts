// Marks the profile this device created through "Connect your own agent". Such a profile starts as a shell
// with no card until the user's assistant sends it, so a 404 on its card means "still waiting", not "gone".
// Convenience storage, keyed by profile id: a stale value for another id is harmless.
const KEY = "agent-networking.agent-profile";

export function markAgentProfile(id: string) {
  try {
    localStorage.setItem(KEY, id);
  } catch {
    // storage blocked
  }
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
  } catch {
    // storage blocked
  }
}
