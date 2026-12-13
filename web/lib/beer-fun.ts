// BEER5 (#352): the 🍺 tab as a swipe deck. Pure helpers (no React, no DOM), so `npm test` runs them.

/** Bold gradients for the top of a card: one per person, picked from their id, so a face always keeps its colour. */
export const GRADIENTS: [string, string][] = [
  ["#1f3bff", "#8c9bff"], // cobalt
  ["#ff5f6d", "#ffc371"], // sunset
  ["#11998e", "#38ef7d"], // mint
  ["#7f00ff", "#e100ff"], // violet
  ["#f7971e", "#ffd200"], // beer
  ["#0b0d12", "#1f3bff"], // ink to cobalt
  ["#ee0979", "#ff6a00"], // fire
  ["#00b4db", "#0083b0"], // sea
];

export function hashOf(id: string): number {
  let h = 2166136261;
  for (let i = 0; i < id.length; i++) {
    h ^= id.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

export function gradientFor(id: string): [string, string] {
  return GRADIENTS[hashOf(id) % GRADIENTS.length];
}

/** Text without emoji (pictographs, flags, keycaps, joiners, variation selectors), spaces tidied. The agents'
 * highlights and hobbies are model-written, and the Afterwork shows no emoji. */
export function noEmoji(text: string): string {
  return text
    .replace(/[\p{Extended_Pictographic}\p{Regional_Indicator}\u{FE0F}\u{200D}\u{20E3}\u{1F3FB}-\u{1F3FF}]/gu, "")
    .replace(/\s{2,}/g, " ")
    .trim();
}

/** Two letters for the big monogram. */
export function initialsOf(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  return ((parts[0]?.[0] ?? "") + (parts.length > 1 ? parts[parts.length - 1][0] : "")).toUpperCase() || "?";
}
