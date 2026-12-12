// The 🍺 tab (#337): the data shape fixed in the issue and pure helpers. Type-only imports, so `npm test` runs it.
import type { Intro, Meeting } from "@/lib/api";

export type HighlightKind = "funny" | "common" | "curious";

export interface Highlight {
  kind: HighlightKind;
  text: string; // <= 120 chars, from the conversation and public card fields only
}

export type CheersState = "none" | "sent" | "received" | "accepted" | "declined";

export interface BeerCard {
  conversation_id: string;
  person_id: string; // the other person
  display_name: string;
  headline: string;
  matched: boolean;
  highlights: Highlight[];
  cheers: CheersState;
  meeting: Meeting | null; // at the bar, once both said yes
  intro_id?: string | null;
  interests?: string[]; // BEER5 (#352): the other person's public hobbies, chips on the card
}

/** The bar is after the professional day: beers never share the agenda with company meetings (captain's rule). */
export const BAR_PLACE = "Bar after the event";

/** Demo only. BEER2 checks both participants' live calendars in production. */
export function freeBarSlot(candidates: string[], busy: string[]): string | null {
  return candidates.find(at => busy.every(other => Math.abs(Date.parse(at) - Date.parse(other)) >= 30 * 60_000)) ?? null;
}

const ORDER: Record<HighlightKind, number> = { funny: 0, common: 1, curious: 2 };

/** Highlights in a fixed order (funny, in common, curious) so every card reads the same way; empty text dropped. */
export function orderHighlights(list: Highlight[] | null | undefined): Highlight[] {
  return (list ?? [])
    .filter((h) => h && typeof h.text === "string" && h.text.trim() && h.kind in ORDER)
    .map((h, i) => ({ h, i }))
    .sort((a, b) => ORDER[a.h.kind] - ORDER[b.h.kind] || a.i - b.i)
    .map(({ h }) => h);
}

export function firstName(name: string): string {
  return name.trim().split(/\s+/)[0] || name;
}

/** A beer is an intro of kind "beer" (BEER2); older intros have no kind and are professional. */
export function isBeer(i: Pick<Intro, "kind">): boolean {
  return i.kind === "beer";
}

/** Meetings split by the captain's rule: professional ones in the agenda, beers apart "After the event". */
export function splitBeers<T extends Pick<Intro, "kind">>(list: T[]): { work: T[]; beers: T[] } {
  return { work: list.filter((i) => !isBeer(i)), beers: list.filter(isBeer) };
}

const timeOf = (iso: string) => new Date(iso).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", timeZone: "Europe/Madrid" });

/** "Bar after the event · 20:30": where and when the beer is, Madrid time. */
export function barLine(m: Pick<Meeting, "at" | "place">): string {
  return `${m.place || BAR_PLACE} · ${timeOf(m.at)}`;
}

/** Beers by time, earliest first; ones without a time yet go last. */
export function byTime<T extends { meeting?: Pick<Meeting, "at"> | null }>(list: T[]): T[] {
  const t = (x: T) => (x.meeting ? new Date(x.meeting.at).getTime() : Infinity);
  return [...list].sort((a, b) => t(a) - t(b));
}
