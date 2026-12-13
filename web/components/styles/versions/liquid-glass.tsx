"use client";

import { useCallback, useId, useState, useSyncExternalStore, type PointerEvent, type ReactNode } from "react";
import type { SampleMatch } from "../sample";
import type { Screen, ScreenProps, StyleVersion } from "../types";

// Liquid glass: clear, bright slabs that bend what is behind them at the edges, like a thick lens.
// The bend is an SVG displacement map used as a backdrop filter. Only Chromium draws it; Safari and Firefox get the same slab
// with a light blur and the bright rim. Text is dark ink on a white tint. Every wallpaper colour is light enough for ink on its own.
// Less transparency or more contrast asked for by the device: the slabs turn solid white and nothing is bent.

const INK = "text-[#0b1326]";
const SOFT = "text-[#26324d]";
const FOCUS = "focus-visible:outline-3 focus-visible:outline-offset-3 focus-visible:outline-[#0b1326]";
const PRESS = "motion-safe:transition-transform motion-safe:duration-150 motion-safe:ease-out motion-safe:active:scale-[0.98]";
const SOLID = "[@media(prefers-reduced-transparency:reduce)]:bg-white! [@media(prefers-reduced-transparency:reduce)]:[backdrop-filter:none]! contrast-more:bg-white! contrast-more:[backdrop-filter:none]!";

const BEZEL = 26; // how far from the edge the glass bends, in px
const BEND = 44; // the strongest bend, in px

/** Draws the lens: red and green say how far each pixel looks inwards. Strong at the rim, nothing in the middle. */
function lensMap(w: number, h: number, radius: number): string {
  const s = 0.5;
  const cw = Math.max(1, Math.round(w * s));
  const ch = Math.max(1, Math.round(h * s));
  const canvas = document.createElement("canvas");
  canvas.width = cw;
  canvas.height = ch;
  const ctx = canvas.getContext("2d");
  if (!ctx) return "";
  const img = ctx.createImageData(cw, ch);
  const r = Math.min(radius, w / 2, h / 2);
  const bezel = Math.min(BEZEL, w / 2, h / 2);
  for (let j = 0; j < ch; j++) {
    for (let i = 0; i < cw; i++) {
      const x = (i + 0.5) / s - w / 2;
      const y = (j + 0.5) / s - h / 2;
      const qx = Math.abs(x) - (w / 2 - r);
      const qy = Math.abs(y) - (h / 2 - r);
      const corner = qx > 0 && qy > 0;
      const len = Math.hypot(qx, qy) || 1;
      const inside = r - (corner ? len : Math.max(qx, qy)); // distance to the nearest edge
      const nx = corner ? qx / len : qx > qy ? 1 : 0;
      const ny = corner ? qy / len : qx > qy ? 0 : 1;
      const t = Math.min(1, Math.max(0, 1 - inside / bezel));
      const m = t * t * t;
      const k = (j * cw + i) * 4;
      img.data[k] = 128 - Math.sign(x) * nx * m * 127;
      img.data[k + 1] = 128 - Math.sign(y) * ny * m * 127;
      img.data[k + 2] = 128;
      img.data[k + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);
  return canvas.toDataURL();
}

const never = () => () => {};
const bends = () => /Chrom(e|ium)\//.test(navigator.userAgent);

/** The glass itself: goes first inside a `relative isolate` box and fills it. `thick` is for bars that float over text. */
function Glass({ radius, thick = false }: { radius: number; thick?: boolean }) {
  const id = `lens${useId().replace(/[^a-zA-Z0-9]/g, "")}`;
  const canBend = useSyncExternalStore(never, bends, () => false);
  const [lens, setLens] = useState<{ w: number; h: number; map: string } | null>(null);
  const measure = useCallback((el: HTMLSpanElement | null) => {
    if (!el) return;
    const ro = new ResizeObserver(() => {
      const w = el.offsetWidth;
      const h = el.offsetHeight;
      if (w && h) setLens({ w, h, map: lensMap(w, h, radius) });
    });
    ro.observe(el);
    return () => ro.disconnect();
  }, [radius]);
  const on = canBend && lens?.map;
  const round = { borderRadius: radius };
  return (
    <span aria-hidden ref={canBend ? measure : undefined} className="pointer-events-none absolute inset-0 -z-10 block" style={round}>
      {on && (
        <svg className="absolute h-0 w-0" colorInterpolationFilters="sRGB">
          <filter id={id} filterUnits="userSpaceOnUse" x="0" y="0" width={lens.w} height={lens.h}>
            <feImage href={lens.map} x="0" y="0" width={lens.w} height={lens.h} preserveAspectRatio="none" result="map" />
            <feDisplacementMap in="SourceGraphic" in2="map" scale={BEND * 2} xChannelSelector="R" yChannelSelector="G" />
          </filter>
        </svg>
      )}
      <span
        className={`absolute inset-0 ${thick ? "bg-white/60 [backdrop-filter:blur(7px)_var(--lens,blur(0px))_saturate(1.7)]" : "bg-white/35 [backdrop-filter:blur(1.5px)_var(--lens,blur(0px))_saturate(1.4)]"} ${SOLID}`}
        style={{ ...round, ...(on ? { "--lens": `url(#${id})` } : {}) } as React.CSSProperties}
      />
      {/* Depth: a soft inner glow and a shadow on the wallpaper. */}
      <span className="absolute inset-0 shadow-[inset_0_0_18px_rgba(255,255,255,.75),inset_0_-10px_22px_-14px_rgba(11,19,38,.35),0_18px_36px_-14px_rgba(11,19,38,.38),0_2px_5px_rgba(11,19,38,.12)]" style={round} />
      {/* The light on the rim. It turns with the pointer (see Frame). */}
      <span
        className="absolute inset-0"
        style={{
          ...round,
          padding: 1.75,
          background: "linear-gradient(var(--light,135deg), #fff 4%, rgba(255,255,255,.25) 34%, rgba(11,19,38,.16) 56%, rgba(255,255,255,.35) 74%, #fff 97%)",
          mask: "linear-gradient(#000 0 0) content-box exclude, linear-gradient(#000 0 0)",
        }}
      />
    </span>
  );
}

// Sharp circles, like the logo, in four light colours. They cross the edges of the slabs, so the bend is easy to see.
const CIRCLES = [
  { top: -70, left: "38%", size: 400, c: "#57b4ff" },
  { top: 150, left: "-32%", size: 360, c: "#ff8f6b" },
  { top: 380, left: "45%", size: 330, c: "#ffd04a" },
  { top: 620, left: "-18%", size: 400, c: "#5bd9ae" },
  { top: 860, left: "40%", size: 380, c: "#57b4ff" },
  { top: 1120, left: "-25%", size: 360, c: "#ff8f6b" },
  { top: 1360, left: "42%", size: 360, c: "#ffd04a" },
];

function Wallpaper() {
  return (
    <div aria-hidden className="pointer-events-none absolute inset-0 -z-10 overflow-hidden bg-[#e9f0fb]">
      {CIRCLES.map((o, i) => (
        <span key={i} className="absolute rounded-full @3xl:scale-150" style={{ top: o.top, left: o.left, width: o.size, height: o.size, background: o.c }} />
      ))}
    </div>
  );
}

function Frame({ children }: { children: ReactNode }) {
  // The light on every rim points away from the pointer. It sets one CSS variable, so nothing renders again.
  const turn = (e: PointerEvent<HTMLDivElement>) => {
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const b = e.currentTarget.parentElement?.getBoundingClientRect() ?? e.currentTarget.getBoundingClientRect();
    const x = (e.clientX - b.left) / b.width - 0.5;
    const y = (e.clientY - b.top) / b.height - 0.5;
    e.currentTarget.style.setProperty("--light", `${Math.round(135 + x * 70 - y * 50)}deg`);
  };
  return (
    <div onPointerMove={turn} className={`relative isolate flex min-h-full flex-col overflow-x-clip font-sans ${INK}`}>
      <Wallpaper />
      <div className="mx-auto flex w-full max-w-5xl flex-1 flex-col gap-4 px-4 pt-6 @3xl:gap-5 @3xl:px-8 @3xl:pt-10">{children}</div>
    </div>
  );
}

function Slab({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <section className={`relative isolate rounded-[28px] p-5 @3xl:p-6 ${className}`}><Glass radius={28} />{children}</section>;
}

function SlabButton({ children, onClick, className = "" }: { children: ReactNode; onClick: () => void; className?: string }) {
  return <button onClick={onClick} className={`relative isolate block w-full rounded-[28px] p-5 text-left ${PRESS} ${FOCUS} ${className}`}><Glass radius={28} />{children}</button>;
}

/** A capsule that floats at the bottom: the one thing to do next. The page scrolls under it. */
function Dock({ children }: { children: ReactNode }) {
  return <div className="sticky bottom-4 z-20 mt-auto w-full pb-0 pt-2 @3xl:mx-auto @3xl:max-w-lg">{children}<div aria-hidden className="h-4" /></div>;
}

function TopBar({ label, to, go, score }: { label: string; to: Screen; go: ScreenProps["go"]; score: number }) {
  return (
    <div className="sticky top-4 z-20 flex items-center justify-between gap-3">
      <button onClick={() => go(to)} className={`relative isolate inline-flex min-h-12 items-center gap-2 rounded-full pl-4 pr-5 text-[15px] font-semibold ${PRESS} ${FOCUS}`}><Glass radius={24} thick /><Arrow back />{label}</button>
      <span className="relative isolate inline-flex min-h-12 items-center rounded-full px-5"><Glass radius={24} thick /><Score n={score} /></span>
    </div>
  );
}

function Arrow({ back = false }: { back?: boolean }) {
  return <svg aria-hidden viewBox="0 0 20 20" className={`h-5 w-5 shrink-0 ${back ? "rotate-180" : ""}`} fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round"><path d="M7.5 4l6 6-6 6" /></svg>;
}

function Score({ n }: { n: number }) {
  return <span className="shrink-0 whitespace-nowrap text-xl font-bold tabular-nums">{n}<span className={`text-sm font-medium ${SOFT}`}>/100</span></span>;
}

function Status({ s }: { s: string }) {
  const yes = s === "Confirmed" || s === "Accepted";
  return (
    <span className={`inline-flex min-h-7 shrink-0 items-center gap-1.5 whitespace-nowrap rounded-full px-3 text-[13px] font-semibold ${yes ? "bg-[#0b1326] text-white" : "bg-white text-[#0b1326] ring-1 ring-inset ring-[#0b1326]/25"}`}>
      {yes && <svg aria-hidden viewBox="0 0 12 12" className="h-3 w-3" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M2 6.5l2.5 2.5L10 3.5" /></svg>}
      {s}
    </span>
  );
}

function Title({ children, sub }: { children: ReactNode; sub: string }) {
  return (
    <header className="space-y-1.5 px-1 pt-1">
      <h3 className="text-[2.5rem] font-bold leading-[1.02] tracking-[-0.03em] @3xl:text-6xl">{children}</h3>
      <p className="max-w-[40ch] text-[17px] font-medium leading-snug">{sub}</p>
    </header>
  );
}

function Label({ children }: { children: ReactNode }) {
  return <h4 className={`text-[15px] font-semibold ${SOFT}`}>{children}</h4>;
}

function Ask({ title, text }: { title: string; text: string }) {
  return <Slab className="space-y-2"><Label>{title}</Label><p className="text-2xl font-semibold leading-tight tracking-[-0.015em]">{text}</p></Slab>;
}

function Why({ title, items }: { title: string; items: string[] }) {
  return (
    <Slab className="space-y-2">
      <Label>{title}</Label>
      <ul className="divide-y divide-[#0b1326]/15 text-[17px] font-medium leading-snug">{items.map((w) => <li key={w} className="py-2.5 last:pb-0">{w}</li>)}</ul>
    </Slab>
  );
}

function Gauge({ label, n }: { label: string; n: number }) {
  return (
    <div className="min-w-0 flex-1 space-y-2">
      <p className="text-[15px] font-semibold">{label}</p>
      <span role="img" aria-label={`${n} out of 5`} className="flex gap-1">{[1, 2, 3, 4, 5].map((i) => <span key={i} className={`h-2.5 flex-1 rounded-full border border-[#0b1326] ${i <= n ? "bg-[#0b1326]" : "bg-white/40"}`} />)}</span>
    </div>
  );
}

function Results({ data, go }: ScreenProps) {
  const { seeker } = data;
  const [first, ...rest] = seeker.matches;
  const card = (m: SampleMatch, lead = false) => (
    <SlabButton key={m.id} onClick={() => go("match")} className={lead ? "@3xl:row-span-2 @3xl:flex @3xl:flex-col @3xl:justify-between @3xl:p-8" : ""}>
      <span className="flex items-start justify-between gap-4">
        <span className="min-w-0">
          <span className={`block font-bold leading-tight tracking-[-0.02em] ${lead ? "text-[1.7rem] @3xl:text-5xl" : "text-2xl"}`}>{m.company}</span>
          <span className={`mt-1 block text-base font-medium leading-snug ${SOFT}`}>{m.role}</span>
        </span>
        <Score n={m.score} />
      </span>
      {m.meeting && (
        <span className={`mt-5 flex flex-wrap items-end justify-between gap-x-3 gap-y-2 ${lead ? "@3xl:mt-14" : ""}`}>
          <span><span className={`block font-bold leading-none tracking-[-0.03em] tabular-nums ${lead ? "text-5xl @3xl:text-7xl" : "text-3xl"}`}>{m.meeting.time}</span><span className="mt-1.5 block text-base font-medium">{m.meeting.day} · {m.meeting.place}</span></span>
          <Status s={m.meeting.status} />
        </span>
      )}
    </SlabButton>
  );
  return (
    <Frame>
      <Title sub={`Your agent had ${seeker.conversations} conversations at ${data.event}.`}>{seeker.matches.length} worth meeting</Title>
      <div className="grid gap-4 @3xl:grid-cols-[1.35fr_1fr] @3xl:gap-5">{card(first, true)}{rest.map((m) => card(m))}</div>
      <Slab className="space-y-1.5">
        <Label>Your agent said no for you</Label>
        {seeker.saidNo.map((n) => <p key={n.company} className="text-base font-medium leading-snug"><b className="font-bold">{n.company}.</b> {n.reason}</p>)}
      </Slab>
      {first.meeting && (
        <Dock>
          <button onClick={() => go("match")} className={`relative isolate flex min-h-16 w-full items-center gap-3 rounded-full py-2 pl-6 pr-5 text-left ${PRESS} ${FOCUS}`}>
            <Glass radius={32} thick />
            <span className="text-2xl font-bold tracking-[-0.02em] tabular-nums">{first.meeting.time}</span>
            <span className="min-w-0 flex-1 leading-tight"><span className="block text-[13px] font-semibold">Next meeting</span><span className="block text-[15px] font-semibold">{first.company}</span></span>
            <Arrow />
          </button>
        </Dock>
      )}
    </Frame>
  );
}

function Match({ data, go }: ScreenProps) {
  const m = data.seeker.matches[0];
  return (
    <Frame>
      <TopBar label="Back to results" to="results" go={go} score={m.score} />
      <Title sub={m.role}>{m.company}</Title>
      <div className="grid gap-4 pb-6 @3xl:grid-cols-2 @3xl:items-start @3xl:gap-5">
        <div className="space-y-4 @3xl:space-y-5">
          {m.meeting && (
            <Slab>
              <div className="flex flex-wrap items-end justify-between gap-3">
                <div><p className="text-7xl font-bold leading-none tracking-[-0.04em] tabular-nums @3xl:text-8xl">{m.meeting.time}</p><p className="mt-2 text-xl font-semibold">{m.meeting.day} · {m.meeting.place}</p></div>
                <Status s={m.meeting.status} />
              </div>
            </Slab>
          )}
          <Slab className="flex gap-5"><Gauge label="Good for you" n={m.goodForYou} /><Gauge label="Good for them" n={m.goodForThem} /></Slab>
        </div>
        <div className="space-y-4 @3xl:space-y-5"><Ask title="Ask them first" text={m.ask} /><Why title="Why you fit" items={m.why} /></div>
      </div>
    </Frame>
  );
}

function Shortlist({ data, go }: ScreenProps) {
  const r = data.recruiter;
  const stats = [[r.talked, "Candidates talked to"], [r.goodFits, "Good fits"], [r.meetings, "Meetings"], [r.waiting, "Waiting for you"]] as const;
  const next = r.candidates.find((c) => c.status === "Needs your answer");
  return (
    <Frame>
      <Title sub={`${r.role} · ${data.event}`}>{r.company}</Title>
      <Slab>
        <dl className="grid grid-cols-2 gap-x-5 gap-y-5 @3xl:grid-cols-4">
          {stats.map(([n, label]) => <div key={label} className="flex flex-col-reverse justify-end gap-1"><dt className="text-[15px] font-semibold leading-snug">{label}</dt><dd className="text-5xl font-bold leading-none tracking-[-0.03em] tabular-nums">{n}</dd></div>)}
        </dl>
      </Slab>
      <ul className="grid gap-4 @3xl:grid-cols-2 @3xl:gap-5">
        {r.candidates.map((c) => (
          <li key={c.id}>
            <SlabButton onClick={() => go("brief")} className="h-full">
              <span className="flex items-start justify-between gap-4">
                <span className="min-w-0"><span className="block text-2xl font-bold leading-tight tracking-[-0.02em]">{c.name}</span><span className={`mt-1 block text-base font-medium leading-snug ${SOFT}`}>{c.headline}</span></span>
                <Score n={c.score} />
              </span>
              <span className="mt-4 flex flex-wrap items-center gap-3"><Status s={c.status} />{c.time && <span className="text-lg font-bold tabular-nums">{c.time}</span>}</span>
            </SlabButton>
          </li>
        ))}
      </ul>
      {next && (
        <Dock>
          <button onClick={() => go("brief")} className={`relative isolate flex min-h-16 w-full items-center gap-3 rounded-full py-2 pl-6 pr-5 text-left ${PRESS} ${FOCUS}`}>
            <Glass radius={32} thick />
            <span className="min-w-0 flex-1 leading-tight"><span className="block text-[13px] font-semibold">Needs your answer</span><span className="block text-lg font-bold">{next.name}</span></span>
            <Score n={next.score} />
            <Arrow />
          </button>
        </Dock>
      )}
    </Frame>
  );
}

function Brief({ data, go }: ScreenProps) {
  const c = data.recruiter.candidates[1];
  const btn = `min-h-12 flex-1 rounded-full px-5 text-[17px] font-semibold ${PRESS} ${FOCUS}`;
  return (
    <Frame>
      <TopBar label="Back to the list" to="shortlist" go={go} score={c.score} />
      <Title sub={c.headline}>{c.name}</Title>
      <div className="grid gap-4 @3xl:grid-cols-2 @3xl:items-start @3xl:gap-5">
        <Ask title="A first question" text={c.ask} />
        <div className="space-y-4 @3xl:space-y-5">
          <Why title="Why they fit" items={c.why} />
          <Slab className="space-y-1.5"><Label>Worth checking</Label><p className="text-[17px] font-medium leading-snug">{c.check}</p></Slab>
        </div>
      </div>
      <Dock>
        <div role="group" aria-label="Your answer" className="relative isolate flex gap-2 rounded-full p-2">
          <Glass radius={32} thick />
          <button onClick={() => go("shortlist")} className={`${btn} bg-[#0b1326] text-white hover:bg-[#26324d]`}>Accept</button>
          <button onClick={() => go("shortlist")} className={`${btn} hover:bg-white/60`}>Decline</button>
        </div>
      </Dock>
    </Frame>
  );
}

const liquidGlass: StyleVersion = {
  slug: "liquid-glass",
  name: "Liquid glass",
  idea: "Clear, thick glass that bends the colours behind its edges, with the next step floating in a capsule.",
  differences: ["Slabs work like lenses: edges bend what is behind them (Chrome and Edge only)", "The light on the rims moves with the pointer", "The next action floats at the bottom while the page scrolls under it"],
  screens: { results: Results, match: Match, shortlist: Shortlist, brief: Brief },
};
export default liquidGlass;
