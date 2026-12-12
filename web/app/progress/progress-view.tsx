"use client";

import { useEffect, useState, useSyncExternalStore } from "react";
import { ApiError, getProgress, setProgressNotify, type Progress, type ProgressStateName } from "@/lib/api";
import { Chip, ErrorBox, Loading } from "@/components/states";
import { PageTitle } from "@/components/ui";

const POLL_MS = 3000;

// The four states, in order, with their English labels (the API sends Spanish ones, Part 1).
const STEPS: { state: ProgressStateName; label: string }[] = [
  { state: "profile_received", label: "Profile received" },
  { state: "searching", label: "Looking for matches" },
  { state: "suggestions_ready", label: "Suggestions ready" },
  { state: "brief_sent", label: "Brief ready" },
];

function subscribeHash(l: () => void) {
  window.addEventListener("hashchange", l);
  return () => window.removeEventListener("hashchange", l);
}

/** The connector token from /progress#<token> ("" when there is none; null on the server). */
function readToken(): string {
  try {
    return decodeURIComponent(window.location.hash.replace(/^#/, "")).trim();
  } catch {
    return "";
  }
}

function time(at: string | null): string {
  if (!at) return "";
  const d = new Date(at);
  return Number.isNaN(d.getTime()) ? "" : d.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" });
}

export function ProgressView() {
  const token = useSyncExternalStore(subscribeHash, readToken, () => null);
  if (token === null) return <Loading rows={4} />;
  if (!token)
    return (
      <div className="max-w-xl space-y-6">
        <PageTitle title="Your progress" />
        <ErrorBox message="This link is incomplete. Open the progress link exactly as you received it." />
      </div>
    );
  return <Following key={token} token={token} />;
}

function Following({ token }: { token: string }) {
  const [progress, setProgress] = useState<Progress | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [switchError, setSwitchError] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    let timer: ReturnType<typeof setTimeout> | undefined;
    async function tick() {
      try {
        const p = await getProgress(token);
        if (!live) return;
        setProgress(p);
        setError(null);
        if (p.done) return;
      } catch (e) {
        if (!live) return;
        if (e instanceof ApiError && e.status === 404) {
          setError("This link is not valid, or the profile was deleted.");
          return;
        }
        setError("Can't reach the server. Retrying…");
      }
      if (live) timer = setTimeout(tick, POLL_MS);
    }
    tick();
    return () => {
      live = false;
      clearTimeout(timer);
    };
  }, [token]);

  async function toggle() {
    if (!progress) return;
    setSaving(true);
    setSwitchError(null);
    try {
      const notify = await setProgressNotify(token, !progress.notify);
      setProgress({ ...progress, notify });
    } catch (e) {
      setSwitchError(e instanceof ApiError && e.status === 409 ? "You can change this once your profile arrives." : "Could not save. Try again.");
    } finally {
      setSaving(false);
    }
  }

  if (!progress) return error ? <ErrorBox message={error} /> : <Loading rows={4} />;

  const reached = new Map(progress.states.map((s) => [s.state, s]));
  const waiting = progress.status === "waiting_profile";

  return (
    <div className="max-w-xl space-y-8">
      <PageTitle title="Your progress">
        <p>What your agent has done, step by step. Read only: no conversations and no one else&apos;s data here.</p>
      </PageTitle>

      {error && <ErrorBox message={error} />}
      {waiting && <p className="text-[15px] text-neutral-600">Waiting for your assistant to send your profile.</p>}
      {progress.status === "failed" && <ErrorBox message="Your agent could not finish. Send your profile again in a few minutes." />}

      <ol aria-label="Steps" className="space-y-0 border-t border-ink" data-testid="progress-states">
        {STEPS.map(({ state, label }) => {
          const s = reached.get(state);
          return (
            <li key={state} data-state={state} data-reached={s ? "yes" : "no"} className="flex items-center gap-3 border-b border-line py-3.5">
              <span aria-hidden className={`h-3.5 w-3.5 shrink-0 rounded-full border-2 border-ink ${s ? "bg-mint" : "bg-white"}`} />
              <span className={`min-w-0 flex-1 text-[17px] leading-snug ${s ? "font-medium" : "text-neutral-400"}`}>
                {state === "suggestions_ready" && s?.count ? `${s.count} ${s.count === 1 ? "suggestion" : "suggestions"} ready` : label /* English here: the API labels are Spanish (Part 1) */}
                {!s && <span className="sr-only"> (not yet)</span>}
              </span>
              {s?.simulated && <Chip tone="muted">simulated data</Chip>}
              {s && <time dateTime={s.at ?? undefined} className="shrink-0 text-[15px] tabular-nums text-neutral-500">{time(s.at)}</time>}
            </li>
          );
        })}
      </ol>

      <section aria-labelledby="notify-h" className="space-y-2 rounded-xl border border-ink p-4">
        <div className="flex items-center justify-between gap-4">
          <h2 id="notify-h" className="font-display text-lg font-bold">
            Updates from your assistant
          </h2>
          <button
            type="button"
            role="switch"
            aria-checked={progress.notify}
            aria-labelledby="notify-h"
            onClick={toggle}
            disabled={saving || waiting}
            data-testid="notify-switch"
            className={`relative inline-flex h-8 w-14 shrink-0 items-center rounded-full border-2 border-ink transition-colors duration-150 disabled:opacity-45 ${progress.notify ? "bg-cobalt" : "bg-white"}`}
          >
            <span
              aria-hidden
              className={`inline-block h-5 w-5 rounded-full border-2 border-ink bg-white transition-transform duration-150 ${progress.notify ? "translate-x-7" : "translate-x-1"}`}
            />
          </button>
        </div>
        <p className="text-[15px] text-neutral-600" aria-live="polite">
          {progress.notify ? "On: your assistant can tell you about these steps." : "Off: your assistant sees the steps but knows not to tell you."}
        </p>
        {switchError && <p className="text-[15px] text-[#b42318]">{switchError}</p>}
      </section>
    </div>
  );
}
