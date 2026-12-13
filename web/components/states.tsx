import { Skeleton } from "@/components/ui";

/**
 * Loading placeholder shaped like the page, so nothing jumps when data arrives. `shape` picks the page: a list of
 * people (default), brief cards (results, requests) or a centred form column.
 */
export function Loading({ label = "Loading…", rows = 4, shape = "list" }: { label?: string; rows?: number; shape?: "list" | "cards" | "hero" }) {
  if (shape === "hero")
    return (
      <div role="status" aria-live="polite" className="hero -mt-8 mx-[calc(50%-50vw)] sm:-mt-10">
        <span className="sr-only">{label}</span>
        <div className="mx-auto max-w-6xl space-y-5 px-4 py-12 sm:px-6 lg:px-10 sm:py-16">
          <div className="h-4 w-40 rounded bg-white/10" />
          <div className="h-10 w-4/5 max-w-md rounded bg-white/10 sm:h-14" />
          <div className="h-10 w-3/5 max-w-sm rounded bg-white/10 sm:h-14" />
          <div className="h-5 w-full max-w-sm rounded bg-white/10" />
          <div className="h-12 w-44 rounded-[10px] bg-white/10" />
        </div>
      </div>
    );
  return (
    <div role="status" aria-live="polite" className="space-y-10">
      <span className="sr-only">{label}</span>
      <div className="space-y-3">
        <Skeleton className="h-10 w-3/4 max-w-md sm:h-11" />
        <Skeleton className="h-5 w-11/12 max-w-lg" />
      </div>
      {shape === "cards" ? (
        <div className="space-y-4">
          <Skeleton className="h-7 w-40" />
          {Array.from({ length: Math.min(rows, 3) }).map((_, i) => (
            <div key={i} className="space-y-5 rounded-xl border border-line p-5">
              <div className="flex items-center gap-3">
                <Skeleton className="h-10 w-10 rounded-full" />
                <div className="flex-1 space-y-2">
                  <Skeleton className="h-5 w-1/3" />
                  <Skeleton className="h-3.5 w-1/2" />
                </div>
                <Skeleton className="h-6 w-10" />
              </div>
              <div className="space-y-2">
                <Skeleton className="h-6 w-11/12" />
                <Skeleton className="h-6 w-2/3" />
              </div>
              <Skeleton className="h-4 w-4/5" />
              <Skeleton className="h-12 w-full sm:h-11 sm:w-48" />
            </div>
          ))}
        </div>
      ) : (
        <div className="divide-y divide-line border-y border-line">
          {Array.from({ length: rows }).map((_, i) => (
            <div key={i} className="flex items-center gap-3 py-4">
              <Skeleton className="h-10 w-10 rounded-full" />
              <div className="flex-1 space-y-2">
                <Skeleton className="h-4 w-1/3" />
                <Skeleton className="h-3 w-1/2" />
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

/** Something failed. A red rule on the left, the message, and a way to try again when there is one. */
export function ErrorBox({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div role="alert" className="enter flex flex-wrap items-center justify-between gap-x-4 gap-y-1 rounded-r-lg border-l-2 border-[#b42318] bg-[#fef3f2] px-4 py-3 text-[15px] leading-snug text-[#7a271a]">
      <p className="min-w-0 break-words">{message}</p>
      {onRetry && (
        <button onClick={onRetry} className="min-h-11 font-medium underline underline-offset-4 focus-visible:outline-[#7a271a]">
          Try again
        </button>
      )}
    </div>
  );
}

/** Nothing here yet: says so plainly, left-aligned under a rule, with the next step as a link in the text. */
export function Empty({ title, children }: { title?: string; children: React.ReactNode }) {
  return (
    <div className="border-t border-line py-8">
      {title && <p className="font-display text-xl font-semibold tracking-tight">{title}</p>}
      <div className="mt-1.5 max-w-[52ch] text-[17px] leading-snug text-neutral-600 sm:text-base">{children}</div>
    </div>
  );
}

type Tone = "neutral" | "good" | "busy" | "muted";

const tones: Record<Tone, string> = {
  neutral: "border border-ink/20 text-ink",
  good: "bg-cobalt text-white",
  busy: "border border-ink/20 text-ink",
  muted: "bg-neutral-100 text-neutral-600",
};

/** A short status. `busy` adds a pulsing dot. */
export function Chip({ tone = "neutral", children }: { tone?: Tone; children: React.ReactNode }) {
  return (
    <span className={`inline-flex shrink-0 items-center gap-1.5 rounded-md px-2 py-0.5 text-[13px] font-medium ${tones[tone]}`}>
      {tone === "busy" && <span aria-hidden className="h-1.5 w-1.5 animate-pulse rounded-full bg-ink" />}
      {children}
    </span>
  );
}
