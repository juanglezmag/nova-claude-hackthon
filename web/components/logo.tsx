"use client";

import { useId } from "react";

// Two agents (a head with eyes and an antenna each) joined; the part they share is filled in: the double yes.
const LEFT = { x: 2.5, y: 7.5, w: 21, h: 20 };
const RIGHT = { x: 17.5, y: 7.5, w: 21, h: 20 };
const RX = 6.5;
const CENTRES = [11.2, 29.8];

/** The Beforehand mark. Lines take the text colour; `accent` fills where the two agents overlap. */
export function Logo({ className = "h-7 w-auto", accent = "var(--color-cobalt)" }: { className?: string; accent?: string }) {
  const id = useId().replace(/:/g, "");
  return (
    <svg viewBox="0 0 41 29" fill="none" aria-hidden className={className}>
      <defs>
        <clipPath id={`${id}c`}>
          <rect x={LEFT.x} y={LEFT.y} width={LEFT.w} height={LEFT.h} rx={RX} />
        </clipPath>
      </defs>
      <rect x={RIGHT.x} y={RIGHT.y} width={RIGHT.w} height={RIGHT.h} rx={RX} fill={accent} clipPath={`url(#${id}c)`} />
      <g stroke="currentColor" strokeWidth="2.4">
        <rect x={LEFT.x} y={LEFT.y} width={LEFT.w} height={LEFT.h} rx={RX} />
        <rect x={RIGHT.x} y={RIGHT.y} width={RIGHT.w} height={RIGHT.h} rx={RX} />
        {CENTRES.map((cx) => (
          <path key={cx} d={`M${cx} 7.5 V3.2`} strokeLinecap="round" />
        ))}
      </g>
      <g fill="currentColor">
        {CENTRES.map((cx) => (
          <g key={cx}>
            <circle cx={cx} cy="2.5" r="1.75" />
            <circle cx={cx - 2.7} cy="17.6" r="1.65" />
            <circle cx={cx + 2.7} cy="17.6" r="1.65" />
          </g>
        ))}
      </g>
    </svg>
  );
}
