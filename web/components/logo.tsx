"use client";

import { useId } from "react";

/**
 * The Beforehand mark: two agents, two circles, and the place where they meet filled in.
 * Strokes take the text colour; `accent` fills the intersection (the double yes).
 */
export function Logo({ className = "h-6 w-auto", accent = "var(--color-cobalt)" }: { className?: string; accent?: string }) {
  const id = useId().replace(/:/g, "");
  return (
    <svg viewBox="0 0 37 26" fill="none" aria-hidden className={className}>
      <defs>
        <clipPath id={`${id}c`}>
          <circle cx="13" cy="13" r="10.5" />
        </clipPath>
      </defs>
      <circle cx="24" cy="13" r="10.5" fill={accent} clipPath={`url(#${id}c)`} />
      <circle cx="13" cy="13" r="10.5" stroke="currentColor" strokeWidth="2.6" />
      <circle cx="24" cy="13" r="10.5" stroke="currentColor" strokeWidth="2.6" />
    </svg>
  );
}
