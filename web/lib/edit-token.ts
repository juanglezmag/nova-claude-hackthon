// The edit token POST /profiles returns once. It proves this device owns the profile, so it is
// kept next to the saved profile id and sent as X-Edit-Token. Convenience storage, never logged.
const KEY = "agent-networking.edit-token";

export function saveEditToken(profileId: string, token: string) {
  try {
    localStorage.setItem(KEY, JSON.stringify({ id: profileId, token }));
  } catch {
    // storage blocked
  }
}

/** The token for `profileId`, or undefined when this device did not create that profile. */
export function getEditToken(profileId: string): string | undefined {
  try {
    const saved = JSON.parse(localStorage.getItem(KEY) ?? "null");
    if (saved && saved.id === profileId && typeof saved.token === "string") return saved.token;
  } catch {
    // storage blocked or not JSON
  }
  return undefined;
}

/** The token this device holds, whichever profile it is for: enough for the server to tell who is asking. */
export function anyEditToken(): string | undefined {
  try {
    const saved = JSON.parse(localStorage.getItem(KEY) ?? "null");
    if (saved && typeof saved.token === "string") return saved.token;
  } catch {
    // storage blocked or not JSON
  }
  return undefined;
}

export function forgetEditToken(profileId: string) {
  try {
    if (getEditToken(profileId) !== undefined) localStorage.removeItem(KEY);
  } catch {
    // storage blocked
  }
}
