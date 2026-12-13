// The demo stand: a pure, local engine with invented candidates. It imports nothing and makes no API call, so a typed
// company or person name can never reach real data. Time is passed in; nothing here reads the clock.

export const DEMO_ROLE = "AI engineer who can test agents, in Madrid";
export const SLOT_COUNT = 5;
export const SLOT_MINUTES = 15;
export const GOOD_FIT = 70; // a score at or above this counts as a good fit

export interface DemoCandidate {
  id: string;
  name: string; // invented
  headline: string;
  score: number; // 0-100
  why: string[];
  check: string;
  ask: string;
}

export const DEMO_CANDIDATES: readonly DemoCandidate[] = [
  { id: "c1", name: "Marisol Quintero", headline: "Builds test suites for AI agents", score: 94, why: ["Wrote automatic checks for an agent that books calendars", "Has shipped agents to real users", "Lives in Madrid"], check: "Mostly worked in small teams. Ask how she works in a bigger one.", ask: "How do you know when an agent has got worse after a change?" },
  { id: "c2", name: "Teodoro Valls", headline: "Backend engineer moving into agents", score: 88, why: ["Strong Python and API design", "Built a small tool-using agent last year"], check: "Agent testing is new for him. Ask what he has tried.", ask: "What was the hardest bug your agent ever had?" },
  { id: "c3", name: "Noelia Aranda", headline: "Evaluation and quality for language models", score: 85, why: ["Designed scoring sets for model answers", "Writes clear reports", "Open to work in Madrid"], check: "Less hands-on with production code.", ask: "Show me how you would test a booking agent in one hour." },
  { id: "c4", name: "Ilario Benedetti", headline: "Full-stack engineer, likes agents", score: 79, why: ["Built a chat assistant with tools", "Quick to prototype"], check: "No tests on his projects yet.", ask: "What would you test first in your assistant?" },
  { id: "c5", name: "Zuri Okonkwo-Reyes", headline: "Data engineer, now testing pipelines and agents", score: 74, why: ["Careful with data quality", "Has run checks on every release"], check: "Has not worked with live agents.", ask: "Which check from data work would you reuse on an agent?" },
  { id: "c6", name: "Bastian Lorca", headline: "Machine learning engineer, research background", score: 68, why: ["Solid with models and measurement", "Published a small study on agent errors"], check: "May prefer research to product work.", ask: "What would make you pick product work over research?" },
  { id: "c7", name: "Perla Duarte", headline: "Software tester learning to code agents", score: 63, why: ["Years of careful manual and automatic testing", "Curious and organised"], check: "Little experience building agents.", ask: "What is the best bug you ever found?" },
  { id: "c8", name: "Lucho Ferrante", headline: "Mobile developer exploring AI", score: 52, why: ["Ships polished apps", "Has played with agent tools"], check: "Role is mostly backend. Is that what he wants?", ask: "What draws you from apps to agents?" },
  { id: "c9", name: "Anselma Roig", headline: "Student, final year in computer science", score: 47, why: ["Thesis on language model tools", "Learns fast"], check: "No work experience yet.", ask: "Tell me about your thesis in two minutes." },
  { id: "c10", name: "Gaspar Mena", headline: "Designer who codes prototypes", score: 38, why: ["Good eye for how people talk to agents"], check: "Not an engineer by training.", ask: "What would you change in how our agent talks?" },
];

export type DemoStatus = "new" | "booked" | "waitlist" | "declined" | "cancelled";

export interface DemoState {
  company: string;
  recruiter: string;
  slots: { minutes: number; id: string | null }[]; // minutes after midnight
  status: Record<string, DemoStatus>;
  order: string[]; // waitlist arrival order, only used to break score ties
}

export type DemoEvent =
  | { kind: "booked"; id: string; at: string }
  | { kind: "waitlisted"; id: string; place: number }
  | { kind: "declined"; id: string }
  | { kind: "undone"; id: string }
  | { kind: "cancelled"; id: string; promoted: string | null; at: string }
  | { kind: "none" };

export const demoTime = (minutes: number): string => `${String(Math.floor(minutes / 60) % 24).padStart(2, "0")}:${String(minutes % 60).padStart(2, "0")}`;

const byId = (id: string) => DEMO_CANDIDATES.find((c) => c.id === id);
const score = (id: string) => byId(id)?.score ?? 0;

/** A fresh stand. The first slot is the next quarter hour after `now` (local time). */
export function startDemo(company: string, recruiter: string, now: Date): DemoState {
  const first = (Math.floor((now.getHours() * 60 + now.getMinutes()) / SLOT_MINUTES) + 1) * SLOT_MINUTES;
  return {
    company: company.trim().slice(0, 60) || "Your company",
    recruiter: recruiter.trim().slice(0, 40) || "You",
    slots: Array.from({ length: SLOT_COUNT }, (_, n) => ({ minutes: first + n * SLOT_MINUTES, id: null })),
    status: Object.fromEntries(DEMO_CANDIDATES.map((c) => [c.id, "new" as DemoStatus])),
    order: [],
  };
}

const NONE = (s: DemoState): { state: DemoState; event: DemoEvent } => ({ state: s, event: { kind: "none" } });

/** Accept: the next free slot, or the waitlist when every slot is taken. Only a person you have not answered yet. */
export function accept(s: DemoState, id: string): { state: DemoState; event: DemoEvent } {
  const cur = s.status[id];
  if (cur !== "new") return NONE(s);
  const free = s.slots.findIndex((x) => x.id === null);
  if (free === -1) {
    const next = { ...s, status: { ...s.status, [id]: "waitlist" as const }, order: [...s.order, id] };
    return { state: next, event: { kind: "waitlisted", id, place: waitlist(next).indexOf(id) + 1 } };
  }
  const slots = s.slots.map((x, n) => (n === free ? { ...x, id } : x));
  return { state: { ...s, slots, status: { ...s.status, [id]: "booked" } }, event: { kind: "booked", id, at: demoTime(s.slots[free].minutes) } };
}

/** Decline someone new or on the waitlist. Undo with `undo`. */
export function decline(s: DemoState, id: string): { state: DemoState; event: DemoEvent } {
  const cur = s.status[id];
  if (cur !== "new" && cur !== "waitlist") return NONE(s);
  return { state: { ...s, status: { ...s.status, [id]: "declined" }, order: s.order.filter((x) => x !== id) }, event: { kind: "declined", id } };
}

/** Back from "Not this time" to the shortlist. */
export function undo(s: DemoState, id: string): { state: DemoState; event: DemoEvent } {
  const cur = s.status[id];
  if (cur !== "declined" && cur !== "cancelled") return NONE(s);
  return { state: { ...s, status: { ...s.status, [id]: "new" } }, event: { kind: "undone", id } };
}

/** Cancel a meeting. Its slot goes to the best person on the waitlist (the only automatic move; the screen says so). */
export function cancel(s: DemoState, id: string): { state: DemoState; event: DemoEvent } {
  const at = s.slots.find((x) => x.id === id);
  if (!at || s.status[id] !== "booked") return NONE(s);
  const promoted = waitlist(s)[0] ?? null;
  const slots = s.slots.map((x) => (x === at ? { ...x, id: promoted } : x));
  const status = { ...s.status, [id]: "cancelled" as const, ...(promoted ? { [promoted]: "booked" as const } : {}) };
  return { state: { ...s, slots, status, order: s.order.filter((x) => x !== promoted) }, event: { kind: "cancelled", id, promoted, at: demoTime(at.minutes) } };
}

const ofStatus = (s: DemoState, st: DemoStatus) => DEMO_CANDIDATES.filter((c) => s.status[c.id] === st);

/** New candidates, best first. */
export const shortlist = (s: DemoState): DemoCandidate[] => ofStatus(s, "new").sort((a, b) => b.score - a.score || a.id.localeCompare(b.id, "en", { numeric: true }));

/** Waitlist ids in score order; the same score keeps the order they were accepted in. */
export const waitlist = (s: DemoState): string[] =>
  s.order.filter((id) => s.status[id] === "waitlist").sort((a, b) => score(b) - score(a) || s.order.indexOf(a) - s.order.indexOf(b));

/** Slots in time order, with who holds them. */
export const schedule = (s: DemoState) => s.slots.map((x) => ({ minutes: x.minutes, time: demoTime(x.minutes), candidate: x.id ? (byId(x.id) ?? null) : null }));

export const notThisTime = (s: DemoState): DemoCandidate[] => DEMO_CANDIDATES.filter((c) => s.status[c.id] === "declined" || s.status[c.id] === "cancelled");

/** The slot time of a booked candidate, "" for anyone else. */
export const meetingTime = (s: DemoState, id: string): string => {
  const x = s.slots.find((y) => y.id === id);
  return x ? demoTime(x.minutes) : "";
};

/** Every number on the stats row comes from the lists above. */
export function stats(s: DemoState) {
  return {
    talked: DEMO_CANDIDATES.length,
    goodFits: DEMO_CANDIDATES.filter((c) => c.score >= GOOD_FIT).length,
    meetings: s.slots.filter((x) => x.id).length,
    waiting: waitlist(s).length,
  };
}

/** Turns an event into one short sentence for the screen and screen readers. */
export function eventText(e: DemoEvent): string {
  const name = (id: string) => byId(id)?.name ?? "";
  switch (e.kind) {
    case "booked": return `${name(e.id)} accepted. Meeting at ${e.at}.`;
    case "waitlisted": return `All slots are taken. ${name(e.id)} is number ${e.place} on the waitlist.`;
    case "declined": return `${name(e.id)} moved to Not this time.`;
    case "undone": return `${name(e.id)} is back on the shortlist.`;
    case "cancelled": return e.promoted ? `Meeting cancelled. ${name(e.promoted)} moved from the waitlist to ${e.at}.` : `Meeting cancelled. The ${e.at} slot is free.`;
    default: return "";
  }
}

// ---- Storage (sessionStorage; memory when it is blocked). Its own key: never the real recruiter session's. ----

export const DEMO_KEY = "beforehand.recruiter-demo";

export function saveDemo(s: DemoState | null): void {
  try {
    if (s) sessionStorage.setItem(DEMO_KEY, JSON.stringify(s));
    else sessionStorage.removeItem(DEMO_KEY);
  } catch {
    // storage blocked: the caller keeps it in memory
  }
}

export function loadDemo(): DemoState | null {
  try {
    const s = JSON.parse(sessionStorage.getItem(DEMO_KEY) ?? "null");
    return s && Array.isArray(s.slots) && s.status && typeof s.company === "string" && Array.isArray(s.order) ? (s as DemoState) : null;
  } catch {
    return null;
  }
}
