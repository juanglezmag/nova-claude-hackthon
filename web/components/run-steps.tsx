import { steps, type StepState } from "@/lib/run-carousel";

const ROW: Record<StepState, string> = {
  done: "bg-white",
  active: "bg-wash",
  pending: "bg-white text-neutral-400",
};

/**
 * Where the run is: picking people, agents talking, results. Same look as the event page's `Steps`
 * (`event-view.tsx`), but live: the step in progress is tinted and says what is happening.
 */
export function RunSteps(props: { total: number; finished: number; live: number; matches: number; done: boolean }) {
  return (
    <ol aria-label="Progress" className="grid gap-px overflow-hidden rounded-xl border border-line bg-line sm:grid-cols-3">
      {steps(props).map((s, i) => (
        <li
          key={i}
          aria-current={s.state === "active" ? "step" : undefined}
          className={`px-5 motion-safe:transition-colors ${s.state === "active" ? "py-4" : "py-2.5 sm:py-4"} ${ROW[s.state]}`}
        >
          <p className={`flex min-w-0 items-center gap-2 text-sm font-medium tabular-nums ${s.state === "pending" ? "" : "text-cobalt"}`}>
            {String(i + 1).padStart(2, "0")}
            {s.state === "done" && <span className="text-neutral-500">· Done</span>}
            {s.state === "active" && (
              <span className="inline-flex items-center gap-1.5">
                {/* Pulses only while something is still happening; at the end the result just waits. */}
                <span aria-hidden className={`h-1.5 w-1.5 rounded-full bg-cobalt ${props.done ? "" : "animate-pulse"}`} />
                {props.done ? "Ready" : "Now"}
              </span>
            )}
            {s.state !== "active" && <span className="truncate font-normal text-neutral-500 sm:hidden">· {s.title}</span>}
          </p>
          <p className={`mt-1.5 font-display text-lg font-semibold leading-tight tracking-tight ${s.state === "active" ? "" : "hidden sm:block"}`}>{s.title}</p>
          <p className={`mt-1 text-[15px] leading-snug ${s.state === "pending" ? "" : "text-neutral-600"} ${s.state === "active" ? "" : "hidden sm:block"}`}>
            {s.sub}
          </p>
        </li>
      ))}
    </ol>
  );
}

/** Help on demand, closed by default: no tour, no overlay. Same fold as the intro recorder on `/ready`. */
export function WhatsHappening() {
  return (
    <details className="group rounded-xl border border-ink/15 bg-white">
      <summary className="flex min-h-12 cursor-pointer list-none items-center justify-between gap-4 px-5 font-medium [&::-webkit-details-marker]:hidden">
        What&apos;s happening here?
        <span aria-hidden className="text-neutral-500 transition-transform group-open:rotate-45">
          +
        </span>
      </summary>
      <ol className="list-decimal space-y-1 border-t border-line py-4 pl-10 pr-5 text-[15px] leading-snug text-neutral-700">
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
