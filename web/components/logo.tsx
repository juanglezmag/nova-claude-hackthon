/**
 * The Beforehand mark: two speech bubbles linked like a chain, one per agent.
 * The left bubble takes the text colour; `accent` colours the right one.
 */
export function Logo({ className = "h-6 w-auto", accent = "var(--color-cobalt)" }: { className?: string; accent?: string }) {
  return (
    <svg viewBox="0 0 52 39" fill="none" strokeWidth="5" strokeLinejoin="round" aria-hidden className={className}>
      <path d="M13.9 29.28 6.5 33.5 7.61 24A12 12 0 1 1 13.9 29.28Z" stroke="currentColor" />
      <path d="M38.1 29.28 45.5 33.5 44.39 24A12 12 0 1 0 38.1 29.28Z" stroke={accent} />
      {/* The left bubble passes back over the right one: that is the link. */}
      <path d="M28.88 23.07A12 12 0 0 1 22.1 29.28" stroke="currentColor" />
    </svg>
  );
}
