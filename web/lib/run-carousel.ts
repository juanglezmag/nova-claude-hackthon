import type { MatchResult, Turn } from "@/lib/api";

// Logic for the live run carousel: stages, copy and the circular focus. No React here, so it runs under `node --test`.

export type Stage = "waiting" | "talking" | "judging" | "match" | "nomatch" | "failed";

export interface ThreadLike {
  turns: Turn[];
  judging: boolean;
  result: MatchResult | null;
  error: string | null;
}

export function stageOf(t: ThreadLike): Stage {
  if (t.error) return "failed";
  if (t.result) return t.result.is_match ? "match" : "nomatch";
  if (t.judging) return "judging";
  if (t.turns.length) return "talking";
  return "waiting";
}

export const isFinished = (s: Stage) => s === "match" || s === "nomatch" || s === "failed";
export const isLive = (s: Stage) => s === "talking" || s === "judging";

export const firstName = (name: string) => name.trim().split(/\s+/)[0] || name;

/** Distance from the card in focus, going the short way round: left of the first is the last. */
export function circularOffset(i: number, focus: number, n: number): number {
  if (n <= 1) return 0;
  let r = (((i - focus) % n) + n) % n;
  if (r > n / 2) r -= n;
  if (n === 2) return r === 0 ? 0 : 1;
  return r;
}

/** Which neighbours to show beside the focus, so no card appears twice. */
export function visibleOffsets(n: number): number[] {
  if (n <= 1) return [];
  if (n === 2) return [1];
  return [-1, 1];
}

/** Agents take turns, so the next one to write is whoever did not speak last. */
export function nextSpeakerIsMe(turns: Turn[], me: string): boolean {
  return turns.length === 0 || turns[turns.length - 1].speaker !== me;
}

const sentence = (s?: string) => (s ? ` ${s.trim().replace(/\.+$/, "")}.` : "");

/** The status line under a card: a bold lead, then the rest. */
export function statusCopy(
  stage: Stage,
  o: { first: string; reason?: string; myTurnNext: boolean; connected?: boolean },
): { lead: string; rest: string } {
  if (o.connected === false && !isFinished(stage)) {
    return { lead: "Connection dropped.", rest: stage === "waiting" ? " This conversation had not started." : " This is what was said so far." };
  }
  switch (stage) {
    case "waiting":
      return { lead: "Up next.", rest: ` Your agent will talk to ${o.first}'s agent.` };
    case "talking":
      return o.myTurnNext ? { lead: "Your agent is writing", rest: "…" } : { lead: `${o.first}'s agent is replying`, rest: "…" };
    case "judging":
      return { lead: "Your agent is deciding", rest: "…" };
    case "match":
      return { lead: "Worth meeting.", rest: sentence(o.reason) };
    case "nomatch":
      return { lead: "Said no for you.", rest: sentence(o.reason) };
    case "failed":
      return { lead: "This conversation could not finish.", rest: "" };
  }
}

export const SHORT_STATE: Record<Stage, string> = {
  waiting: "Up next",
  talking: "Talking",
  judging: "Deciding",
  match: "Worth meeting",
  nomatch: "Said no",
  failed: "Failed",
};

export type StepState = "done" | "active" | "pending";

/** The three steps on top of the run: picking, talking, results. */
export function steps(o: { total: number; finished: number; live: number; matches: number; done: boolean }): { state: StepState; title: string; sub: string }[] {
  const picked = o.total > 0 || o.done;
  const started = o.total > 0 && (o.live > 0 || o.finished > 0 || o.done);
  const talking = o.done
    ? `${o.total} ${o.total === 1 ? "conversation" : "conversations"} finished.`
    : started
      ? `${o.finished} of ${o.total} finished${o.live ? ` · ${o.live} talking now` : ""}.`
      : "A short chat with each one, all at once.";
  return [
    {
      state: picked ? "done" : "active",
      title: o.total ? `Picked ${o.total} ${o.total === 1 ? "person" : "people"} for you` : "Picking people for you",
      sub: "From the people here, by what you said in the interview.",
    },
    { state: o.done ? "done" : picked ? "active" : "pending", title: "Your agent talks to their agents", sub: talking },
    {
      state: o.done ? "active" : "pending",
      title: "You see who's worth meeting",
      sub: o.done ? `${o.matches} worth meeting. You decide whether to meet.` : "With the reasons, and every word they said.",
    },
  ];
}

/** The narrator: the story of the conversation in focus, in one plain sentence. Counts live in the steps, not here. */
export function narratorCopy(stage: Stage, o: { first: string; reason?: string; myTurnNext: boolean }): string {
  const f = o.first;
  return {
    waiting: `${f} is next.`,
    talking: `Your agent and ${f}'s agent are talking: is it worth you two meeting?`,
    judging: `Your agent is deciding whether ${f} is worth your time.`,
    match: `${f} is worth meeting.${sentence(o.reason)}`,
    nomatch: `Not ${f} this time.${sentence(o.reason)}`,
    failed: `The conversation with ${f}'s agent could not finish.`,
  }[stage];
}

/** The line under the page title: what is happening and what the person has to do (nothing). */
export function runSummary(phase: string, o: { total: number; matches: number; busy?: boolean }): string {
  if (phase === "connecting") return "Your agent is choosing who to talk to, from what you said in the interview.";
  if (phase === "running") return "Your agent is talking to each person's agent to see who is worth your time. You don't have to do anything.";
  if (phase === "lost") return o.busy ? "Nothing has started yet." : "Results so far may be incomplete.";
  if (phase !== "done" || o.total === 0) return "";
  const talked = `Your agent talked to ${o.total} ${o.total === 1 ? "person" : "people"} for you`;
  const no = o.total - o.matches;
  if (o.matches === 0) return `${talked} and said no to ${o.total === 1 ? "them" : "all of them"}.`;
  if (no === 0) return `${talked}. ${o.total === 1 ? "They are" : "All of them are"} worth meeting.`;
  return `${talked} and said no to ${no} of them.`;
}

/** The narrator is there only while conversations are going: not while connecting, after a drop, or when done. */
export function narratorVisible(phase: string, stages: Stage[]): boolean {
  return phase === "running" && stages.some((s) => !isFinished(s));
}

/** Names under the faces: the first name, plus the surname initial when two people share it. */
export function faceNames(names: string[]): string[] {
  const firsts = names.map(firstName);
  return names.map((n, i) => {
    if (firsts.filter((f) => f === firsts[i]).length < 2) return firsts[i];
    const rest = n.trim().split(/\s+/).slice(1);
    return rest.length ? `${firsts[i]} ${rest[0][0].toUpperCase()}.` : firsts[i];
  });
}

/** A card wraps when it moves more than one place, e.g. from the left side to the right: it should jump, not slide across. */
export function wraps(prev: number | undefined, next: number): boolean {
  return prev !== undefined && Math.abs(next - prev) > 1;
}
