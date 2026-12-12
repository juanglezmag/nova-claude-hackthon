import type { MatchResult, RunSummary, Turn } from "@/lib/api";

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

/** Only a result is a decision. A failed Nova lookup is a run error, never a failed conversation. */
export function runOutcome(stages: Stage[], errors: number) {
  const matches = stages.filter((s) => s === "match").length;
  const finished = matches + stages.filter((s) => s === "nomatch").length;
  const failed = stages.filter((s) => s === "failed").length;
  return {
    total: stages.length,
    matches,
    finished,
    failed,
    live: stages.filter(isLive).length,
    failedRun: !finished && (failed > 0 || errors > 0),
  };
}

/** Pair-cache hits count once per conversation, even though both converse and judge are cached. */
export function runFacts(run: RunSummary): string {
  const ms = run.duration_ms;
  const duration = ms == null ? "Duration unavailable" : ms < 1000 ? `${ms} ms` : `${(ms / 1000).toFixed(1)} s`;
  const chats = run.stages?.converse;
  const fresh = chats ? Math.max(0, chats.calls - chats.errors - chats.cached) : 0;
  const source = chats?.models?.includes("fake") ? "simulated" : "new";
  const counts = chats
    ? `${fresh} ${source} ${fresh === 1 ? "chat" : "chats"} · ${chats.cached} from cache`
    : run.cached ? "Chats from cache" : run.conversations ? "Chat source unavailable" : "No completed chats";
  return `${duration} · ${counts} · ${run.errors} ${run.errors === 1 ? "error" : "errors"}`;
}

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
      return { lead: "Up next.", rest: ` A conversation with ${o.first}’s agent.` };
    case "talking":
      return { lead: o.myTurnNext ? "Your agent replies next" : `${o.first}’s agent replies next`, rest: "…" };
    case "judging":
      return { lead: "Checking the fit", rest: "…" };
    case "match":
      return { lead: "Worth meeting.", rest: sentence(o.reason) };
    case "nomatch":
      return { lead: "No match.", rest: sentence(o.reason) };
    case "failed":
      return { lead: "This conversation could not finish.", rest: "" };
  }
}

export const SHORT_STATE: Record<Stage, string> = {
  waiting: "Up next",
  talking: "Talking",
  judging: "Deciding",
  match: "Worth meeting",
  nomatch: "No match",
  failed: "Failed",
};

export type StepState = "done" | "active" | "pending";

/** The three steps on top of the run: picking, talking, results. */
export function steps(o: { total: number; finished: number; failed?: number; live: number; matches: number; done: boolean }): { state: StepState; title: string; sub: string }[] {
  const picked = o.total > 0 || o.done;
  const started = o.total > 0 && (o.live > 0 || o.finished > 0 || !!o.failed || o.done);
  const failed = o.failed ? ` · ${o.failed} failed` : "";
  const talking = o.done
    ? `${o.finished} ${o.finished === 1 ? "decision" : "decisions"}${failed}.`
    : started
      ? `${o.finished} of ${o.total} assessed${failed}${o.live ? ` · ${o.live} in progress` : ""}.`
      : "A short chat for each potential match.";
  return [
    {
      state: picked ? "done" : "active",
      title: o.total ? `Picked ${o.total} ${o.total === 1 ? "person" : "people"} for you` : "Picking people for you",
      sub: "From the stands and the people here, by what you told us.",
    },
    { state: o.done ? "done" : picked ? "active" : "pending", title: "Agent conversations", sub: talking },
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
    talking: `What would make a meeting with ${f} worthwhile?`,
    judging: `Your agent is deciding whether ${f} is worth your time.`,
    match: `${f} is worth meeting.${sentence(o.reason)}`,
    nomatch: `Not ${f} this time.${sentence(o.reason)}`,
    failed: `The conversation with ${f}'s agent could not finish.`,
  }[stage];
}

/** Describe only the decisions actually received. A service error can precede the shortlist. */
export function runSummary(phase: string, o: { total: number; matches: number; failed?: number; failedRun?: boolean; busy?: boolean }): string {
  if (phase === "connecting") return "Checking your profile and latest run…";
  if (phase === "running") return "Checking the shortlist. Saved conversations can be reused when the two cards are unchanged.";
  if (phase === "lost") return o.busy ? "Nothing has started yet." : "Results so far may be incomplete.";
  if (phase === "done" && o.failedRun) return "No decisions were saved this time. Try again to check for matches.";
  if (phase !== "done" || o.total === 0) return "";
  const assessed = o.total - (o.failed ?? 0);
  const no = assessed - o.matches;
  const decisions = `${assessed} of ${o.total} assessed. ${no === 0 ? "All assessed profiles matched." : `${no} ${no === 1 ? "wasn’t a match" : "weren’t matches"}.`}`;
  return o.failed ? `${decisions} ${o.failed} ${o.failed === 1 ? "check" : "checks"} failed before a decision.` : decisions;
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
