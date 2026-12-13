/**
 * A stock portrait for someone with no photo (the fair's simulated attendees have none): 30 women and 30 men from the
 * randomuser.me portrait library, served from /public/people, so nothing is fetched from outside during the demo.
 * The same name always gets the same photo; the first name picks women or men (a guess, fine for invented people).
 */
const WOMEN_NOT_A = new Set([
  "carmen", "isabel", "raquel", "pilar", "mercedes", "inés", "ines", "belén", "belen", "beatriz", "rocío", "rocio",
  "consuelo", "ruth", "esther", "irene", "maite", "itziar", "iratxe", "miriam", "lourdes", "dolores", "montserrat",
  "rosario", "leire", "abril", "sol", "marisol", "aiko", "yuki", "naomi", "ingrid", "chloé", "chloe", "zoe", "zoé",
  "nieves", "begoña", "begona", "elisabeth", "rachel", "sarah", "hannah", "ana", "noemí", "noemi", "amparo", "mar",
]);
const MEN_A = new Set(["luca", "borja", "joshua", "nikita", "kenta", "akira", "ezra"]);

export function isWoman(name: string): boolean {
  const first = name.trim().split(/\s+/)[0]?.toLowerCase() ?? "";
  if (WOMEN_NOT_A.has(first)) return true;
  if (MEN_A.has(first)) return false;
  return first.endsWith("a");
}

function hash(s: string): number {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
  return h >>> 0;
}

export const PHOTOS_PER_SET = 30;

/** null when the name is not a person's: empty, a company agent ("Karumi · Hiring") or a bare id ("H001"). */
export function photoFor(name: string): string | null {
  const t = name.trim();
  if (!t || t.includes("·") || /^[A-Z][a-z]?[0-9a-f]*\d[0-9a-f]*$/.test(t)) return null;
  const n = (hash(name.trim().toLowerCase()) % PHOTOS_PER_SET) + 1;
  return `/people/${isWoman(name) ? "w" : "m"}${String(n).padStart(2, "0")}.jpg`;
}
