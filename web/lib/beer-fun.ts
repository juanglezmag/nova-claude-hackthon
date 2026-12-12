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

/** Keyword (lower case, no accents) to emoji. First match wins, so the specific words go first. */
const EMOJI: [string, string][] = [
  // English (the seeded attendees' public fields are in English since #337 BEER4)
  ["bagpipe", "🎶"], ["drum", "🥁"], ["ukulele", "🪕"], ["gospel", "🎤"], ["choir", "🎤"], ["theremin", "🎶"],
  ["vinyl", "💿"], ["jazz", "🎷"], ["podcast", "🎙️"], ["sourdough", "🍞"], ["bread", "🍞"], ["ramen", "🍜"],
  ["paella", "🥘"], ["croqueta", "🍤"], ["kombucha", "🫖"], ["cocktail", "🍹"], ["coffee", "☕"], ["tomato", "🍅"],
  ["garden", "🍅"], ["cact", "🌵"], ["bonsai", "🪴"], ["cat ", "🐈"], ["dog", "🐕"], ["octopus", "🐙"], ["fishing", "🎣"],
  ["chess", "♟️"], ["dungeon", "🐉"], ["role-playing", "🐉"], ["warhammer", "🖌️"], ["board game", "🎲"], ["mus ", "🃏"],
  ["jigsaw", "🧩"], ["puzzle", "🧩"], ["escape room", "🔐"], ["crossword", "✏️"], ["haiku", "📝"], ["improv", "🎭"],
  ["star wars", "🌌"], ["horror", "👻"], ["anime", "🎌"], ["japanese", "🎌"], ["formula 1", "🏎️"], ["keyboard", "⌨️"],
  ["ikea", "🛠️"], ["juggl", "🤹"], ["pottery", "🏺"], ["sews", "🧵"], ["photograph", "📷"], ["countries", "🌍"],
  ["camino", "🥾"], ["hike", "🥾"], ["aneto", "🏔️"], ["boulder", "🧗"], ["climbing", "🧗"], ["surf", "🏄"], ["kayak", "🛶"],
  ["freediv", "🤿"], ["volleyball", "🏐"], ["padel", "🎾"], ["triathlon", "🏊"], ["marathon", "🏃"], ["fun run", "🏃"],
  ["cycles", "🚲"], ["bike", "🚲"], ["roller", "🛼"], ["skate", "🛼"], ["yoga", "🧘"], ["salsa", "💃"], ["danc", "💃"],
  // Spanish
  ["boulder", "🧗"], ["escal", "🧗"], ["climb", "🧗"], ["aneto", "🏔️"], ["sierra", "🥾"], ["sender", "🥾"], ["hik", "🥾"],
  ["camino de santiago", "🥾"], ["surf", "🏄"], ["kayak", "🛶"], ["apnea", "🤿"], ["voley", "🏐"], ["padel", "🎾"],
  ["tenis", "🎾"], ["triatl", "🏊"], ["marat", "🏃"], ["corre", "🏃"], ["run", "🏃"], ["bici", "🚲"], ["patina", "🛼"],
  ["yoga", "🧘"], ["baila", "💃"], ["salsa", "💃"], ["coro", "🎤"], ["canta", "🎤"], ["bateria", "🥁"], ["drum", "🥁"],
  ["ukelele", "🪕"], ["gaita", "🎶"], ["theremin", "🎶"], ["vinilo", "💿"], ["jazz", "🎷"], ["podcast", "🎙️"],
  ["masa madre", "🍞"], ["pan ", "🍞"], ["ramen", "🍜"], ["paella", "🥘"], ["croqueta", "🍤"], ["kombucha", "🫖"],
  ["coctel", "🍹"], ["cafe", "☕"], ["cocina", "🍳"], ["huerto", "🍅"], ["cactus", "🌵"], ["bonsai", "🪴"],
  ["gata", "🐈"], ["gato", "🐈"], ["perro", "🐕"], ["pulpo", "🐙"], ["pesca", "🎣"], ["ajedrez", "♟️"], ["chess", "♟️"],
  ["dungeons", "🐉"], ["rol", "🐉"], ["warhammer", "🖌️"], ["juegos de mesa", "🎲"], ["mus", "🃏"], ["puzzle", "🧩"],
  ["escape room", "🔐"], ["crucigrama", "✏️"], ["haiku", "📝"], ["teatro", "🎭"], ["impro", "🎭"], ["star wars", "🌌"],
  ["terror", "👻"], ["pelicula", "🎬"], ["anime", "🎌"], ["japones", "🎌"], ["formula 1", "🏎️"], ["teclado", "⌨️"],
  ["ikea", "🛠️"], ["malabar", "🤹"], ["ceramica", "🏺"], ["cose", "🧵"], ["fotograf", "📷"], ["pais", "🌍"],
  ["viaj", "✈️"], ["travel", "✈️"],
];

const plain = (s: string) => s.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "");

/** The emoji of a hobby, or 🎯 when no keyword matches. */
export function hobbyEmoji(hobby: string): string {
  const t = ` ${plain(hobby)} `;
  return EMOJI.find(([k]) => t.includes(k))?.[1] ?? "🎯";
}

/** Distinct emoji of a person's hobbies, for the big visual (🍻 when they have none). */
export function emojiOf(hobbies: string[]): string[] {
  const out = [...new Set(hobbies.map(hobbyEmoji))];
  return out.length ? out.slice(0, 4) : ["🍻"];
}

/** Two letters for the big monogram. */
export function initialsOf(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  return ((parts[0]?.[0] ?? "") + (parts.length > 1 ? parts[parts.length - 1][0] : "")).toUpperCase() || "?";
}

/** How far a drag must go to count as a swipe, and how much the card tilts. */
export const SWIPE_AT = 110;
export function tiltOf(dx: number): number {
  return Math.max(-18, Math.min(18, dx / 14));
}
export function swipeOf(dx: number): "cheers" | "pass" | null {
  return dx >= SWIPE_AT ? "cheers" : dx <= -SWIPE_AT ? "pass" : null;
}

/** Passes stay on this device only: nobody is told, and the card can come back with undo (#352). */
export function passKey(pid: string): string {
  return `beer.passed.${pid}`;
}
export function readPassed(raw: string | null): string[] {
  try {
    const v = JSON.parse(raw ?? "[]");
    return Array.isArray(v) ? v.filter((x) => typeof x === "string") : [];
  } catch {
    return [];
  }
}
