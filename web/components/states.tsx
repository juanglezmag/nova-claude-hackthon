import { Skeleton } from "@/components/ui";

/** Loading placeholder shaped like the page, so nothing jumps when data arrives. */
export function Loading({ label = "Loading…", rows = 4 }: { label?: string; rows?: number }) {
  return (
    <div role="status" aria-live="polite" className="space-y-6">
      <span className="sr-only">{label}</span>
      <div className="space-y-3">
        <Skeleton className="h-9 w-3/4 max-w-md" />
        <Skeleton className="h-4 w-1/2 max-w-xs" />
      </div>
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
    </div>
  );
}

export function ErrorBox({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div role="alert" className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2 rounded-lg border border-red-300 bg-red-50 px-4 py-3 text-[15px] text-red-900">
      <p>{message}</p>
      {onRetry && (
        <button onClick={onRetry} className="min-h-11 font-medium underline underline-offset-4">
          Try again
        </button>
      )}
    </div>
  );
}

export function Empty({ title, children }: { title?: string; children: React.ReactNode }) {
  return (
    <div className="rounded-lg border border-dashed border-ink/20 px-5 py-10 text-center">
      {title && <p className="font-display text-lg font-semibold">{title}</p>}
      <div className="mt-1 text-[15px] text-neutral-600">{children}</div>
    </div>
  );
}

type Tone = "neutral" | "good" | "busy" | "muted";

const tones: Record<Tone, string> = {
  neutral: "border border-ink/15 text-ink",
  good: "bg-cobalt text-white",
  busy: "border border-ink/15 text-ink",
  muted: "bg-neutral-100 text-neutral-600",
};

/** A short status. `busy` adds a pulsing dot. */
export function Chip({ tone = "neutral", children }: { tone?: Tone; children: React.ReactNode }) {
  return (
    <span className={`inline-flex shrink-0 items-center gap-1.5 rounded-full px-2.5 py-0.5 text-[13px] font-medium ${tones[tone]}`}>
      {tone === "busy" && <span aria-hidden className="h-1.5 w-1.5 animate-pulse rounded-full bg-ink" />}
      {children}
    </span>
  );
}
