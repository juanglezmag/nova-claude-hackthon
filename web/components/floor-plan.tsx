"use client";

import { useEffect, useRef, useState } from "react";
import { SLOTS, fit, route, slotFor, type Slot } from "@/lib/floor-plan";

// Same motion as the conversation sheet: opens on the drawer curve, closes faster.
const OPEN = "duration-[400ms] ease-[cubic-bezier(0.32,0.72,0,1)]";
const CLOSE = "duration-200 ease-[cubic-bezier(0.23,1,0.32,1)]";

export interface PlanStand {
  n: number;
  name: string;
}

/** The counter on the aisle side and two stools in front of it, plus a shelf at the back of a back-row stand. */
function Furniture({ s }: { s: Slot }) {
  const cx = s.x + s.w / 2;
  const cy = s.y + s.h / 2;
  if (s.face === "b")
    return (
      <>
        <rect x={cx - 40} y={s.y + s.h - 24} width={80} height={14} className="fill-none stroke-neutral-600" />
        <circle cx={cx - 20} cy={s.y + s.h - 36} r={5} className="fill-none stroke-neutral-400" />
        <circle cx={cx + 20} cy={s.y + s.h - 36} r={5} className="fill-none stroke-neutral-400" />
        <rect x={s.x + s.w - 34} y={s.y + 8} width={26} height={40} className="fill-none stroke-neutral-400" />
      </>
    );
  const fx = s.face === "r" ? s.x + s.w - 24 : s.x + 10;
  const sx = s.face === "r" ? fx - 12 : fx + 26;
  return (
    <>
      <rect x={fx} y={cy - 30} width={14} height={60} className="fill-none stroke-neutral-600" />
      <circle cx={sx} cy={cy - 14} r={5} className="fill-none stroke-neutral-400" />
      <circle cx={sx} cy={cy + 14} r={5} className="fill-none stroke-neutral-400" />
    </>
  );
}

/** A round table with four chairs. */
function Table({ x, y }: { x: number; y: number }) {
  return (
    <g>
      <circle cx={x} cy={y} r={20} className="fill-none stroke-neutral-600" />
      {[
        [30, 0],
        [0, 30],
        [-30, 0],
        [0, -30],
      ].map(([dx, dy]) => (
        <circle key={`${dx},${dy}`} cx={x + dx} cy={y + dy} r={6} className="fill-none stroke-neutral-400" />
      ))}
    </g>
  );
}

const Column = ({ x, y }: { x: number; y: number }) => <rect x={x - 7} y={y - 7} width={14} height={14} className="fill-ink" />;

/** The hall drawn as an architect's floor plan, with every stand placed; the selected one in cobalt with the walk from the door. */
export function FloorPlan({ stands, selected }: { stands: PlanStand[]; selected: number | null }) {
  const placed = stands.filter((s) => slotFor(s.n));
  const target = selected ? slotFor(selected) : undefined;
  const sel = stands.find((s) => s.n === selected);
  return (
    <svg
      viewBox="0 0 1000 700"
      role="img"
      aria-label={sel ? `Floor plan of the hall. Stand ${sel.n}, ${sel.name}, is marked with the way from the entrance.` : "Floor plan of the hall with every stand."}
      className="block h-auto w-full min-w-[640px] rounded-lg border border-line bg-[#fdfdfb] font-sans sm:min-w-0"
    >
      <defs>
        <pattern id="fp-wall" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <line x1="0" y1="0" x2="0" y2="7" className="stroke-ink" strokeWidth="1.4" />
        </pattern>
        <pattern id="fp-stage" width="10" height="10" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <line x1="0" y1="0" x2="0" y2="10" className="stroke-neutral-300" />
        </pattern>
      </defs>

      {/* Grid axes */}
      {["A", "B", "C", "D"].map((a, i) => {
        const x = 230 + i * 180;
        return (
          <g key={a} className="fill-neutral-500 stroke-neutral-300">
            <line x1={x} y1={21} x2={x} y2={40} strokeDasharray="3 3" />
            <circle cx={x} cy={12} r={9} className="fill-white" />
            <text x={x} y={16} textAnchor="middle" fontSize={10} stroke="none">
              {a}
            </text>
          </g>
        );
      })}

      {/* Walls, cut by the main doors and two emergency exits */}
      <path d="M40 40H960V620H40Z M54 54V606H946V54Z" fill="url(#fp-wall)" fillRule="evenodd" className="stroke-ink" strokeWidth={1.5} />
      <rect x={456} y={604} width={88} height={18} className="fill-[#fdfdfb]" />
      <path d="M456 606 A44 44 0 0 1 500 650 M544 606 A44 44 0 0 0 500 650 M456 606 V650 M544 606 V650" className="fill-none stroke-neutral-600" />
      <rect x={38} y={200} width={18} height={50} className="fill-[#fdfdfb]" />
      <rect x={944} y={200} width={18} height={50} className="fill-[#fdfdfb]" />
      <path d="M54 200 A50 50 0 0 0 4 250 M946 200 A50 50 0 0 1 996 250" className="fill-none stroke-neutral-400" />
      <g fontSize={10} className="fill-neutral-500">
        <text x={66} y={228}>Emergency exit</text>
        <text x={934} y={228} textAnchor="end">
          Emergency exit
        </text>
      </g>

      {/* Stage, columns, networking tables, rooms */}
      <rect x={410} y={54} width={180} height={90} fill="url(#fp-stage)" className="stroke-neutral-600" />
      <rect x={445} y={80} width={110} height={28} className="fill-[#fdfdfb]" />
      <text x={500} y={99} textAnchor="middle" fontSize={13} fontWeight={600} className="fill-ink">
        Stage
      </text>
      <Column x={320} y={300} />
      <Column x={680} y={300} />
      <Column x={320} y={470} />
      <Column x={680} y={470} />
      <Table x={405} y={380} />
      <Table x={595} y={380} />
      <Table x={405} y={470} />
      <Table x={595} y={470} />
      <g fontSize={11} textAnchor="middle" className="fill-neutral-500">
        <text x={405} y={429}>Networking</text>
        <text x={595} y={429}>Coffee</text>
      </g>
      <path d="M54 520H200V606 M946 520H800V606" className="fill-none stroke-ink" strokeWidth={6} />
      <path d="M200 548 A28 28 0 0 1 172 520 M800 548 A28 28 0 0 0 828 520" className="fill-none stroke-neutral-400" />
      <g fontSize={12} textAnchor="middle" className="fill-neutral-500">
        <text x={120} y={568}>Toilets</text>
        <text x={873} y={568}>Cloakroom</text>
      </g>
      <rect x={250} y={548} width={130} height={34} className="fill-none stroke-neutral-600" />
      <text x={315} y={570} textAnchor="middle" fontSize={12} className="fill-ink">
        Check-in
      </text>

      {/* Stands */}
      {placed.map((st) => {
        const s = slotFor(st.n)!;
        const on = st.n === selected;
        return (
          <g key={st.n} opacity={selected && !on ? 0.5 : 1}>
            <rect
              x={s.x}
              y={s.y}
              width={s.w}
              height={s.h}
              className={on ? "fill-wash stroke-cobalt" : "fill-none stroke-neutral-600"}
              strokeWidth={on ? 2.5 : 1.2}
            />
            <Furniture s={s} />
            <circle cx={s.x + 16} cy={s.y + 16} r={11} className={on ? "fill-cobalt stroke-cobalt" : "fill-white stroke-neutral-600"} />
            <text x={s.x + 16} y={s.y + 20} textAnchor="middle" fontSize={12} fontWeight={600} className={on ? "fill-white" : "fill-ink"}>
              {st.n}
            </text>
            <text x={s.x + 32} y={s.y + 21} fontSize={st.name.length > (s.w === 150 ? 13 : 10) ? 11 : 13} fontWeight={600} className={on ? "fill-cobalt" : "fill-ink"}>
              {fit(st.name, s.w === 150 ? 16 : 12)}
            </text>
            <text x={s.x + 10} y={s.y + 42} fontSize={10} className="fill-neutral-500">
              {s.w === 150 ? "3 × 2.2 m" : "2.4 × 2 m"}
            </text>
          </g>
        );
      })}

      {target && (
        <path
          d={route(target)}
          className="fill-none stroke-cobalt"
          strokeWidth={3}
          strokeDasharray="9 5"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      )}

      {/* Entrance, overall dimension, scale bar, north */}
      <text x={500} y={672} textAnchor="middle" fontSize={13} fontWeight={600} className="fill-ink">
        Main entrance
      </text>
      <g className="stroke-neutral-400">
        <path d="M40 646H420 M40 640V652 M420 640V652" />
        <text x={230} y={639} textAnchor="middle" fontSize={10} stroke="none" className="fill-neutral-500">
          18.40 m
        </text>
      </g>
      <g transform="translate(800 650)" fontSize={10} className="fill-neutral-500">
        <rect width={40} height={6} className="fill-ink" />
        <rect x={40} width={40} height={6} className="fill-none stroke-ink" />
        <rect x={80} width={40} height={6} className="fill-ink" />
        <text y={22}>0</text>
        <text x={80} y={22} textAnchor="middle">
          4
        </text>
        <text x={120} y={22} textAnchor="end">
          6 m
        </text>
      </g>
      <g transform="translate(965 660)">
        <path d="M0 -22 L8 6 L0 0 L-8 6Z" className="fill-ink" />
        <text y={20} textAnchor="middle" fontSize={11} fontWeight={600} className="fill-ink">
          N
        </text>
      </g>
    </svg>
  );
}

/** The floor plan in a sheet: from the right on wide screens, from the bottom on phones. `selected` null shows every stand. */
export function FloorPlanSheet({
  stands,
  open,
  selected,
  onSelect,
  onClose,
}: {
  stands: PlanStand[];
  open: boolean;
  selected: number | null;
  onSelect: (n: number) => void;
  onClose: () => void;
}) {
  const panel = useRef<HTMLElement>(null);
  const closeBtn = useRef<HTMLButtonElement>(null);
  const opener = useRef<HTMLElement | null>(null);
  // Keep the last stand on screen while the sheet slides out.
  const [shown, setShown] = useState(selected);
  if (open && selected !== shown) setShown(selected);

  // Focus goes into the sheet on open and back to whatever opened it on close.
  useEffect(() => {
    if (open) {
      opener.current = document.activeElement as HTMLElement | null;
      closeBtn.current?.focus();
    } else if (opener.current) {
      opener.current.focus();
      opener.current = null;
    }
  }, [open]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") return onClose();
      // aria-modal: Tab stays inside the sheet.
      if (e.key !== "Tab" || !panel.current) return;
      const items = [...panel.current.querySelectorAll<HTMLElement>("button, a[href]")];
      if (!items.length) return;
      const first = items[0];
      const last = items[items.length - 1];
      const inside = panel.current.contains(document.activeElement);
      if (e.shiftKey && (document.activeElement === first || !inside)) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && (document.activeElement === last || !inside)) {
        e.preventDefault();
        first.focus();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  // On a phone the plan is wider than the screen: bring the selected stand to the middle.
  const scroller = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const el = scroller.current;
    const s = shown ? slotFor(shown) : undefined;
    if (!el || !open || el.scrollWidth <= el.clientWidth) return;
    const at = s ? ((s.x + s.w / 2) / 1000) * el.scrollWidth : el.scrollWidth / 2;
    el.scrollLeft = at - el.clientWidth / 2;
  }, [open, shown]);

  const st = stands.find((s) => s.n === shown);
  const slot = st ? slotFor(st.n) : undefined;

  return (
    <>
      <div
        aria-hidden
        onClick={onClose}
        className={`fixed inset-0 z-40 bg-ink/35 transition-opacity ${open ? `opacity-100 ${OPEN}` : `pointer-events-none opacity-0 ${CLOSE}`}`}
      />
      <section
        ref={panel}
        role="dialog"
        aria-modal="true"
        aria-labelledby="floor-plan-title"
        inert={!open}
        className={`fixed inset-x-0 bottom-0 z-50 flex h-[88dvh] flex-col rounded-t-xl border-t border-line bg-white text-ink motion-safe:transition-transform motion-reduce:transition-opacity ${open ? OPEN : `${CLOSE} motion-reduce:opacity-0`} sm:inset-y-0 sm:left-auto sm:right-0 sm:h-full sm:w-[min(720px,100%)] sm:rounded-none sm:border-l sm:border-t-0 ${
          open ? "translate-x-0 translate-y-0" : "translate-y-full sm:translate-x-full sm:translate-y-0"
        }`}
      >
        <header className="flex items-center gap-3 border-b border-line px-4 py-3 sm:px-5">
          <div className="min-w-0 flex-1">
            <h2 id="floor-plan-title" className="font-display text-lg font-semibold leading-tight tracking-tight">
              Floor plan
            </h2>
            <p className="text-[13px] text-neutral-500">Hall 1 · ground floor</p>
          </div>
          <button
            ref={closeBtn}
            type="button"
            aria-label="Close"
            onClick={onClose}
            className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border border-ink/15 transition-colors hover:border-ink/40"
          >
            ✕
          </button>
        </header>
        <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain px-4 pb-8 pt-4 sm:px-5">
          <div ref={scroller} className="-mx-4 overflow-x-auto px-4 sm:mx-0 sm:px-0">
            <FloorPlan stands={stands} selected={shown} />
          </div>
          {st && (
            <div className="mt-3 flex items-start gap-3 rounded-xl bg-wash px-4 py-3">
              <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-md bg-cobalt text-[13px] font-semibold text-white tabular-nums">
                {st.n}
              </span>
              <p className="text-[15px] leading-snug">
                <span className="font-semibold">{st.name}</span>
                {slot ? (
                  <>
                    {" "}
                    · {slot.where}
                    <span className="block text-[13px] text-neutral-500">Follow the dashed line from the main entrance.</span>
                  </>
                ) : (
                  <span className="block text-[13px] text-neutral-500">Not on the plan yet: ask at check-in.</span>
                )}
              </p>
            </div>
          )}
          <ul className="mt-3 grid gap-1.5 sm:grid-cols-2">
            {stands.map((s) => (
              <li key={s.n} className="min-w-0">
                <button
                  type="button"
                  aria-pressed={s.n === shown}
                  onClick={() => onSelect(s.n)}
                  className={`flex min-h-11 w-full min-w-0 items-center gap-2.5 rounded-lg border px-2.5 py-1.5 text-left text-[14px] transition-colors ${
                    s.n === shown ? "border-cobalt bg-wash" : "border-line hover:border-ink/30"
                  }`}
                >
                  <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-md bg-neutral-100 text-[12px] font-semibold tabular-nums">
                    {s.n}
                  </span>
                  <span className="truncate">{s.name}</span>
                </button>
              </li>
            ))}
          </ul>
          {stands.length > SLOTS.length && (
            <p className="mt-3 text-[13px] text-neutral-500">Stands past {SLOTS.length} are not drawn yet: ask at check-in.</p>
          )}
        </div>
      </section>
    </>
  );
}
