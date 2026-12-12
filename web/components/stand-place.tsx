"use client";

import { useCallback, useState } from "react";
import { createPortal } from "react-dom";
import { getAttendees, type Attendee } from "@/lib/api";
import { useLoad } from "@/lib/use-load";
import { partnerFor } from "@/lib/partners";
import { byCompany, standNumber } from "@/lib/stands";
import { FloorPlanSheet, type PlanStand } from "@/components/floor-plan";

/** The floor plan's stands: number and name, one per company, as the fair page lists them. */
export function planStands(stands: Attendee[]): PlanStand[] {
  return byCompany(stands).map(([company], i) => ({ n: i + 1, name: partnerFor(company)?.name ?? company }));
}

export function PinIcon() {
  return (
    <svg aria-hidden viewBox="0 0 24 24" className="h-3.5 w-3.5 shrink-0 fill-none stroke-current" strokeWidth={2.2}>
      <path d="M12 21s-7-6.2-7-11a7 7 0 0 1 14 0c0 4.8-7 11-7 11z" />
      <circle cx="12" cy="10" r="2.5" />
    </svg>
  );
}

/** A meeting's place. At a company's stand ("Stand 2 · Prosper") it opens the fair's floor plan with that stand marked,
 * the same plan as the fair page; any other place is plain text. */
export function StandPlace({ place }: { place: string }) {
  const n = standNumber(place);
  const [mounted, setMounted] = useState(false);
  const [open, setOpen] = useState(false);
  const close = useCallback(() => setOpen(false), []);
  if (n === null) return <span className="break-words">{place}</span>;

  function show() {
    setMounted(true);
    // Mounted closed first, so the sheet slides in as it does on the fair page.
    requestAnimationFrame(() => requestAnimationFrame(() => setOpen(true)));
  }

  return (
    <>
      <button
        type="button"
        onClick={show}
        aria-label={`${place}: show it on the floor plan`}
        className="-mx-1 -my-2 inline-flex min-w-0 items-center gap-1 rounded px-1 py-2 text-left font-medium text-cobalt underline decoration-cobalt/30 underline-offset-[3px] transition-colors hover:decoration-cobalt"
      >
        <PinIcon />
        <span className="break-words">{place}</span>
      </button>
      {/* On <body>, not inside the card that opened it: no inherited colour or focus style, no stacking context. */}
      {mounted && createPortal(<StandPlan n={n} open={open} onClose={close} />, document.body)}
    </>
  );
}

function StandPlan({ n, open, onClose }: { n: number; open: boolean; onClose: () => void }) {
  const load = useCallback(() => getAttendees(), []);
  const { data } = useLoad(load, "Could not load the floor plan.");
  const [selected, setSelected] = useState(n);
  const stands = data ? planStands(data.filter((a) => a.is_stand)) : [{ n, name: `Stand ${n}` }];
  return <FloorPlanSheet stands={stands} open={open} selected={selected} onSelect={setSelected} onClose={onClose} />;
}
