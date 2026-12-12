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
      return o.myTurnNext
        ? { lead: "Your agent is writing", rest: ` to ${o.first}'s agent.` }
        : { lead: `${o.first}'s agent is answering`, rest: ` for ${o.first}.` };
    case "judging":
      return { lead: "Your agent is deciding", rest: " from the whole conversation." };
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
      : "One by one, a minute each.";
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

/** One plain sentence about the conversation in focus, and a count of the rest. */
export function narratorCopy(
  stage: Stage,
  o: { first: string; reason?: string; myTurnNext: boolean; finished: number; total: number; othersLive: number },
): { say: string; sub: string } {
  const f = o.first;
  const say = {
    waiting: `${f} is up next. Your agent will talk to ${f}'s agent.`,
    talking: o.myTurnNext ? `Your agent is writing to ${f}'s agent.` : `${f}'s agent is answering for ${f}.`,
    judging: `Your agent is reading its conversation with ${f}'s agent to decide.`,
    match: `Worth meeting: ${f}.${sentence(o.reason)}`,
    nomatch: `Your agent said no to ${f} for you.${sentence(o.reason)}`,
    failed: `The conversation with ${f}'s agent could not finish.`,
  }[stage];
  const sub = `${o.finished} of ${o.total} finished${o.othersLive ? ` · ${o.othersLive} more talking now` : ""}.`;
  return { say, sub };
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
