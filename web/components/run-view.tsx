"use client";

import { useEffect, useReducer, useRef, useState } from "react";
import {
  ApiError,
  getCard,
  getProfileStatus,
  getRun,
  startRun,
  streamRun,
  type Candidate,
  type MatchResult,
  type OutsideItem,
  type RunEvent,
  type Turn,
} from "@/lib/api";
import { isAgentProfile, markAgentCardSeen } from "@/lib/agent-profile";
import { forgetProfileId } from "@/lib/my-profile";
import { nameOf, useAttendees } from "@/lib/use-attendees";
import { Chip, Empty, ErrorBox } from "@/components/states";
import { Avatar, Button, ButtonLink, PageTitle, SectionTitle } from "@/components/ui";

interface Thread {
  candidate: Candidate;
  turns: Turn[];
  judging: boolean;
  result: MatchResult | null;
  error: string | null;
}

interface State {
  phase: "connecting" | "running" | "done" | "lost" | "missing" | "shell";
  order: string[];
  threads: Record<string, Thread>;
  runErrors: string[]; // errors not tied to one candidate
  outside: OutsideItem[]; // real Nova members, no agent
  summary: { matches: number; errors: number } | null;
  busy: boolean; // the server had no room for another run
}

const initial: State = {
  phase: "connecting",
  order: [],
  threads: {},
  outside: [],
  runErrors: [],
  summary: null,
  busy: false,
};

type Action =
  RunEvent | { type: "lost" } | { type: "missing" } | { type: "shell" } | { type: "reset" } | { type: "reconnect" } | { type: "busy" };

function ensure(s: State, id: string): State {
  if (s.threads[id]) return s;
  const candidate = { person_id: id, prefilter_score: 0 };
  return {
    ...s,
    order: [...s.order, id],
    threads: {
      ...s.threads,
      [id]: { candidate, turns: [], judging: false, result: null, error: null },
    },
  };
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
    case "shell":
      return { ...s, phase: "shell" };
    case "busy":
      return { ...s, phase: "lost", busy: true };
    case "reconnect":
      return s.phase === "lost" ? { ...s, busy: false, phase: s.order.length ? "running" : "connecting" } : s;
    case "lost":
      return s.phase === "done" ? s : { ...s, phase: "lost" };
    case "shortlist": {
      let next: State = { ...s, phase: "running", outside: a.outside.length ? a.outside : s.outside };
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
      if (a.with)
        return patch(s, a.with, { judging: false, error: `${a.stage} failed` });
      return { ...s, runErrors: [...s.runErrors, a.message] };
    case "done":
      return {
        ...s,
        phase: "done",
        summary: { matches: a.matches, errors: a.errors },
      };
  }
}

type Stage = "waiting" | "talking" | "judging" | "match" | "nomatch" | "failed";

function stageOf(t: Thread): Stage {
  if (t.error) return "failed";
  if (t.result) return t.result.is_match ? "match" : "nomatch";
  if (t.judging) return "judging";
  if (t.turns.length) return "talking";
  return "waiting";
}

const STAGE_CHIP: Record<
  Stage,
  { label: string; tone: "neutral" | "good" | "busy" | "muted" }
> = {
  waiting: { label: "Waiting", tone: "muted" },
  talking: { label: "Talking", tone: "busy" },
  judging: { label: "Deciding", tone: "busy" },
  match: { label: "Worth meeting", tone: "good" },
  nomatch: { label: "Said no for you", tone: "muted" },
  failed: { label: "Failed", tone: "muted" },
};

const SEGMENT: Record<Stage, string> = {
  waiting: "bg-neutral-100",
  talking: "bg-neutral-300 animate-pulse",
  judging: "bg-neutral-300 animate-pulse",
  match: "bg-cobalt",
  nomatch: "bg-ink",
  failed: "bg-red-400",
};

/**
 * The run this visit follows: the profile's latest run (in flight or finished, replayed from its first event), or a new
 * one when it has none. `fresh` always starts a new one. Without the owner's key the status is not readable: start or
 * join one, as before.
 */
async function pickRun(pid: string, fresh: boolean): Promise<string> {
  if (!fresh) {
    const latest = await getProfileStatus(pid).then((s) => s.runId, () => null);
    if (latest) return latest;
  }
  return startRun(pid);
}

/**
 * Follows a profile's run live. It never starts a second run behind the user's back: a run the server started by itself
 * (an assistant sent the profile) is shown from its first event. `fresh` (or "Start again") starts a new one.
 * `embedded` renders it inside another page (a section heading instead of the page title).
 */
export function RunView({ pid, fresh = false, embedded = false }: { pid: string; fresh?: boolean; embedded?: boolean }) {
  const [state, dispatch] = useReducer(reducer, initial);
  const [attempt, setAttempt] = useState(0);
  const { byId, refresh } = useAttendees();
  // The run being followed and how many events we have: a reconnect resumes it, it never starts another.
  const run = useRef<{ pid: string; id: string; received: number; autoRetries: number } | null>(null);
  // Start a new run on the next begin(): the page asked for it (?new=1) or the user pressed "Start again".
  const wantNew = useRef(fresh);

  useEffect(() => {
    let live = true;
    let close = () => {};
    let timer: ReturnType<typeof setTimeout> | undefined;

    const follow = (r: NonNullable<typeof run.current>) => {
      close = streamRun(r.id, r.received, {
        onEvent: (ev) => {
          dispatch(ev);
          // The shortlist may include people added during the run (Nova members): reload names.
          if (ev.type === "shortlist") refresh();
        },
        onReceived: () => {
          r.received += 1;
          // The connection works: a long run may drop several times, each one counts from here.
          r.autoRetries = 0;
        },
        onConnectionError: () => {
          if (!live) return;
          // A phone that locks its screen drops the stream: try again by itself a few times, then offer Retry.
          if (r.autoRetries < 3) {
            r.autoRetries += 1;
            timer = setTimeout(() => live && resume(r), 1500);
          } else {
            dispatch({ type: "lost" });
          }
        },
      });
    };

    // Check the profile first: a stream to an unknown profile only fails as a dropped connection.
    const begin = () => {
      run.current = null;
      dispatch({ type: "reset" });
      getCard(pid)
        .then(() => {
          markAgentCardSeen(pid);
          return live ? pickRun(pid, wantNew.current) : null;
        })
        .then(
          (id) => {
            if (!live || !id) return;
            if (wantNew.current) {
              wantNew.current = false;
              // A reload follows this run, it does not start yet another one.
              const url = new URL(window.location.href);
              if (url.searchParams.has("new")) {
                url.searchParams.delete("new");
                window.history.replaceState(window.history.state, "", url);
              }
            }
            run.current = { pid, id, received: 0, autoRetries: 0 };
            follow(run.current);
          },
          (e) => {
            if (!live) return;
            if (e instanceof ApiError && e.status === 404) {
              // An agent shell has no card until the assistant sends it: keep it, never forget it here.
              if (isAgentProfile(pid)) dispatch({ type: "shell" });
              else {
                forgetProfileId(pid);
                dispatch({ type: "missing" });
              }
            } else if (e instanceof ApiError && e.status === 429) {
              dispatch({ type: "busy" });
            } else dispatch({ type: "lost" });
          },
        );
    };

    // Same run, from the events already received. If the server forgot it (restart), start a new one.
    const resume = (r: NonNullable<typeof run.current>) => {
      getRun(r.id).then(
        () => live && follow(r),
        (e) => {
          if (!live) return;
          if (e instanceof ApiError && e.status === 404) {
            wantNew.current = true; // that run is gone: following the latest again could point at it
            begin();
          }
          else follow(r); // unreachable server: the stream fails and the retry logic takes over
        },
      );
    };

    const known = run.current?.pid === pid ? run.current : null;
    if (known) {
      known.autoRetries = 0;
      dispatch({ type: "reconnect" });
      resume(known);
    } else {
      begin();
    }
    return () => {
      live = false;
      clearTimeout(timer);
      close();
    };
  }, [pid, attempt, refresh]);

  const startAgain = () => {
    run.current = null;
    wantNew.current = true;
    setAttempt((n) => n + 1);
  };

  if (state.phase === "missing") return <MissingProfile />;
  if (state.phase === "shell") return <AgentNotSentYet onCheck={() => setAttempt((a) => a + 1)} />;

  const stages = state.order.map((id) => stageOf(state.threads[id]));
  const finished = stages.filter(
    (st) => st === "match" || st === "nomatch" || st === "failed",
  ).length;
  const matches =
    state.summary?.matches ?? stages.filter((st) => st === "match").length;
  const total = state.order.length;

  const title =
    state.phase === "done"
      ? matches > 0
        ? `${matches} ${matches === 1 ? "person" : "people"} worth meeting`
        : "No one worth meeting this time"
      : state.phase === "lost"
        ? state.busy
          ? "Your agent is waiting for a free slot"
          : "The connection dropped"
        : total
          ? "Your agent is meeting people"
          : "Finding the right people";

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-end justify-between gap-x-8 gap-y-5">
        <Heading title={title} embedded={embedded}>
          <p aria-live="polite">
            {state.phase === "connecting" &&
              "Searching the attendees and Nova members for the people most worth your time."}
            {state.phase === "running" &&
              `${finished} of ${total} conversations finished.`}
            {state.phase === "done" &&
              `From ${total} ${total === 1 ? "conversation" : "conversations"}. Your agent said no to the rest for you.`}
            {state.phase === "lost" &&
              (state.busy ? "Nothing has started yet." : "Results so far may be incomplete.")}
          </p>
        </Heading>
        {state.phase === "done" && (
          <div className="flex w-full flex-wrap gap-3 sm:w-auto">
            <ButtonLink href={`/results/${pid}`} className="w-full sm:w-auto">
              See who to meet
            </ButtonLink>
            <Button variant="secondary" onClick={startAgain} className="w-full sm:w-auto">
              Start again
            </Button>
          </div>
        )}
      </div>

      {/* One segment per conversation: grey while it runs, cobalt for a match, ink for no match. */}
      <div aria-hidden className="flex h-2.5 gap-1">
        {total === 0 ? (
          <span className="flex-1 animate-pulse rounded-full bg-neutral-100" />
        ) : (
          stages.map((st, i) => (
            <span
              key={state.order[i]}
              className={`flex-1 rounded-full transition-colors ${SEGMENT[st]}`}
            />
          ))
        )}
      </div>

      {state.phase === "lost" && (
        <ErrorBox
          message={
            state.busy
              ? "Too many runs right now, try again in a minute."
              : "The live connection dropped before the run finished."
          }
          onRetry={() => setAttempt((n) => n + 1)}
        />
      )}
      {state.runErrors.map((m, i) => (
        <ErrorBox key={i} message={`Part of the run failed: ${m}.`} />
      ))}

      {state.phase === "done" && total === 0 && (
        <Empty title="Nobody to meet yet">
          Your agent found no one to talk to. Try again once more people have
          joined.
        </Empty>
      )}

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {state.order.map((id) => (
          <ConversationCard
            key={id}
            pid={pid}
            t={state.threads[id]}
            name={nameOf(byId, id)}
            headline={byId[id]?.headline}
          />
        ))}
      </div>

      {state.outside.length > 0 && <OutsideRoom items={state.outside} />}
    </div>
  );
}

function Heading({ title, embedded, children }: { title: string; embedded: boolean; children: React.ReactNode }) {
  if (!embedded) return <PageTitle title={title}>{children}</PageTitle>;
  return (
    <div className="space-y-2">
      <h3 className="font-display text-2xl font-bold leading-[1.05] tracking-tight">{title}</h3>
      <div className="max-w-[60ch] text-neutral-600">{children}</div>
    </div>
  );
}

/** Real Nova members: shown as plain text, never as a conversation, because nobody speaks for them. */
function OutsideRoom({ items }: { items: OutsideItem[] }) {
  return (
    <section aria-label="Outside the room" className="space-y-2">
      <SectionTitle aside={items.length}>Outside the room</SectionTitle>
      <p className="text-[15px] text-neutral-600">
        Nova members who fit what you are looking for. They have no agent here, so nobody spoke for them: reach out yourself if it makes sense.
      </p>
      <ul className="divide-y divide-line">
        {items.map((o) => (
          <li key={o.person_id} className="flex min-w-0 items-start gap-3 py-3.5">
            <Avatar name={o.display_name} />
            <div className="min-w-0 flex-1">
              <p className="truncate font-medium leading-tight">{o.display_name}</p>
              {o.headline && <p className="truncate text-sm text-neutral-500">{o.headline}</p>}
              {o.why && <p className="mt-1 break-words text-[15px] text-neutral-700">{o.why}</p>}
            </div>
            <span className="shrink-0 pt-0.5 text-[13px] text-neutral-500">Nova member</span>
          </li>
        ))}
      </ul>
    </section>
  );
}

function ConversationCard({
  pid,
  t,
  name,
  headline,
}: {
  pid: string;
  t: Thread;
  name: string;
  headline?: string;
}) {
  const st = stageOf(t);
  const chip = STAGE_CHIP[st];
  const reason = t.result?.verdict.reasons[0];
  return (
    <section
      aria-label={`Conversation with ${name}`}
      className={`rise flex min-w-0 flex-col overflow-hidden rounded-xl border bg-white ${st === "match" ? "border-cobalt" : "border-ink/15"}`}
    >
      <header className="flex items-center gap-3 px-4 pb-3 pt-4">
        <Avatar name={name} lit={st === "match"} />
        <div className="min-w-0 flex-1">
          <p className="truncate font-medium leading-tight">{name}</p>
          <p className="truncate text-sm text-neutral-500">
            {headline ||
              (t.candidate.why ? `Shortlisted: ${t.candidate.why}` : " ")}
          </p>
        </div>
        <Chip tone={chip.tone}>{chip.label}</Chip>
      </header>

      <ol className="flex-1 space-y-3 border-t border-line px-4 py-4 text-[15px] leading-relaxed">
        {t.turns.length === 0 && !t.error && (
          <li className="text-neutral-500">Waiting for the first message…</li>
        )}
        {t.turns.map((turn, i) => {
          // A negotiation between two agents: yours on the right, theirs on the left.
          const mine = turn.speaker === pid;
          return (
            <li
              key={i}
              className={`rise flex min-w-0 flex-col ${mine ? "items-end" : "items-start"}`}
            >
              <p className="mb-1 text-[13px] font-medium text-neutral-500">
                {mine ? "Your agent" : `${name}'s agent`}
              </p>
              <p
                className={`max-w-[85%] whitespace-pre-wrap break-words rounded-2xl px-3.5 py-2 ${
                  mine
                    ? "rounded-br-md bg-ink text-white"
                    : "rounded-bl-md bg-neutral-100"
                }`}
              >
                {turn.text}
              </p>
            </li>
          );
        })}
        {st === "talking" && (
          <li aria-label="Typing" className="typing flex gap-1 pt-1">
            <span className="h-1.5 w-1.5 rounded-full bg-ink" />
            <span className="h-1.5 w-1.5 rounded-full bg-ink" />
            <span className="h-1.5 w-1.5 rounded-full bg-ink" />
          </li>
        )}
        {st === "judging" && (
          <li className="text-neutral-500">
            Reading the conversation to decide…
          </li>
        )}
        {t.error && (
          <li className="text-red-800">
            This conversation could not finish ({t.error}).
          </li>
        )}
      </ol>

      {t.result && (
        <footer
          className={`flex items-start gap-3 px-4 py-3 text-[15px] ${t.result.is_match ? "bg-wash" : "bg-neutral-50"}`}
        >
          <p className="min-w-0 flex-1 leading-snug">
            <span className="font-medium">
              {t.result.is_match ? "Worth meeting" : "Your agent said no"}
            </span>
            {reason && <span className="text-ink/70">. {reason}</span>}
          </p>
          <span className="shrink-0 text-sm tabular-nums text-ink/60">
            {t.result.score}
            <span className="sr-only"> out of 100</span>
          </span>
        </footer>
      )}
    </section>
  );
}

export function MissingProfile() {
  return (
    <div className="mx-auto max-w-lg space-y-6">
      <PageTitle title="Profile not found">
        <p>
          This profile is no longer on the server. Join again to create a new
          agent.
        </p>
      </PageTitle>
      <ButtonLink href="/join">Join again</ButtonLink>
    </div>
  );
}

function AgentNotSentYet({ onCheck }: { onCheck: () => void }) {
  return (
    <div className="mx-auto max-w-lg space-y-6">
      <PageTitle title="Your assistant hasn't sent your profile yet">
        <p>
          Your connector exists, but there is no profile to run until your assistant sends it. Add the connector URL to your
          assistant and ask it to join the event.
        </p>
      </PageTitle>
      <div className="flex flex-wrap gap-3">
        <ButtonLink href="/me">Open my profile</ButtonLink>
        <Button variant="secondary" onClick={onCheck}>Check again</Button>
      </div>
    </div>
  );
}
