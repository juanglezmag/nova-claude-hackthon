"use client";

import { useState } from "react";
import { VERSIONS } from "./registry";
import { SAMPLE } from "./sample";
import { SCREENS, type Screen, type StyleVersion } from "./types";

type Size = "phone" | "laptop";

/** The same screen in every version, side by side (#356). Sample data only: it calls no API and changes nothing in the app. */
export function CompareView() {
  const [screen, setScreen] = useState<Screen>("results");
  const [size, setSize] = useState<Size>("phone");
  const built = VERSIONS.filter((v) => !v.soon);
  const [off, setOff] = useState<string[]>([]);
  const shown = built.filter((v) => !off.includes(v.slug));
  const missing = VERSIONS.filter((v) => v.soon);

  return (
    <div className="space-y-6">
      <div className="space-y-2">
        <h1 className="font-display text-4xl font-bold tracking-tight">Compare styles</h1>
        <p className="max-w-[65ch] text-neutral-600">The same screens and the same invented people in every style. Tap inside a frame to move around it. The real app does not change.</p>
      </div>

      <div className="flex flex-wrap items-end gap-x-8 gap-y-4">
        {(["Job seeker", "Recruiter"] as const).map((side) => (
          <Group key={side} label={side}>
            {SCREENS.filter((s) => s.side === side).map((s) => <Pick key={s.id} on={screen === s.id} onClick={() => setScreen(s.id)}>{s.label}</Pick>)}
          </Group>
        ))}
        <Group label="Size">
          <Pick on={size === "phone"} onClick={() => setSize("phone")}>Phone</Pick>
          <Pick on={size === "laptop"} onClick={() => setSize("laptop")}>Laptop</Pick>
        </Group>
      </div>

      <Group label={`Styles (${shown.length} of ${built.length})`}>
        {built.map((v) => (
          <Pick key={v.slug} on={!off.includes(v.slug)} onClick={() => setOff((o) => (o.includes(v.slug) ? o.filter((x) => x !== v.slug) : [...o, v.slug]))}>{v.name}</Pick>
        ))}
        {off.length > 0 && <button onClick={() => setOff([])} className="min-h-11 px-2 text-[15px] underline underline-offset-4">Show all</button>}
      </Group>

      {/* Wider than the page column, so several frames fit next to each other. */}
      <div className="relative left-1/2 w-screen -translate-x-1/2">
        <ul className={size === "phone" ? "flex snap-x scroll-px-4 gap-6 overflow-x-auto px-4 pb-6 sm:scroll-px-6 sm:px-6" : "mx-auto max-w-[1180px] space-y-12 px-4 sm:px-6"}>
          {shown.map((v) => <Frame key={`${v.slug}-${screen}`} v={v} start={screen} size={size} />)}
        </ul>
      </div>
      {shown.length === 0 && <p className="text-neutral-600">Pick at least one style.</p>}
      {missing.length > 0 && <p className="text-sm text-neutral-500">Not built yet: {missing.map((v) => v.name).join(", ")}.</p>}
    </div>
  );
}

function Frame({ v, start, size }: { v: StyleVersion; start: Screen; size: Size }) {
  const [screen, setScreen] = useState<Screen>(start); // remounted by its key when another screen is picked above
  const View = v.screens[screen];
  return (
    <li className={size === "phone" ? "w-[min(375px,calc(100vw-2rem))] shrink-0 snap-start space-y-4" : "space-y-4"}>
      <div className="space-y-1">
        <h2 className="text-xl font-semibold">{v.name}</h2>
        <p className="text-[15px] text-neutral-600">{v.idea}</p>
      </div>
      {/* `@container`: a version adapts to its frame, not to the window. `isolate` and `contain` keep it inside. */}
      <div key={screen} role="region" aria-label={`${v.name}, sample screen`} tabIndex={0} className={`@container relative isolate overflow-y-auto overflow-x-hidden rounded-2xl border border-ink/20 [contain:paint] ${size === "phone" ? "h-[720px]" : "h-[760px]"}`}>
        <View data={SAMPLE} go={setScreen} />
      </div>
      <ul className="list-disc space-y-1 pl-5 text-[15px] text-neutral-700">{v.differences.map((d) => <li key={d}>{d}</li>)}</ul>
    </li>
  );
}

function Group({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div role="group" aria-label={label} className="space-y-1.5">
      <p className="text-sm font-medium text-neutral-600">{label}</p>
      <div className="flex flex-wrap gap-2">{children}</div>
    </div>
  );
}

function Pick({ on, onClick, children }: { on: boolean; onClick: () => void; children: React.ReactNode }) {
  return (
    <button aria-pressed={on} onClick={onClick} className={`min-h-11 rounded-lg border px-3.5 text-[15px] font-medium transition-colors duration-150 ${on ? "border-ink bg-ink text-white" : "border-ink/20 bg-white text-ink hover:border-ink/50"}`}>
      {children}
    </button>
  );
}
