import type { Attendee } from "@/lib/api";

/** Stands grouped by company, in the order the organiser listed them. A stand with no company is its own. Company N
 * of this list is "Stand N" on the fair page, on its floor plan and in a meeting's place ("Stand N · Company"). */
export function byCompany(stands: Attendee[]): [string, Attendee[]][] {
  const groups = new Map<string, Attendee[]>();
  const ordered = [...stands].sort((a, b) => (a.stand_order ?? 1e9) - (b.stand_order ?? 1e9));
  for (const s of ordered) {
    const key = s.company?.trim().toLowerCase() || `id:${s.id}`; // as the server: case-blind company, else the stand itself
    groups.set(key, [...(groups.get(key) ?? []), s]);
  }
  return [...groups.values()].map((team) => [team[0].company?.trim() || team[0].name, team]);
}

/** 2 for "Stand 2 · Prosper" (or a plain "Stand 2"): a meeting at a company's stand. Null for any other place. */
export function standNumber(place?: string | null): number | null {
  const m = /^Stand (\d+)(?!\d)/.exec((place ?? "").trim());
  return m ? Number(m[1]) : null;
}
