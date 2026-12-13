"use client";

import type { ReactNode } from "react";
import type { SampleCandidate, SampleMatch } from "../sample";
import type { Screen, ScreenProps, StyleVersion } from "../types";

// Glass: translucent panes over a still scene of a fair hall seen out of focus.
// Glass is used only for what floats (header, meeting card, action bar). Everything else is a flat dark card, so blur is never nested.
//
// Contrast, measured on the worst backgrounds of the scene (pane tint rgb(8 22 38) at 70%):
//  - brightest case, white behind the pane: white text 6.6:1, muted text #dbe6f0 5.2:1
//  - darkest case, the navy base #0a1a2c behind the pane: white text about 16:1, muted text about 12:1
// Without backdrop-filter, or when the device asks for less transparency, panes are the solid #12263c (white 14:1, muted 11:1).

const MUTED = "text-[#dbe6f0]";
const FOCUS = "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white";
const SOLID = "bg-[#12263c]";

const GLASS = [
  "relative border border-white/25 border-t-white/60 text-white",
  SOLID,
  "shadow-[inset_0_1px_0_rgba(255,255,255,.5),inset_0_0_28px_rgba(255,255,255,.07),0_14px_34px_rgba(2,10,20,.45)]",
  "supports-[backdrop-filter:blur(1px)]:bg-[rgba(8,22,38,.7)] supports-[backdrop-filter:blur(1px)]:backdrop-blur-xl supports-[backdrop-filter:blur(1px)]:backdrop-saturate-150",
  "[@media(prefers-reduced-transparency:reduce)]:bg-[#12263c]! [@media(prefers-reduced-transparency:reduce)]:backdrop-blur-none! [@media(prefers-reduced-transparency:reduce)]:backdrop-saturate-100!",
].join(" ");

// A flat card: tinted, no blur, so it can sit in a list without blur inside blur.
const FLAT = "border border-white/15 border-t-white/30 bg-[rgba(8,22,38,.82)] text-white shadow-[inset_0_1px_0_rgba(255,255,255,.18)]";

const BTN = `inline-flex min-h-11 items-center justify-center gap-2 rounded-full px-5 text-[15px] font-semibold ${FOCUS}`;
const PRIMARY = `${BTN} bg-[#ffc15e] text-[#1a0f00] hover:bg-[#ffd488] motion-safe:transition-colors`;
const SECONDARY = `${BTN} border border-white/50 bg-white/10 text-white hover:bg-white/20 motion-safe:transition-colors`;

function Scene() {
  const stands = [8, 24, 41, 58, 75];
  const lights = [6, 17, 28, 39, 50, 61, 72, 83, 93];
  return (
    <div aria-hidden className="pointer-events-none absolute inset-0 -z-10 overflow-hidden bg-[#0a1a2c]">
      {/* Two big overlapping circles, like the logo, repeated down the page so tall content keeps its colour. */}
      {[0, 1].map((k) => (
        <div key={k} className="absolute inset-x-0 mix-blend-screen" style={{ top: k === 0 ? "-4%" : "52%", height: "48%" }}>
          <div className="absolute left-[-18%] top-0 aspect-square w-[78%] max-w-[760px] rounded-full bg-[#f59e3b] opacity-80 blur-2xl" />
          <div className="absolute right-[-22%] top-[14%] aspect-square w-[78%] max-w-[760px] rounded-full bg-[#1fb5ae] opacity-80 blur-2xl" />
        </div>
      ))}
      {/* Stands out of focus along the bottom of each hall. */}
      {[0, 1].map((k) => (
        <div key={k} className="absolute inset-x-0" style={{ top: k === 0 ? "30%" : "80%" }}>
          {stands.map((l, i) => (
            <div key={l} className="absolute rounded-md border border-white/20 bg-white/10 blur-sm" style={{ left: `${l}%`, top: `${(i % 2) * 14}px`, width: "14%", height: `${70 + (i % 3) * 18}px` }} />
          ))}
          {lights.map((l, i) => (
            <div key={l} className="absolute h-3 w-3 rounded-full bg-white/70 blur-[3px]" style={{ left: `${l}%`, top: `${-150 + (i % 3) * 12}px` }} />
          ))}
        </div>
      ))}
      <div className="absolute inset-0 bg-gradient-to-b from-[#0a1a2c]/30 via-transparent to-[#0a1a2c]/40" />
    </div>
  );
}

function Frame({ children }: { children: ReactNode }) {
  return (
    <div className="relative isolate min-h-full overflow-x-clip text-white">
      <Scene />
      {children}
    </div>
  );
}

function Header({ title, sub, back, side }: { title: string; sub?: string; back?: { label: string; to: Screen; go: ScreenProps["go"] }; side?: ReactNode }) {
  return (
    <header className={`${GLASS} sticky top-0 z-20 mx-3 mt-3 rounded-2xl px-4 py-3 @2xl:mx-6 @2xl:mt-5 @2xl:px-6 @2xl:py-4`}>
      <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-1">
        <div className="min-w-0">
          {back && (
            <button onClick={() => back.go(back.to)} className={`-ml-2 inline-flex min-h-11 items-center gap-1 rounded-full px-2 text-[15px] font-medium underline decoration-white/50 underline-offset-4 ${FOCUS}`}>
              <span aria-hidden>&larr;</span> {back.label}
            </button>
          )}
          <h3 className="font-display text-2xl font-bold tracking-tight @2xl:text-3xl">{title}</h3>
          {sub && <p className={`text-[15px] ${MUTED}`}>{sub}</p>}
        </div>
        {side}
      </div>
    </header>
  );
}

function Initials({ name }: { name: string }) {
  const t = name.split(" ").map((w) => w[0]).slice(0, 2).join("");
  return <span aria-hidden className="grid h-11 w-11 shrink-0 place-items-center rounded-full bg-gradient-to-br from-[#ffc15e] to-[#5eead4] text-sm font-bold text-[#06141f] shadow-[inset_0_1px_0_rgba(255,255,255,.7)]">{t}</span>;
}

function Chip({ status }: { status: string }) {
  const good = status === "Confirmed" || status === "Accepted";
  const ask = status === "Needs your answer";
  const tone = good ? "bg-[#bff5d0] text-[#052e16]" : ask ? "bg-[#ffd488] text-[#2a1600]" : "bg-[#dbe6f0] text-[#0a1a2c]";
  return <span className={`inline-flex shrink-0 items-center rounded-full px-2.5 py-0.5 text-xs font-semibold ${tone}`}>{status}</span>;
}

function Score({ n }: { n: number }) {
  return (
    <span className="shrink-0 text-right font-display text-xl font-bold tabular-nums">
      {n}
      <span className={`text-sm font-normal ${MUTED}`}>/100</span>
    </span>
  );
}

function Dots({ label, n }: { label: string; n: number }) {
  return (
    <p className={`flex items-center gap-2 text-[13px] font-medium ${MUTED}`}>
      {label}
      <span role="img" aria-label={`${n} out of 5`} className="flex gap-1">
        {[1, 2, 3, 4, 5].map((i) => <span key={i} className={`h-2.5 w-2.5 rounded-full ${i <= n ? "bg-[#ffc15e]" : "bg-white/30"}`} />)}
      </span>
    </p>
  );
}

function Eyebrow({ children }: { children: ReactNode }) {
  return <h4 className={`text-xs font-semibold uppercase tracking-[.12em] ${MUTED}`}>{children}</h4>;
}

function Why({ title, items }: { title: string; items: string[] }) {
  return (
    <div className="space-y-2">
      <Eyebrow>{title}</Eyebrow>
      <ul className="space-y-1.5 text-[15px]">
        {items.map((w) => (
          <li key={w} className="flex gap-2"><span aria-hidden className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-[#5eead4]" />{w}</li>
        ))}
      </ul>
    </div>
  );
}

function Results({ data, go }: ScreenProps) {
  const { seeker } = data;
  return (
    <Frame>
      <Header
        title={`${seeker.matches.length} worth meeting`}
        sub={`Your agent had ${seeker.conversations} conversations at ${data.event}.`}
        side={<button onClick={() => go("shortlist")} className={`${SECONDARY} text-sm`}>Recruiter view</button>}
      />
      <div className="grid gap-4 px-3 pb-6 pt-4 @2xl:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)] @2xl:px-6 @2xl:pt-6">
        <ul className="space-y-3">
          {seeker.matches.map((m: SampleMatch) => (
            <li key={m.id}>
              <button onClick={() => go("match")} className={`${FLAT} w-full rounded-2xl p-4 text-left hover:border-white/50 motion-safe:transition-colors ${FOCUS}`}>
                <span className="flex items-start gap-3">
                  <Initials name={m.company} />
                  <span className="min-w-0 flex-1">
                    <span className="block font-semibold">{m.company}</span>
                    <span className={`block text-[15px] ${MUTED}`}>{m.role}</span>
                  </span>
                  <Score n={m.score} />
                </span>
                {m.meeting && (
                  <span className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-white/15 pt-3 text-[15px]">
                    <span>{m.meeting.time} · {m.meeting.place}</span>
                    <Chip status={m.meeting.status} />
                  </span>
                )}
              </button>
            </li>
          ))}
        </ul>
        <aside className={`${FLAT} h-fit space-y-3 rounded-2xl p-4`}>
          <Eyebrow>Your agent said no for you</Eyebrow>
          {seeker.saidNo.map((n) => (
            <p key={n.company} className={`text-[15px] ${MUTED}`}><b className="font-semibold text-white">{n.company}.</b> {n.reason}</p>
          ))}
        </aside>
      </div>
    </Frame>
  );
}

function Match({ data, go }: ScreenProps) {
  const m = data.seeker.matches[0];
  return (
    <Frame>
      <Header title={m.company} sub={m.role} back={{ label: "Back to results", to: "results", go }} side={<Score n={m.score} />} />
      <div className="grid gap-4 px-3 pb-6 pt-4 @2xl:grid-cols-2 @2xl:px-6 @2xl:pt-6">
        <div className="space-y-4">
          {m.meeting && (
            <section aria-label="Your meeting" className={`${GLASS} rounded-3xl p-5 @2xl:p-6`}>
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="font-display text-4xl font-bold tabular-nums">{m.meeting.time}</p>
                  <p className="text-[15px]">{m.meeting.day} · {m.meeting.place}</p>
                </div>
                <Chip status={m.meeting.status} />
              </div>
              <div className="mt-4 flex flex-wrap gap-x-6 gap-y-2 border-t border-white/20 pt-4">
                <Dots label="Good for you" n={m.goodForYou} />
                <Dots label="Good for them" n={m.goodForThem} />
              </div>
            </section>
          )}
          <div className={`${FLAT} space-y-1.5 rounded-2xl p-5`}>
            <Eyebrow>Ask them first</Eyebrow>
            <p className="text-lg font-medium leading-snug">{m.ask}</p>
          </div>
        </div>
        <div className={`${FLAT} h-fit rounded-2xl p-5`}>
          <Why title="Why you fit" items={m.why} />
        </div>
      </div>
    </Frame>
  );
}

function Shortlist({ data, go }: ScreenProps) {
  const r = data.recruiter;
  const stats = [[r.talked, "Candidates talked to"], [r.goodFits, "Good fits"], [r.meetings, "Meetings"], [r.waiting, "Waiting for you"]] as const;
  return (
    <Frame>
      <Header
        title={r.company}
        sub={`${r.role} · ${data.event}`}
        side={<button onClick={() => go("results")} className={`${SECONDARY} text-sm`}>Job seeker view</button>}
      />
      <div className="space-y-4 px-3 pb-6 pt-4 @2xl:px-6 @2xl:pt-6">
        <dl className="grid grid-cols-2 gap-3 @2xl:grid-cols-4">
          {stats.map(([n, label]) => (
            <div key={label} className={`${FLAT} flex flex-col-reverse justify-end rounded-2xl p-4`}>
              <dt className={`text-sm ${MUTED}`}>{label}</dt>
              <dd className="font-display text-3xl font-bold tabular-nums">{n}</dd>
            </div>
          ))}
        </dl>
        <ul className="grid gap-3 @2xl:grid-cols-2">
          {r.candidates.map((c: SampleCandidate) => (
            <li key={c.id}>
              <button onClick={() => go("brief")} className={`${FLAT} flex h-full w-full items-center gap-3 rounded-2xl p-4 text-left hover:border-white/50 motion-safe:transition-colors ${FOCUS}`}>
                <Initials name={c.name} />
                <span className="min-w-0 flex-1">
                  <span className="block font-semibold">{c.name}</span>
                  <span className={`block text-[15px] ${MUTED}`}>{c.headline}</span>
                  <span className="mt-1.5 flex flex-wrap items-center gap-2"><Chip status={c.status} />{c.time && <span className="text-sm">{c.time}</span>}</span>
                </span>
                <Score n={c.score} />
              </button>
            </li>
          ))}
        </ul>
      </div>
    </Frame>
  );
}

function Brief({ data, go }: ScreenProps) {
  const c = data.recruiter.candidates[1];
  return (
    <Frame>
      <Header title={c.name} sub={c.headline} back={{ label: "Back to the list", to: "shortlist", go }} side={<Score n={c.score} />} />
      <div className="grid gap-4 px-3 pb-4 pt-4 @2xl:grid-cols-2 @2xl:px-6 @2xl:pt-6">
        <div className={`${FLAT} h-fit rounded-2xl p-5`}>
          <Why title="Why they fit" items={c.why} />
        </div>
        <div className="space-y-4">
          <div className={`${FLAT} space-y-1.5 rounded-2xl p-5`}>
            <Eyebrow>Worth checking</Eyebrow>
            <p className="text-[15px]">{c.check}</p>
          </div>
          <div className={`${FLAT} space-y-1.5 rounded-2xl p-5`}>
            <Eyebrow>A first question</Eyebrow>
            <p className="text-lg font-medium leading-snug">{c.ask}</p>
          </div>
        </div>
      </div>
      <div className={`${GLASS} sticky bottom-3 z-20 mx-3 mb-3 flex gap-3 rounded-2xl p-3 @2xl:mx-auto @2xl:max-w-md`} role="group" aria-label="Your answer">
        <button onClick={() => go("shortlist")} className={`${PRIMARY} flex-1`}>Accept</button>
        <button onClick={() => go("shortlist")} className={`${SECONDARY} flex-1`}>Decline</button>
      </div>
    </Frame>
  );
}

const glass: StyleVersion = {
  slug: "glass",
  name: "Glass",
  idea: "Frosted panes float over a blurred picture of the fair hall, so you see the event through the app.",
  differences: ["A still scene of two overlapping circles and stands behind everything", "Glass only for what floats: the header, the meeting card and the action bar", "Plain dark cards for the rest, so text stays easy to read"],
  screens: { results: Results, match: Match, shortlist: Shortlist, brief: Brief },
};
export default glass;
