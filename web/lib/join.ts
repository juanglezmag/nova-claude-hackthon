import type { Attendee, Tier } from "./api";

/** The owner key is returned once. Detect blocked storage before publishing an unmanageable profile. */
export function requireProfileStorage() {
  const key = "agent-networking.storage-check";
  try {
    localStorage.setItem(key, "ok");
    const saved = localStorage.getItem(key) === "ok";
    localStorage.removeItem(key);
    if (saved) return;
  } catch {
    // Both access to localStorage and writes can be disabled by the browser.
  }
  throw new Error("Allow this site to save data in your browser and try again. It needs to save the key you use to manage and delete your profile.");
}

/** Stand agents and fixture profiles are not candidate registrations. */
export function candidateStats(candidates: Pick<Attendee, "source" | "is_stand">[]) {
  const live = candidates.filter((a) => !a.is_stand && a.source === "live").length;
  const demo = candidates.filter((a) => !a.is_stand && (a.source === "dataset" || a.source === "simulated")).length;
  return {
    live,
    demo,
    label: [
      `${live} ${live === 1 ? "candidate" : "candidates"} joined`,
      ...(demo ? [`${demo} demo ${demo === 1 ? "profile" : "profiles"}`] : []),
    ].join(" · "),
  };
}

/** When the user restricts or removes an item the old CV might repeat it. Fail closed. */
export function reviewPolicy(rows: { item: { tier: Tier }; removed: boolean }[]) {
  const publicCount = rows.filter((row) => !row.removed && row.item.tier === "public").length;
  return { publicCount, keepProfile: rows.length > 0 && publicCount === rows.length };
}

/** Preserve the event from a fair QR even for an anonymous connector shell. */
export function connectorPath(kind: "agent" | "instinct", event?: string) {
  return `/profiles/${kind}${event ? `?event=${encodeURIComponent(event)}` : ""}`;
}
