"use client";

import Link from "next/link";
import { useEffect, useReducer, useState } from "react";
import { ApiError, getCard, streamRun, type Candidate, type MatchResult, type RunEvent, type Turn } from "@/lib/api";
import { forgetProfileId } from "@/lib/my-profile";
import { nameOf, useAttendees } from "@/lib/use-attendees";
import { Chip, Empty, ErrorBox, Loading } from "@/components/states";

interface Thread {
  candidate: Candidate;
  turns: Turn[];
  judging: boolean;
  result: MatchResult | null;
  error: string | null;
}

interface State {
  phase: "connecting" | "running" | "done" | "lost" | "missing";
  order: string[];
  threads: Record<string, Thread>;
  runErrors: string[]; // errors not tied to one candidate
  summary: { matches: number; errors: number } | null;
}

const initial: State = { phase: "connecting", order: [], threads: {}, runErrors: [], summary: null };

type Action = RunEvent | { type: "lost" } | { type: "missing" } | { type: "reset" };

function ensure(s: State, id: string): State {
  if (s.threads[id]) return s;
  const candidate = { person_id: id, prefilter_score: 0, why: "" };
  return { ...s, order: [...s.order, id], threads: { ...s.threads, [id]: { candidate, turns: [], judging: false, result: null, error: null } } };
}

function patch(s: State, id: string, p: Partial<Thread>): State {
  const t = ensure(s, id);
  return { ...t, threads: { ...t.threads, [id]: { ...t.threads[id], ...p } } };
}

function reducer(s: State, a: Action): State {
  switch (a.type) {
    case "reset":
      return initial;
    case "missing":
      return { ...s, phase: "missing" };
    case "lost":
      return s.phase === "done" ? s : { ...s, phase: "lost" };
    case "shortlist": {
      let next: State = { ...s, phase: "running" };
      for (const c of a.candidates) {
        next = ensure(next, c.person_id);
        next = patch(next, c.person_id, { candidate: c });
      }
      return next;
    }
    case "turn": {
      const t = ensure({ ...s, phase: "running" }, a.with);
      return patch(t, a.with, { turns: [...t.threads[a.with].turns, a.turn] });
    }
    case "verdict":
      return patch(s, a.with, { judging: true });
    case "result":
      return patch(s, a.with, { judging: false, result: a.result });
    case "error":
      if (a.with) return patch(s, a.with, { judging: false, error: `${a.stage} failed` });
      return { ...s, runErrors: [...s.runErrors, a.message] };
    case "done":
      return { ...s, phase: "done", summary: { matches: a.matches, errors: a.errors } };
  }
}

function status(t: Thread): { label: string; tone: "neutral" | "good" | "bad" | "busy" } {
  if (t.error) return { label: "Failed", tone: "bad" };
  if (t.result) return t.result.is_match ? { label: `Match, ${t.result.score}`, tone: "good" } : { label: `No match, ${t.result.score}`, tone: "bad" };
  if (t.judging) return { label: "Judging…", tone: "busy" };
  if (t.turns.length) return { label: "Talking…", tone: "busy" };
  return { label: "Waiting", tone: "neutral" };
}

export function RunView({ pid }: { pid: string }) {
  const [state, dispatch] = useReducer(reducer, initial);
  const [attempt, setAttempt] = useState(0);
  const { byId, refresh } = useAttendees();

  useEffect(() => {
    dispatch({ type: "reset" });
    let live = true;
    let close = () => {};
    // Check the profile first: a stream to an unknown profile only fails as a dropped connection.
    getCard(pid).then(
      () => {
        if (!live) return;
        close = streamRun(pid, {
          onEvent: (ev) => {
            dispatch(ev);
            // The shortlist may include people added during the run (Nova members): reload names.
            if (ev.type === "shortlist") refresh();
          },
          onConnectionError: () => dispatch({ type: "lost" }),
        });
      },
      (e) => {
        if (!live) return;
        if (e instanceof ApiError && e.status === 404) {
          forgetProfileId(pid);
          dispatch({ type: "missing" });
        } else dispatch({ type: "lost" });
      },
    );
    return () => {
      live = false;
      close();
    };
  }, [pid, attempt, refresh]);

  if (state.phase === "missing") return <MissingProfile />;

  const finished = state.order.filter((id) => state.threads[id].result || state.threads[id].error).length;

  return (
    <div className="space-y-5">
      <div className="space-y-1">
        <h1 className="text-2xl font-semibold tracking-tight">Your agent is meeting people</h1>
        <p className="text-sm text-zinc-600" aria-live="polite">
          {state.phase === "connecting" && "Picking the most promising people…"}
          {state.phase === "running" && `${state.order.length} conversations, ${finished} finished.`}
          {state.phase === "done" &&
            `Done. ${state.summary?.matches ?? 0} ${state.summary?.matches === 1 ? "match" : "matches"} out of ${state.order.length} conversations.`}
          {state.phase === "lost" && "The connection was lost."}
        </p>
      </div>

      {state.phase === "lost" && (
        <ErrorBox
          message="The live connection dropped before the run finished. Results so far may be incomplete."
          onRetry={() => setAttempt((n) => n + 1)}
        />
      )}
      {state.runErrors.map((m, i) => (
        <ErrorBox key={i} message={`Part of the run failed: ${m}.`} />
      ))}

      {state.phase === "done" && (
        <Link href={`/results/${pid}`} className="inline-block rounded-md bg-zinc-900 px-4 py-2.5 text-sm font-medium text-white hover:bg-zinc-700">
          See results
        </Link>
      )}

      {state.phase === "connecting" && <Loading label="Connecting…" />}
      {state.phase === "done" && state.order.length === 0 && <Empty>Your agent found nobody to talk to this time.</Empty>}

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {state.order.map((id) => {
          const t = state.threads[id];
          const st = status(t);
          return (
            <section key={id} className="flex flex-col rounded-md border border-zinc-200 bg-white">
              <header className="flex items-start justify-between gap-2 border-b border-zinc-200 px-3 py-2">
                <div className="min-w-0">
                  <p className="truncate font-medium">{nameOf(byId, id)}</p>
                  <p className="truncate text-xs text-zinc-500">{byId[id]?.headline}</p>
                </div>
                <Chip tone={st.tone}>{st.label}</Chip>
              </header>
              <ol className="flex-1 space-y-2 px-3 py-3 text-sm">
                {t.turns.length === 0 && !t.error && <li className="text-zinc-500">Waiting for the first message…</li>}
                {t.turns.map((turn, i) => {
                  const mine = turn.speaker === pid;
                  return (
                    <li key={i} className={`flex ${mine ? "justify-end" : "justify-start"}`}>
                      <div className={`max-w-[85%] rounded-md px-3 py-2 ${mine ? "bg-zinc-900 text-white" : "bg-zinc-100"}`}>
                        <p className={`text-xs ${mine ? "text-zinc-300" : "text-zinc-500"}`}>{mine ? "Your agent" : `${nameOf(byId, turn.speaker)}'s agent`}</p>
                        <p className="whitespace-pre-wrap">{turn.text}</p>
                      </div>
                    </li>
                  );
                })}
                {t.error && <li className="text-red-700">This conversation could not finish ({t.error}).</li>}
              </ol>
              {t.result && (
                <footer className="border-t border-zinc-200 px-3 py-2 text-sm">
                  {t.result.verdict.reasons.length > 0 && <p className="text-zinc-700">{t.result.verdict.reasons[0]}</p>}
                </footer>
              )}
            </section>
          );
        })}
      </div>
    </div>
  );
}

export function MissingProfile() {
  return (
    <div className="mx-auto max-w-xl space-y-4">
      <h1 className="text-2xl font-semibold tracking-tight">Profile not found</h1>
      <p className="text-sm text-zinc-600">This profile is no longer on the server. Join again to create a new agent.</p>
      <Link href="/join" className="inline-block rounded-md bg-zinc-900 px-4 py-2.5 text-sm font-medium text-white hover:bg-zinc-700">
        Join again
      </Link>
    </div>
  );
}
