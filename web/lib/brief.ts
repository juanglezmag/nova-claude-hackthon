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
export function topMatches<T extends { is_match: boolean; score: number }>(list: readonly T[], top: number, all: boolean): { shown: T[]; total: number } {
  const yes = list.filter((m) => m.is_match).sort((a, b) => b.score - a.score);
  return { shown: all ? yes : yes.slice(0, top), total: yes.length };
}
