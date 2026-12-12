/**
 * The brief's first question and who to ask it (#287, #288).
 * Since #296 Part 3 sends the bare question; results saved before still carry "X could ask Y: …", stripped here.
 */

/** A name fit for "Ask <name> first": none for the placeholder or a raw profile id, so the copy falls back. */
export function askName(name: string | undefined | null): string {
  const n = (name ?? "").trim();
  if (!n || n === "Attendee" || (/^[A-Z]?[0-9a-f]{6,}$/i.test(n) && /\d/.test(n))) return ""; // an id has digits
  return n;
}

/** "Ask Ana first" or, without a usable name, "Ask first". */
export function askLabel(name: string | undefined | null): string {
  const n = askName(name);
  return n ? `Ask ${n} first` : "Ask first";
}

const OLD_PREFIX = /^[^:?]{1,120}?\b(could ask|podría preguntar a|podria preguntar a)\b[^:?]{0,120}:\s*/i;

/** The question alone: an old "X could ask Y:" prefix removed, surrounding quotes trimmed. */
export function bareQuestion(q: string | undefined | null): string {
  return (q ?? "").replace(OLD_PREFIX, "").trim().replace(/^["“]|["”]$/g, "").trim();
}

/** Matches worth meeting, best score first, without touching the input; `top` of them unless `all`. */
export function topMatches<T extends { is_match: boolean; score: number; verdict?: { value_for_a: number; value_for_b: number } }>(list: readonly T[], top: number, all: boolean): { shown: T[]; total: number } {
  // Score first; on a tie, the match that is better for the weaker side (good for both) leads.
  const yes = list.filter((m) => m.is_match).sort((a, b) => b.score - a.score || mutual(b) - mutual(a));
  return { shown: all ? yes : yes.slice(0, top), total: yes.length };
}

/** How the meters name the other side: a company agent by its company ("Karumi · Engineering" -> "Karumi"), a person
 * by the first word of their name; an id or a placeholder gives "them". */
export function shortName(name: string | undefined | null): string {
  const n = askName(name);
  if (!n) return "them";
  if (n.includes("·")) return n.split("·")[0].trim() || "them";
  return n.split(/\s+/)[0];
}

type Ranked = { conversation_id: string; score: number; verdict?: { value_for_a: number; value_for_b: number } };

/** The least of the two sides' values: what makes a match mutual. */
function mutual(m: { verdict?: { value_for_a: number; value_for_b: number } }): number {
  return m.verdict ? Math.min(m.verdict.value_for_a, m.verdict.value_for_b) : 0;
}

/** The one match worth a "Best fit" badge. `sorted` comes from topMatches (score, high first). The first wins when it
 * beats the second on score, or ties on score and is better for the weaker side (the thesis: good for both). A full
 * tie, or one match alone, crowns nobody. */
export function bestFitId<T extends Ranked>(sorted: readonly T[]): string | null {
  if (sorted.length < 2) return null;
  const [a, b] = sorted;
  const ahead = a.score > b.score || (a.score === b.score && mutual(a) > mutual(b));
  return ahead ? a.conversation_id : null;
}

/** A 0..5 value from the judge, clamped and rounded for a five-dot meter; null when there is no number to show. */
export function valueDots(v: number | undefined): number | null {
  return typeof v === "number" && Number.isFinite(v) ? Math.max(0, Math.min(5, Math.round(v))) : null;
}
