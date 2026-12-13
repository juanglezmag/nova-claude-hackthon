"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Avatar } from "@/components/ui";

export type TabId = "shortlist" | "waitlist" | "schedule" | "declined";

/** The row of numbers on top of the stand screen. */
export function StatRow({ items }: { items: { label: string; value: number }[] }) {
  return (
    <dl className="grid grid-cols-2 gap-2 sm:grid-cols-4">
      {items.map((i) => (
        <div key={i.label} className="rounded-xl border border-ink/15 px-4 py-3">
          <dd className="font-display text-2xl font-semibold tabular-nums leading-none">{i.value}</dd>
          <dt className="mt-1 text-sm leading-tight text-neutral-600">{i.label}</dt>
        </div>
      ))}
    </dl>
  );
}

/** The four views. Plain buttons that say which one is on; they wrap on a phone instead of scrolling sideways. */
export function TabBar({ tabs, value, onChange }: { tabs: { id: TabId; label: string; count: number }[]; value: TabId; onChange: (t: TabId) => void }) {
  return (
    <div role="group" aria-label="Views" className="grid grid-cols-2 gap-2 sm:grid-cols-4">
      {tabs.map((t) => (
        <button
          key={t.id}
          type="button"
          aria-pressed={value === t.id}
          onClick={() => onChange(t.id)}
          className={`flex min-h-11 items-center justify-center gap-2 rounded-lg border px-2 text-[15px] font-medium transition-colors duration-150 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-cobalt ${value === t.id ? "border-ink bg-ink text-white" : "border-ink/20 bg-white text-ink hover:border-ink/50"}`}
        >
          {t.label}
          <span className={`text-sm tabular-nums ${value === t.id ? "text-white/70" : "text-neutral-500"}`}>{t.count}</span>
        </button>
      ))}
    </div>
  );
}

/** One candidate in a list; tapping it opens the brief. `right` is a short status chip or a time. */
export function CandidateRow({ id, name, headline, score, sub, right, onOpen, lit = false }: { id: string; name: string; headline?: string; score?: number; sub?: string; right?: React.ReactNode; onOpen: (id: string) => void; lit?: boolean }) {
  return (
    <li>
      <button
        type="button"
        data-row={id}
        onClick={() => onOpen(id)}
        className="flex min-h-14 w-full items-center gap-3 rounded-xl border border-ink/15 p-3 text-left transition-colors duration-150 hover:border-ink/50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-cobalt"
      >
        <Avatar name={name} lit={lit} />
        <span className="min-w-0 flex-1">
          <span className="block break-words font-display text-[17px] font-semibold leading-tight">{name}</span>
          {headline && <span className="block break-words text-[15px] leading-snug text-neutral-600">{headline}</span>}
          {sub && <span className="block text-sm text-neutral-500">{sub}</span>}
        </span>
        <span className="flex shrink-0 flex-col items-end gap-1">
          {score !== undefined && score > 0 && (
            <span>
              <span className="font-display text-lg font-semibold tabular-nums">{score}</span>
              <span className="text-sm text-neutral-500">/100</span>
            </span>
          )}
          {right}
        </span>
      </button>
    </li>
  );
}

/** Which candidate's brief is open. Focus moves into the brief when it opens and back to the row when it closes. */
export function useBrief() {
  const [openId, setOpenId] = useState<string | null>(null);
  const back = useRef<string | null>(null);
  const open = useCallback((id: string) => {
    back.current = id;
    setOpenId(id);
  }, []);
  const close = useCallback(() => setOpenId(null), []);
  useEffect(() => {
    if (openId === null && back.current) {
      const id = back.current;
      back.current = null;
      // the row, or the view button when that person has left this list (accepted, declined)
      (document.querySelector<HTMLElement>(`[data-row="${CSS.escape(id)}"]`) ?? document.querySelector<HTMLElement>('[aria-label="Views"] [aria-pressed="true"]'))?.focus();
    }
  }, [openId]);
  return { openId, open, close };
}

/** The frame of a brief: a back button and the candidate's name as the heading that takes focus. */
export function BriefShell({ title, onBack, children }: { title: string; onBack: () => void; children: React.ReactNode }) {
  const head = useRef<HTMLHeadingElement>(null);
  useEffect(() => head.current?.focus(), []);
  return (
    <section aria-labelledby="brief-title" className="space-y-4">
      <button type="button" onClick={onBack} className="inline-flex min-h-11 items-center text-[15px] underline decoration-ink/30 underline-offset-4 hover:decoration-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-cobalt">
        Back to the list
      </button>
      <h2 id="brief-title" ref={head} tabIndex={-1} className="sr-only">
        Brief: {title}
      </h2>
      {children}
    </section>
  );
}

/** Polite announcements ("accepted", "moved from the waitlist"). Always mounted so screen readers pick up changes. */
export function Announce({ text }: { text: string }) {
  return (
    <p role="status" aria-live="polite" className={text ? "rounded-xl border border-ink/20 bg-mint/40 p-3 text-[15px]" : "sr-only"}>
      {text}
    </p>
  );
}
