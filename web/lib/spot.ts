// Pure helpers for the freed-spot page and the recruiter sign-in. No imports, so `npm test` runs them directly.

const TZ = "Europe/Madrid";
const dayLabel = (iso: string) => new Date(iso).toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long", timeZone: TZ });
const timeLabel = (iso: string) => new Date(iso).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", timeZone: TZ });

/** A basic check, like the server's: something@something.tld, no spaces, at most 120 characters. */
export function looksLikeEmail(s: string): boolean {
  const v = s.trim();
  return v.length <= 120 && /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v);
}

/** "14:32" style countdown to `until`, "0:00" once it passed. */
export function countdownText(until: string | number, now = Date.now()): string {
  const left = Math.max(0, Math.ceil((new Date(until).getTime() - now) / 1000));
  return `${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")}`;
}

/** One line for a slot: "Today, 12:30" for the day of `now`, else "Sunday 13 December, 12:30". Madrid time. */
export function slotLabel(iso: string, now = Date.now()): string {
  const day = (ms: number) => new Date(ms).toLocaleDateString("en-GB", { timeZone: TZ });
  const when = day(new Date(iso).getTime()) === day(now) ? "Today" : dayLabel(iso);
  return `${when}, ${timeLabel(iso)}`;
}

/** What an open offer page shows: the free slots to pick from, or "none" when no time is free (then there is nothing to book). */
export function offerChoice<T>(slots: T[]): { kind: "pick"; slots: T[] } | { kind: "none" } {
  return slots.length ? { kind: "pick", slots } : { kind: "none" };
}
