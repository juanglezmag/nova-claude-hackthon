import { steps, type StepState } from "@/lib/run-carousel";

const BOX: Record<StepState, string> = {
  done: "sm:border-line",
  active: "bg-neutral-50 sm:border-ink sm:bg-white sm:shadow-[0_6px_18px_-12px_rgba(0,0,0,0.35)]",
  pending: "sm:border-line",
};

const DOT: Record<StepState, string> = {
  done: "border-ink bg-ink text-white",
  active: "border-ink text-ink",
  pending: "border-neutral-300 text-neutral-500",
};

/** Where the run is: picking people, agents talking, results. Live, so a first-time visitor knows what is going on. */
export function RunSteps(props: { total: number; finished: number; live: number; matches: number; done: boolean }) {
  return (
    <ol aria-label="Progress" className="grid grid-cols-1 gap-0.5 sm:grid-cols-3 sm:gap-2.5">
      {steps(props).map((s, i) => (
        <li
          key={i}
          aria-current={s.state === "active" ? "step" : undefined}
          className={`flex items-start gap-2.5 rounded-lg px-2.5 py-1.5 transition-colors sm:rounded-xl sm:border sm:px-3.5 sm:py-3 ${BOX[s.state]}`}
        >
          <span
            aria-hidden
            className={`relative mt-px inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-full border-[1.5px] font-display text-xs font-bold ${DOT[s.state]}`}
          >
            {s.state === "done" ? "✓" : i + 1}
            {s.state === "active" && (
              <span className="absolute -inset-1 rounded-full border border-ink/40 motion-safe:animate-ping" />
            )}
          </span>
          <div className="min-w-0">
            <p className={`text-[14.5px] font-semibold leading-snug ${s.state === "pending" ? "text-neutral-500" : ""}`}>
              {s.title}
              {s.state === "done" && <span className="sr-only"> (done)</span>}
            </p>
            <p className={`mt-0.5 text-[13px] leading-snug text-neutral-500 ${s.state === "active" ? "" : "hidden sm:block"}`}>{s.sub}</p>
          </div>
        </li>
      ))}
    </ol>
  );
}

/** Help on demand, closed by default: no tour, no overlay. */
export function WhatsHappening() {
  return (
    <details className="group">
      <summary className="inline-flex min-h-11 cursor-pointer list-none items-center gap-2 text-[15px] font-medium underline decoration-ink/30 underline-offset-4 hover:decoration-ink [&::-webkit-details-marker]:hidden">
        <span aria-hidden className="inline-flex h-[18px] w-[18px] items-center justify-center rounded-full border-[1.5px] border-ink text-[11px] font-bold no-underline">
          ?
        </span>
        What&apos;s happening here?
      </summary>
      <ol className="mt-1 max-w-[62ch] list-decimal space-y-1 rounded-xl bg-neutral-50 py-3.5 pl-9 pr-4 text-[15px] text-neutral-700">
        <li>
          Everyone here sent an agent. <strong className="font-semibold text-ink">Yours speaks for you</strong>, using only what
          you told it in the interview. Theirs speaks for them.
        </li>
        <li>Your agent talks to each person&apos;s agent for a minute, to see if a meeting is worth it for both of you.</li>
        <li>
          Then it decides: <strong className="font-semibold text-ink">worth meeting</strong>, or a{" "}
          <strong className="font-semibold text-ink">no</strong> that saves you the time. You can read every word.
        </li>
        <li>No one is introduced unless both of you say yes.</li>
      </ol>
    </details>
  );
}
