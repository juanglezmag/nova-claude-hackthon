import { Glass } from "@/components/glass";

/**
 * What fills the screen to the left and right of the page: the logo's two circles, large, and a pane of glass behind the
 * content that bends them at its edges. Fixed, so it is drawn once and never while the page scrolls.
 * Wide screens only. Widths: `.sides` and `.pane` in globals.css.
 */
export function Sides() {
  return (
    <div aria-hidden className="sides pointer-events-none fixed inset-0 -z-10 overflow-hidden">
      <Circles className="left-0" />
      <Circles className="right-0 rotate-180" />
      <div className="pane absolute -inset-y-16 left-1/2 w-full -translate-x-1/2">
        <Glass radius={44} blur={2} tint="bg-[linear-gradient(90deg,rgb(255_255_255/25%),rgb(255_255_255/88%)_44px,rgb(255_255_255/88%)_calc(100%-44px),rgb(255_255_255/25%))]" />
      </div>
    </div>
  );
}

function Circles({ className }: { className: string }) {
  return (
    <svg viewBox="0 0 400 900" preserveAspectRatio="xMinYMid slice" className={`absolute top-0 h-full w-[44vh] ${className}`}>
      <circle cx="40" cy="215" r="330" fill="#c6d0ff" />
      <circle cx="40" cy="685" r="330" fill="#a3b3ff" />
      {/* Where they meet, as in the logo. */}
      <path d="M-191.7 450A330 330 0 0 1 271.7 450A330 330 0 0 1 -191.7 450Z" fill="#1f3bff" />
    </svg>
  );
}
