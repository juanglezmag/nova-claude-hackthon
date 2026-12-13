"use client";

import { MatchMoment, heroOf } from "@/components/match-moment";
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
import { standLogo } from "@/lib/partners";
import { nameOf, useAttendees } from "@/lib/use-attendees";
import { useIntros } from "@/lib/use-intros";
import { MeetingBooked, bookedMeeting } from "@/components/meeting-booked";
import { AgentFace } from "@/components/company-agent";
import { Empty, ErrorBox } from "@/components/states";
import { ConversationSheet } from "@/components/conversation-sheet";
import { RunCarousel, type CarouselThread } from "@/components/run-carousel";
import { RunSteps, WhatsHappening } from "@/components/run-steps";
import { isLive, narratorVisible, runSummary, stageOf } from "@/lib/run-carousel";
import { SAMPLE_PID, SAMPLE_RUN, SAMPLE_STAR, sampleCaption, type Timed } from "@/lib/sample-run";
import { karumiDemoUrl } from "@/lib/features";
import { Avatar, Button, ButtonLink, PageTitle, SectionTitle, buttonClass } from "@/components/ui";

/** Karumi's demo agent showing Beforehand, offered while every agent is busy (NEXT_PUBLIC_KARUMI_DEMO_URL). */
const KARUMI_DEMO = karumiDemoUrl();
/** F2 (#284): a busy server (429) is tried again by itself, waiting longer each time (about ten minutes in all). */
const BUSY_RETRY_MS = 6000; // the first wait; later ones grow to 15 s, with a little jitter so phones spread out
const BUSY_AUTO_TRIES = 40; // about ten minutes with the growing wait: a fair queue, while the sample run plays
/** The sample run plays a little faster than it ran. */
const REPLAY_SPEED = 1.3;

/** The 1-minute demo video (web/public/demo), offered while every agent is busy. Loads only when opened. */
function DemoVideo() {
  const [open, setOpen] = useState(false);
  const video = useRef<HTMLVideoElement>(null);
  useEffect(() => {
    if (open) video.current?.focus();
  }, [open]);
  if (!open) {
    return (
      <Button type="button" onClick={() => setOpen(true)} className="w-full sm:w-auto" data-testid="demo-video-open">
        ▶ Watch the 1-minute demo
      </Button>
    );
  }
  return (
    <video
      ref={video}
      tabIndex={-1}
      aria-label="Beforehand, 1-minute demo"
      src="/demo/beforehand-1min.mp4"
      poster="/demo/beforehand-1min.jpg"
      controls
      autoPlay
      playsInline
      preload="auto"
      data-testid="demo-video"
      className="aspect-video w-full basis-full rounded-xl border border-ink/10 bg-ink"
    />
  );
}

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
export function RunView({ pid, fresh = false, embedded = false, replay }: { pid: string; fresh?: boolean; embedded?: boolean; replay?: Timed[] }) {
  const [state, dispatch] = useReducer(reducer, initial);
  const [attempt, setAttempt] = useState(0);
  // F2 (#284): when the server is full (busy, 429), try again by itself every few seconds, as at a fair many phones
  // send their agent at the same moment. The button stays for anyone who does not want to wait.
  // Counted per profile: another profile starts from zero without an effect resetting it.
  const [busy, setBusy] = useState<{ pid: string; tries: number }>({ pid, tries: 0 });
  const busyTries = busy.pid === pid ? busy.tries : 0;
  const busyGaveUp = busyTries >= BUSY_AUTO_TRIES;
  useEffect(() => {
    if (replay || !(state.phase === "lost" && state.busy) || busyGaveUp) return;
    const t = setTimeout(() => {
      setBusy({ pid, tries: busyTries + 1 });
      setAttempt((n) => n + 1);
    }, Math.min(BUSY_RETRY_MS + busyTries * 1000, 15000) + Math.random() * 2000);
    return () => clearTimeout(t);
  }, [state.phase, state.busy, busyGaveUp, busyTries, pid, replay]);
  // Waiting for a free agent: busy now, or trying again after being busy. Kept true across the retries so the sample
  // run below plays on instead of starting over every few seconds; a real run's first event ends it.
  // sawBusy survives Retry and Start again (they reset the counter), and ends with the real run's first event.
  const [sawBusy, setSawBusy] = useState(false);
  if (state.phase === "lost" && state.busy && !sawBusy) setSawBusy(true);
  if (sawBusy && (state.phase === "running" || state.phase === "done" || (state.phase === "lost" && !state.busy) || state.phase === "missing")) setSawBusy(false);
  const waitingForSlot = sawBusy && ((state.phase === "lost" && state.busy) || state.phase === "connecting");
  const { byId, refresh } = useAttendees();
  // The run being followed and how many events we have: a reconnect resumes it, it never starts another.
  const run = useRef<{ pid: string; id: string; received: number; autoRetries: number } | null>(null);
  // Start a new run on the next begin(): the page asked for it (?new=1) or the user pressed "Start again".
  const wantNew = useRef(fresh);

  useEffect(() => {
    // While the server is full: play a recorded run instead of starting one. No API call, no agent slot.
    if (replay) {
      dispatch({ type: "reset" });
      const timers = replay.map((t) => setTimeout(() => dispatch(t.ev), t.at / REPLAY_SPEED));
      return () => timers.forEach(clearTimeout);
    }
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
            } else if (e instanceof ApiError && e.status === 403) {
              dispatch({ type: "missing" }); // not this device's profile: no run to show here, and retrying won't help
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
  }, [pid, attempt, refresh, replay]);

  const startAgain = () => {
    run.current = null;
    wantNew.current = true;
    setBusy({ pid, tries: 0 }); // a new run gets the automatic retries back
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

  const title = replay
    ? state.phase === "done"
      ? `${matches} worth meeting, for Lucía`
      : "Lucía's agent at work"
    : state.phase === "done"
      ? matches > 0
        ? `${matches} worth meeting`
        : "No one worth meeting this time"
      : state.phase === "lost"
        ? state.busy
          ? "Your agent is waiting for a free slot"
          : "The connection dropped"
        : total
          ? "Your agent is meeting people"
          : "Finding the right people";

  return (
    // Embedded, it takes the width of its host and never sets it: the carousel's row of faces is as wide as the run has
    // people, and a host that sizes to its content (the /join accordion is a grid) would grow past a phone and clip.
    <div className={`space-y-8 ${embedded ? "[contain:inline-size]" : ""}`}>
      <div className="flex flex-wrap items-end justify-between gap-x-8 gap-y-5">
        <Heading title={title} embedded={embedded}>
          <p aria-live={replay ? "off" : "polite"} className="max-w-[60ch]">
            {runSummary(state.phase, { total, matches, busy: state.busy })}
          </p>
          {replay ? <SampleCaption state={state} /> : <WhatsHappening />}
        </Heading>
        {state.phase === "done" && !replay && (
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

      <RunSteps
        total={total}
        finished={finished}
        live={stages.filter(isLive).length}
        matches={matches}
        done={state.phase === "done"}
      />

      {state.phase === "lost" && (
        <ErrorBox
          message={
            state.busy
              ? busyGaveUp
                ? "Still busy. Press Try again."
                : "Lots of agents are starting right now. Yours starts by itself in a few seconds."
              : "The live connection dropped before the run finished."
          }
          onRetry={() => {
            setBusy({ pid, tries: 0 }); // a manual retry gets the automatic ones back
            setAttempt((n) => n + 1);
          }}
        />
      )}
      {waitingForSlot && !replay && (
        <section aria-label="While you wait" className="space-y-4 rounded-2xl border border-line bg-wash/60 p-4 sm:p-6">
          <p className="text-[15px] text-neutral-700">
            <span className="font-medium text-ink">While you wait:</span> this is a run from earlier today, for an
            invented candidate, Lucía.{" "}
            {busyGaveUp ? "Yours starts when you press Try again." : "Yours looks like this and starts by itself as soon as an agent is free."}
          </p>
          <div className="flex flex-col gap-3 sm:flex-row sm:flex-wrap">
            <DemoVideo />
            {KARUMI_DEMO && (
              <a
                href={KARUMI_DEMO}
                target="_blank"
                rel="noopener noreferrer"
                className={buttonClass("secondary", "w-full sm:w-auto")}
              >
                Let Karumi&apos;s AI agent show you Beforehand, live ↗
              </a>
            )}
          </div>
          <RunView pid={pid} replay={SAMPLE_RUN} embedded />
        </section>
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

      {total === 0 && state.phase === "connecting" && <Picking />}

      {total > 0 && (
        <RunLive
          pid={replay ? SAMPLE_PID : pid}
          pageLinks={!replay}
          threads={state.order.map((id) => ({
            id,
            name: nameOf(byId, id),
            headline: byId[id]?.headline,
            logo: standLogo(byId[id]),
            t: state.threads[id],
          }))}
          showNarrator={narratorVisible(state.phase, stages)}
          connected={state.phase !== "lost"}
          onRetry={() => setAttempt((n) => n + 1)}
        />
      )}

      {state.phase === "done" && total > 0 && replay && (
        <SampleMatch result={state.threads[SAMPLE_STAR]?.result ?? null} logo={standLogo(byId[SAMPLE_STAR])} />
      )}
      {state.phase === "done" && total > 0 && !replay && (
        <div className="space-y-4 border-t border-line pt-6">
          <BookedByAgents pid={pid} ids={state.order} byId={byId} />
          <div className="flex flex-col items-start gap-3 sm:flex-row sm:items-center sm:justify-between">
            <p className="text-[15px] text-neutral-700">Your agents book the meeting with every match. You confirm it or say you can&apos;t make it.</p>
            <ButtonLink href={`/results/${pid}`} className="w-full sm:w-auto">
              See who to meet →
            </ButtonLink>
          </div>
        </div>
      )}

      {state.outside.length > 0 && <OutsideRoom items={state.outside} />}
    </div>
  );
}

/** C10: the meetings this run's agents booked, shown as soon as the run is done. Nothing to press. */
function BookedByAgents({ pid, ids, byId }: { pid: string; ids: string[]; byId: ReturnType<typeof useAttendees>["byId"] }) {
  const { intros } = useIntros(pid);
  // #214: a company's hiring agent books its team agent, someone this run did not talk to (routed_from is who it did).
  const booked = (intros ?? []).filter((i) => (ids.includes(i.other_id) || ids.includes(i.routed_from ?? "")) && bookedMeeting(i));
  if (!booked.length) return null;
  const hero = heroOf(booked);
  return (
    <>
    {hero && <MatchMoment intro={hero} pid={pid} more={booked.length - 1} />}
    <section aria-label="Meetings booked" className="space-y-2">
      <SectionTitle aside={booked.length}>Meetings booked</SectionTitle>
      <ul className="divide-y divide-line">
        {booked.map((i) => (
          <li key={i.id} className="flex min-w-0 items-start gap-3 py-3.5">
            <AgentFace name={nameOf(byId, i.other_id)} logo={standLogo(byId[i.other_id])} />
            <div className="min-w-0 flex-1 space-y-1">
              <p className="truncate font-medium leading-tight">{nameOf(byId, i.other_id)}</p>
              <MeetingBooked intro={i} pid={pid} name={nameOf(byId, i.other_id)} />
            </div>
          </li>
        ))}
      </ul>
    </section>
    </>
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
            <Avatar name={o.display_name} plain />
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

/** While the agent picks people: the shape of what is coming, so the page does not look empty or stuck. */
function Picking() {
  return (
    <div role="status" className="relative overflow-hidden rounded-xl border border-dashed border-ink/20 px-5 py-14 text-center">
      <div aria-hidden className="mx-auto mb-5 flex w-fit -space-x-2">
        {[0, 1, 2].map((k) => (
          <span key={k} className="h-10 w-10 animate-pulse rounded-full border-2 border-white bg-neutral-100" />
        ))}
      </div>
      <p className="font-display text-lg font-semibold">Choosing who your agent should talk to…</p>
      <p className="mt-1 text-[15px] text-neutral-600">Their conversations will appear here as soon as they start.</p>
    </div>
  );
}

/** The carousel and the full-conversation sheet, with the conversation in focus and the one open shared between them. */
function RunLive({
  pid,
  threads,
  showNarrator,
  connected,
  onRetry,
  pageLinks = true,
}: {
  pid: string;
  threads: CarouselThread[];
  showNarrator: boolean;
  connected: boolean;
  onRetry: () => void;
  pageLinks?: boolean;
}) {
  const [focusId, setFocusId] = useState<string | null>(null);
  const [openId, setOpenId] = useState<string | null>(null);
  return (
    <>
      <RunCarousel
        pid={pid}
        threads={threads}
        focusId={focusId}
        onFocus={setFocusId}
        showNarrator={showNarrator}
        onOpen={setOpenId}
        keysEnabled={openId === null}
        connected={connected}
      />
      <ConversationSheet
        pid={pid}
        threads={threads}
        openId={openId}
        onClose={() => setOpenId(null)}
        connected={connected}
        onRetry={onRetry}
        pageLinks={pageLinks}
        onMove={(id) => {
          setOpenId(id);
          setFocusId(id);
        }}
      />
    </>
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

/** The sample run's narrator: one line that says what Lucía's agent is doing now. */
function SampleCaption({ state }: { state: State }) {
  const star = state.threads[SAMPLE_STAR];
  const line = sampleCaption({
    phase: state.phase,
    picked: state.order.length,
    starTalking: !!star && star.turns.length > 0 && !star.result,
    starResult: star?.result ? (star.result.is_match ? "match" : "no") : null,
  });
  return (
    <p aria-live="off" className="flex max-w-[60ch] items-start gap-2 text-[15px] font-medium text-cobalt">
      <span aria-hidden className="mt-1.5 h-2 w-2 shrink-0 motion-safe:animate-pulse rounded-full bg-cobalt" />
      {line}
    </p>
  );
}

/** The end of the sample run: the match with Karumi, with the reasons and the first question the agents agreed on. */
function SampleMatch({ result, logo }: { result: MatchResult | null; logo?: string }) {
  if (!result?.is_match) return null;
  const v = result.verdict;
  const reasons = v?.reasons ?? [];
  return (
    <section aria-label="Lucía meets Karumi" className="space-y-4 rounded-2xl border-2 border-cobalt bg-white p-5 sm:p-6">
      <div className="flex items-center gap-4">
        <AgentFace name="Karumi" logo={logo} lit />
        <div className="min-w-0">
          <p className="text-[13px] font-medium text-cobalt">Both agents said yes · {result.score} out of 100</p>
          <h3 className="font-display text-2xl font-semibold tracking-tight">Lucía meets Karumi</h3>
        </div>
      </div>
      <ul className="list-disc space-y-1.5 pl-5 text-[15px] text-neutral-800">
        {reasons.slice(0, 2).map((r, i) => (
          <li key={i}>{r}</li>
        ))}
      </ul>
      {v?.first_question && (
        <p className="rounded-xl bg-wash px-4 py-3 text-[15px]">
          <span className="font-medium">She opens with:</span> {v.first_question}
        </p>
      )}
      <p className="text-[15px] text-neutral-700">
        Next, their agents book a time at Karumi&apos;s stand and Lucía confirms it on her phone. Your own run starts as
        soon as an agent is free.
      </p>
    </section>
  );
}
