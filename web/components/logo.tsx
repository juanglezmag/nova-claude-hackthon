"use client";

import { useId } from "react";

// Two speech bubbles chained like links, one per agent. Each passes over the other once:
// the cobalt one on top, the ink one at the bottom, with a gap where the lower one runs under.
const LEFT = "M13.93 28.88 L6 33 L8.61 24 A12 12 0 1 1 13.93 28.88 Z";
const RIGHT = "M38.07 28.88 L46 33 L43.39 24 A12 12 0 1 0 38.07 28.88 Z";
const RIGHT_OVER = "M22.61 12 A12 12 0 0 1 30.92 6.18";
const LEFT_OVER = "M29.39 24 A12 12 0 0 1 21.08 29.82";

/** The Beforehand mark. The left bubble takes the text colour; `accent` colours the right one. */
export function Logo({ className = "h-6 w-auto", accent = "var(--color-cobalt)" }: { className?: string; accent?: string }) {
  const id = useId().replace(/:/g, "");
  return (
    <svg viewBox="0 0 52 40" fill="none" aria-hidden className={className}>
      <defs>
        <mask id={`${id}l`} maskUnits="userSpaceOnUse" x="0" y="0" width="52" height="40">
          <rect width="52" height="40" fill="#fff" />
          <path d={RIGHT_OVER} stroke="#000" strokeWidth="10.2" />
        </mask>
        <mask id={`${id}r`} maskUnits="userSpaceOnUse" x="0" y="0" width="52" height="40">
          <rect width="52" height="40" fill="#fff" />
          <path d={LEFT_OVER} stroke="#000" strokeWidth="10.2" />
        </mask>
      </defs>
      <g strokeWidth="5" strokeLinejoin="round">
        <path d={LEFT} stroke="currentColor" mask={`url(#${id}l)`} />
        <path d={RIGHT} stroke={accent} mask={`url(#${id}r)`} />
        <path d={RIGHT_OVER} stroke={accent} />
        <path d={LEFT_OVER} stroke="currentColor" />
      </g>
    </svg>
  );
}
