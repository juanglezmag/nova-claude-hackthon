"use client";

import { useEffect, useId, useRef, useState, useSyncExternalStore } from "react";

export type JoinBox = {
  /** Also the URL hash that opens it: /join#instinct. */
  id: string;
  title: string;
  subtitle: string;
  mark?: React.ReactNode;
  children: React.ReactNode;
};

const ENTER_MS = 220;

function subscribeHash(onChange: () => void) {
  window.addEventListener("hashchange", onChange);
  return () => window.removeEventListener("hashchange", onChange);
}
const readHash = () => window.location.hash.slice(1);
const noHash = () => "";

/** Scrolls with `el` for the length of the open animation so it stays where it is on screen. */
function holdInPlace(el: HTMLElement | null | undefined, frame: { current: number }) {
  if (!el) return;
  cancelAnimationFrame(frame.current);
  const top = el.getBoundingClientRect().top;
  const until = performance.now() + ENTER_MS + 60;
  const step = () => {
    const drift = el.getBoundingClientRect().top - top;
    if (Math.abs(drift) >= 1) window.scrollBy(0, drift);
    if (performance.now() < until) frame.current = requestAnimationFrame(step);
  };
  frame.current = requestAnimationFrame(step);
}

/**
 * The ways to join, as boxes that fold open one at a time (an accordion). The first is open unless the URL hash names
 * another. Closed panels stay mounted (what you typed survives a switch) but are inert, so keyboard and screen readers
 * skip them. Opening animates height (grid rows 0fr to 1fr) and opacity, as a CSS transition so a second tap reverses
 * it from where it is. With reduced motion the app turns transitions off (globals.css), so boxes open at once.
 */
export function JoinBoxes({ boxes }: { boxes: JoinBox[] }) {
  const uid = useId();
  const hash = useSyncExternalStore(subscribeHash, readHash, noHash);
  // What the user tapped; undefined until then, so the hash decides. A real hash change (a link) hands control back.
  const [picked, setPicked] = useState<string | null | undefined>(undefined);
  // No animation for the state the page loads in (or a link sets): only for taps.
  const [animate, setAnimate] = useState(false);
  const headers = useRef<Record<string, HTMLButtonElement | null>>({});
  const anchor = useRef<number>(0);

  useEffect(() => {
    // The browser jumps to #id before the box above has closed; land on the box again once it has.
    let frame = 0;
    const held = anchor; // the frame of a running holdInPlace, cancelled on unmount
    const land = () => {
      const target = readHash() && document.getElementById(readHash());
      if (!target) return;
      frame = requestAnimationFrame(() => (frame = requestAnimationFrame(() => target.scrollIntoView({ block: "start" }))));
    };
    const onHash = () => {
      setAnimate(false);
      setPicked(undefined);
      land();
    };
    land();
    window.addEventListener("hashchange", onHash);
    return () => {
      window.removeEventListener("hashchange", onHash);
      cancelAnimationFrame(frame);
      cancelAnimationFrame(held.current);
    };
  }, []);

  const fromHash = boxes.some((b) => b.id === hash) ? hash : boxes[0]?.id ?? null;
  const open = picked === undefined ? fromHash : picked;

  function toggle(id: string) {
    const next = open === id ? null : id;
    const above = open !== null && boxes.findIndex((b) => b.id === open) < boxes.findIndex((b) => b.id === id);
    setAnimate(true);
    setPicked(next);
    history.replaceState(null, "", next ? `#${next}` : window.location.pathname + window.location.search);
    // A box above is closing: keep the tapped header under the finger while it shrinks, instead of letting it jump up.
    if (above) holdInPlace(headers.current[id], anchor);
  }

  return (
    <div className="divide-y divide-line overflow-clip rounded-xl border border-ink/20 bg-white">
      {boxes.map((b, n) => {
        const isOpen = open === b.id;
        const head = `${uid}-${b.id}-head`;
        const panel = `${uid}-${b.id}-panel`;
        return (
          <section
            key={b.id}
            id={b.id}
            // The open way carries an ink bar on its left edge: one selected row in a list, not three competing boxes.
            className={`relative scroll-mt-20 before:absolute before:inset-y-0 before:left-0 before:w-[3px] before:bg-ink before:transition-opacity before:duration-200 ${isOpen ? "before:opacity-100" : "before:opacity-0"}`}
          >
            <h2>
              <button
                ref={(el) => {
                  headers.current[b.id] = el;
                }}
                id={head}
                type="button"
                aria-expanded={isOpen}
                aria-controls={panel}
                onClick={() => toggle(b.id)}
                className={`group flex min-h-[76px] w-full touch-manipulation select-none items-center gap-3.5 px-4 py-4 text-left transition-colors duration-150 focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-ink active:bg-neutral-100 sm:px-6 ${isOpen ? "" : "hover:bg-neutral-50"}`}
              >
                <span
                  aria-hidden
                  className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-[10px] border transition-colors duration-200 ${isOpen ? "border-ink/30 bg-white text-ink" : "border-line bg-neutral-50 text-neutral-600"}`}
                >
                  {b.mark ?? <span className="font-display text-[15px] font-semibold tabular-nums">{n + 1}</span>}
                </span>
                <span className="min-w-0 flex-1">
                  <span className="block font-display text-[19px] font-semibold leading-tight tracking-tight">{b.title}</span>
                  <span className="mt-1 block text-[15px] leading-snug text-neutral-600">{b.subtitle}</span>
                </span>
                <svg
                  aria-hidden
                  viewBox="0 0 20 20"
                  className={`h-5 w-5 shrink-0 transition-[transform,color] duration-200 ease-[cubic-bezier(0.23,1,0.32,1)] group-hover:text-ink ${isOpen ? "rotate-180 text-ink" : "text-neutral-500"}`}
                >
                  <path d="M5 7.5 10 12.5 15 7.5" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              </button>
            </h2>
            <div
              id={panel}
              role="region"
              aria-labelledby={head}
              inert={!isOpen}
              className={`grid ${isOpen ? "grid-rows-[1fr] opacity-100" : "grid-rows-[0fr] opacity-0"} ${
                animate
                  ? // enter a touch slower than exit
                    `transition-[grid-template-rows,opacity] ease-[cubic-bezier(0.23,1,0.32,1)] ${isOpen ? "duration-[220ms]" : "duration-[180ms]"}`
                  : ""
              }`}
            >
              {/* clip, not hidden: the form's sticky button still sticks to the screen inside an open box */}
              <div className="min-h-0 overflow-clip">
                <div className="px-4 pb-7 pt-1 sm:px-6">{b.children}</div>
              </div>
            </div>
          </section>
        );
      })}
    </div>
  );
}
