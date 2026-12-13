"use client";

import { useEffect, useId, useState } from "react";
import type { Sample, SampleCandidate, SampleMatch } from "../sample";
import type { ScreenProps, StyleVersion } from "../types";

// Visionary: two agents met and agreed. Two circles that overlap are the main picture; the meeting time is the biggest thing.
// Palette: mist green paper, deep pine ink, pine circle for "you", amber circle for "them", a dark lens where they agree.

const YOU = "#0E5F5A";
const THEM = "#F2A33A";
const INK = "#0B2A2A";
const FOCUS = "focus-visible:outline focus-visible:outline-[3px] focus-visible:outline-offset-2 focus-visible:outline-[#B4380C]";
const LABEL = "text-xs font-bold uppercase tracking-[0.14em] text-[#2F4A47]";
const BTN = `inline-flex min-h-11 items-center justify-center gap-2 rounded-full px-5 text-[15px] font-bold ${FOCUS}`;

type Match = SampleMatch;

function Shell({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-full overflow-x-hidden bg-[#E3EDE8] text-[#0B2A2A]">
      <div className="mx-auto w-full max-w-5xl space-y-6 px-4 py-6 @2xl:space-y-8 @2xl:px-10 @2xl:py-10">{children}</div>
    </div>
  );
}

function Back({ onClick, children }: { onClick: () => void; children: React.ReactNode }) {
  return <button onClick={onClick} className={`${BTN} -ml-3 px-3! underline decoration-2 underline-offset-4 hover:bg-[#0B2A2A]/10`}><span aria-hidden="true">←</span> {children}</button>;
}

/** Two circles. Each circle grows with its own score; the dark lens grows with how much they agree. */
function Venn({ gy, gt, className = "" }: { gy: number; gt: number; className?: string }) {
  const [met, setMet] = useState(false);
  useEffect(() => {
    const id = requestAnimationFrame(() => setMet(true));
    return () => cancelAnimationFrame(id);
  }, []);
  const r1 = 30 + gy * 9;
  const r2 = 30 + gt * 9;
  const depth = 2 * Math.min(r1, r2) * (Math.min(gy, gt) / 5) * 0.85;
  const d = Math.max(r1 + r2 - depth, Math.abs(r1 - r2) + 8);
  const cy = 85;
  const x1 = (320 - (r1 + d + r2)) / 2 + r1;
  const x2 = x1 + d;
  const a = (d * d + r1 * r1 - r2 * r2) / (2 * d);
  const h = Math.sqrt(Math.max(r1 * r1 - a * a, 0));
  const px = x1 + a;
  const lens = `M ${px} ${cy - h} A ${r1} ${r1} 0 ${a < 0 ? 1 : 0} 1 ${px} ${cy + h} A ${r2} ${r2} 0 ${d - a < 0 ? 1 : 0} 1 ${px} ${cy - h} Z`;
  const move = "transition-transform duration-1000 ease-out motion-reduce:transition-none";
  return (
    <svg viewBox="0 0 320 170" role="img" aria-label={`Good for you ${gy} out of 5, good for them ${gt} out of 5. The dark middle is where you agree.`} className={`block h-auto w-full ${className}`}>
      <g className={move} style={{ transform: `translateX(${met ? 0 : -40}px)` }}><circle cx={x1} cy={cy} r={r1} fill={YOU} /></g>
      <g className={move} style={{ transform: `translateX(${met ? 0 : 40}px)` }}><circle cx={x2} cy={cy} r={r2} fill={THEM} /></g>
      <path d={lens} fill={INK} stroke="#E3EDE8" strokeWidth="3" className="transition-opacity delay-700 duration-700 motion-reduce:transition-none" style={{ opacity: met ? 1 : 0 }} />
    </svg>
  );
}

function Legend({ gy, gt }: { gy: number; gt: number }) {
  const row = (color: string, text: string, n: number) => (
    <p className="flex items-center gap-2 text-[15px] font-semibold">
      <span aria-hidden="true" className="h-4 w-4 shrink-0 rounded-full" style={{ background: color }} />
      {text}
      <span className="ml-auto tabular-nums" aria-label={`${n} out of 5`}>{n}<span className="font-normal text-[#2F4A47]"> / 5</span></span>
    </p>
  );
  return <div className="space-y-2">{row(YOU, "Good for you", gy)}{row(THEM, "Good for them", gt)}<p className="text-[13px] text-[#2F4A47]">The dark middle is where you both say yes.</p></div>;
}

function Tag({ children, strong }: { children: React.ReactNode; strong?: boolean }) {
  return <span className={`inline-flex items-center rounded-full border-2 px-2.5 py-0.5 text-[13px] font-bold ${strong ? "border-[#0B2A2A] bg-[#0B2A2A] text-[#E3EDE8]" : "border-dashed border-[#0B2A2A] text-[#0B2A2A]"}`}>{children}</span>;
}

function Status({ m }: { m: Match }) {
  if (!m.meeting) return <Tag>No time yet</Tag>;
  return m.meeting.status === "Confirmed" ? <Tag strong><span aria-hidden="true">✓&nbsp;</span>Confirmed</Tag> : <Tag><span aria-hidden="true">…&nbsp;</span>Waiting</Tag>;
}

function BigTime({ m, size = "lg" }: { m: Match; size?: "lg" | "md" }) {
  const big = size === "lg" ? "text-7xl @2xl:text-9xl" : "text-5xl @2xl:text-6xl";
  if (!m.meeting) return <p className={`font-display font-black leading-none tracking-tight ${size === "lg" ? "text-4xl @2xl:text-6xl" : "text-3xl"}`}>No time yet</p>;
  return (
    <div>
      <p className={LABEL}>{m.meeting.day} · {m.meeting.place}</p>
      <p className={`font-display font-black leading-[0.9] tracking-tighter tabular-nums ${big}`}>{m.meeting.time}</p>
    </div>
  );
}

function Score({ n }: { n: number }) {
  return <span className="shrink-0 font-display text-lg font-black tabular-nums">{n}<span className="text-sm font-medium text-[#2F4A47]">/100</span></span>;
}

function Results({ data, go }: ScreenProps) {
  const { seeker } = data;
  const [top, ...rest] = seeker.matches;
  return (
    <Shell>
      <header className="space-y-2">
        <p className={LABEL}>{data.event}</p>
        <h3 className="font-display text-4xl font-black tracking-tight @2xl:text-5xl">{seeker.matches.length} worth meeting</h3>
        <p className="max-w-xl text-[#2F4A47]">Your agent had {seeker.conversations} conversations at {data.event}.</p>
      </header>
      <div className="grid gap-6 @2xl:grid-cols-[1.2fr_1fr] @2xl:items-start @2xl:gap-10">
        <button onClick={() => go("match")} className={`block w-full space-y-4 rounded-[2rem] border-2 border-[#0B2A2A] bg-[#F3F8F5] p-5 text-left transition-colors hover:bg-white @2xl:p-8 ${FOCUS}`}>
          <span className="flex items-start justify-between gap-3"><span className={LABEL}>Your next meeting</span><Status m={top} /></span>
          <span className="block"><BigTime m={top} /></span>
          <Venn gy={top.goodForYou} gt={top.goodForThem} className="mx-auto max-w-sm" />
          <span className="flex items-end justify-between gap-3">
            <span className="min-w-0"><span className="block font-display text-2xl font-black">{top.company}</span><span className="block text-[15px] text-[#2F4A47]">{top.role}</span></span>
            <Score n={top.score} />
          </span>
          <span className="inline-flex min-h-11 items-center gap-2 font-bold underline decoration-2 underline-offset-4">See why you agreed <span aria-hidden="true">→</span></span>
        </button>
        <div className="space-y-6">
          <section aria-label="The rest of your day" className="space-y-3">
            <p className={LABEL}>Later, and still open</p>
            <ol className="relative space-y-3 border-l-4 border-[#0B2A2A] pl-5">
              {rest.map((m) => (
                <li key={m.id} className="relative">
                  <span aria-hidden="true" className="absolute -left-[31px] top-5 h-4 w-4 rounded-full border-4 border-[#0B2A2A] bg-[#E3EDE8]" />
                  <button onClick={() => go("match")} className={`flex w-full items-center gap-3 rounded-3xl border-2 border-[#0B2A2A]/40 p-3 text-left transition-colors hover:border-[#0B2A2A] hover:bg-[#F3F8F5] ${FOCUS}`}>
                    <span className="block w-20 shrink-0 @2xl:w-24"><Venn gy={m.goodForYou} gt={m.goodForThem} /></span>
                    <span className="min-w-0 flex-1 space-y-0.5">
                      <span className="block font-display text-2xl font-black leading-none tabular-nums">{m.meeting ? m.meeting.time : "Open"}</span>
                      {m.meeting && <span className="block text-[13px] text-[#2F4A47]">{m.meeting.day} · {m.meeting.place}</span>}
                      <span className="block font-semibold">{m.company}</span>
                      <span className="block text-[14px] leading-snug text-[#2F4A47]">{m.role}</span>
                      <span className="flex flex-wrap items-center gap-2 pt-1"><Status m={m} /><Score n={m.score} /></span>
                    </span>
                  </button>
                </li>
              ))}
            </ol>
          </section>
          <section className="space-y-2">
            <p className={LABEL}>Your agent said no for you</p>
            {seeker.saidNo.map((n) => (
              <p key={n.company} className="flex items-start gap-3 text-[15px] text-[#2F4A47]">
                <svg aria-hidden="true" viewBox="0 0 48 28" className="mt-0.5 h-6 w-10 shrink-0"><circle cx="13" cy="14" r="11" fill="none" stroke={INK} strokeWidth="2.5" /><circle cx="35" cy="14" r="11" fill="none" stroke={INK} strokeWidth="2.5" strokeDasharray="4 3" /></svg>
                <span><b className="font-semibold text-[#0B2A2A]">{n.company}.</b> {n.reason}</span>
              </p>
            ))}
          </section>
        </div>
      </div>
    </Shell>
  );
}

function Match({ data, go }: ScreenProps) {
  const m = data.seeker.matches[0];
  return (
    <Shell>
      <Back onClick={() => go("results")}>Back to results</Back>
      <header className="flex items-start justify-between gap-3">
        <div className="min-w-0 space-y-1"><h3 className="font-display text-3xl font-black tracking-tight @2xl:text-4xl">{m.company}</h3><p className="text-[#2F4A47]">{m.role}</p></div>
        <Score n={m.score} />
      </header>
      <div className="grid gap-6 @2xl:grid-cols-2 @2xl:gap-10">
        <div className="min-w-0 space-y-5 rounded-[2rem] border-2 border-[#0B2A2A] bg-[#F3F8F5] p-5 @2xl:p-8">
          <div className="flex flex-wrap items-end justify-between gap-3"><BigTime m={m} /><Status m={m} /></div>
          <Venn gy={m.goodForYou} gt={m.goodForThem} className="mx-auto max-w-md" />
          <Legend gy={m.goodForYou} gt={m.goodForThem} />
        </div>
        <div className="space-y-6">
          <section className="space-y-2"><p className={LABEL}>Ask them first</p><p className="font-display text-2xl font-bold leading-tight @2xl:text-3xl">{m.ask}</p></section>
          <section className="space-y-3">
            <p className={LABEL}>Why you fit</p>
            <ol className="space-y-3">
              {m.why.map((w, i) => (
                <li key={w} className="flex items-start gap-3 text-[16px]">
                  <span aria-hidden="true" className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full border-2 border-[#0B2A2A] font-display text-sm font-black">{i + 1}</span>
                  <span className="pt-1">{w}</span>
                </li>
              ))}
            </ol>
          </section>
        </div>
      </div>
    </Shell>
  );
}

const LO = 70;
const HI = 100;
const xOf = (score: number) => 8 + ((Math.min(Math.max(score, LO), HI) - LO) / (HI - LO)) * 84;

function Dot({ c }: { c: SampleCandidate }) {
  const look = c.status === "Accepted" ? "border-[#0B2A2A] bg-[#0B2A2A] text-[#E3EDE8]" : c.status === "Needs your answer" ? "border-[#0B2A2A] border-4 bg-[#F2A33A] text-[#0B2A2A]" : "border-dashed border-[#0B2A2A] bg-[#E3EDE8] text-[#0B2A2A]";
  return <span className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-full border-2 font-display text-base font-black tabular-nums ${look}`}>{c.score}</span>;
}

function Shortlist({ data, go }: ScreenProps) {
  const r = data.recruiter;
  const stats = [[r.talked, "Candidates talked to"], [r.goodFits, "Good fits"], [r.meetings, "Meetings"], [r.waiting, "Waiting for you"]] as const;
  const ROW = 108;
  const ticks = [70, 80, 90, 100];
  return (
    <Shell>
      <header className="space-y-2">
        <p className={LABEL}>{data.event}</p>
        <h3 className="font-display text-4xl font-black tracking-tight @2xl:text-5xl">{r.company}</h3>
        <p className="text-[#2F4A47]">{r.role} · {data.event}</p>
      </header>
      <dl className="grid grid-cols-4 gap-2 @2xl:max-w-2xl @2xl:gap-6">
        {stats.map(([n, label], i) => (
          <div key={label} className="flex flex-col-reverse items-center gap-2 text-center">
            <dt className="text-[13px] leading-tight text-[#2F4A47]">{label}</dt>
            <dd className="flex aspect-square items-center justify-center rounded-full border-2 border-[#0B2A2A] font-display text-2xl font-black tabular-nums @2xl:text-4xl" style={{ width: `${100 - i * 14}%`, background: i === 0 ? "transparent" : i === 3 ? THEM : i === 2 ? INK : "#F3F8F5", color: i === 2 ? "#E3EDE8" : INK }}>{n}</dd>
          </div>
        ))}
      </dl>
      <section aria-label="Candidates placed by how well they fit" className="space-y-2">
        <p className={LABEL}>The field · further right fits better</p>
        <div className="relative overflow-hidden rounded-[2rem] border-2 border-[#0B2A2A] bg-[#F3F8F5]" style={{ height: ROW * r.candidates.length + 16 }}>
          {ticks.map((t) => <span key={t} aria-hidden="true" className="absolute inset-y-0 border-l-2 border-dashed border-[#0B2A2A]/20" style={{ left: `${xOf(t)}%` }} />)}
          {r.candidates.map((c, i) => {
            const x = xOf(c.score);
            const right = x > 50;
            const pos = right ? { right: `calc(${100 - x}% - 22px)`, maxWidth: `min(calc(${x}% + 22px), 24rem)` } : { left: `calc(${x}% - 22px)`, maxWidth: `min(calc(${100 - x}% + 22px), 24rem)` };
            return (
              <button key={c.id} onClick={() => go("brief")} style={{ top: 8 + i * ROW, ...pos }} className={`absolute flex min-h-11 items-center gap-3 rounded-full bg-[#F3F8F5]/90 py-1 text-left transition-colors hover:bg-white ${right ? "flex-row-reverse pl-3 text-right" : "pr-3"} ${FOCUS}`}>
                <Dot c={c} />
                <span className="min-w-0">
                  <span className="block font-display text-lg font-black leading-tight">{c.name}</span>
                  <span className="block text-[13px] leading-snug text-[#2F4A47]">{c.headline}</span>
                  <span className="block text-[13px] font-bold">{c.status}{c.time ? ` · ${c.time}` : ""}</span>
                </span>
              </button>
            );
          })}
        </div>
        <div aria-hidden="true" className="relative h-6 text-sm font-bold tabular-nums text-[#2F4A47]">
          {ticks.map((t) => <span key={t} className="absolute -translate-x-1/2" style={{ left: `${xOf(t)}%` }}>{t}</span>)}
        </div>
        <p className="flex flex-wrap gap-x-5 gap-y-1 text-[13px] text-[#2F4A47]"><span>Solid dark: Accepted</span><span>Amber, thick ring: Needs your answer</span><span>Dashed: On the waitlist</span></p>
      </section>
    </Shell>
  );
}

function Ring({ n }: { n: number }) {
  const id = useId();
  const circ = 2 * Math.PI * 54;
  return (
    <svg viewBox="0 0 140 140" role="img" aria-labelledby={id} className="block h-auto w-full max-w-[11rem]">
      <title id={id}>Fit score {n} out of 100</title>
      <circle cx="70" cy="70" r="54" fill="none" stroke={INK} strokeOpacity="0.15" strokeWidth="14" />
      <circle cx="70" cy="70" r="54" fill="none" stroke={YOU} strokeWidth="14" strokeLinecap="round" strokeDasharray={`${(n / 100) * circ} ${circ}`} transform="rotate(-90 70 70)" />
      <text x="70" y="78" textAnchor="middle" fontSize="40" fontWeight="900" fill={INK} className="font-display">{n}</text>
      <text x="70" y="98" textAnchor="middle" fontSize="12" fontWeight="600" fill="#2F4A47">out of 100</text>
    </svg>
  );
}

function Brief({ data, go }: ScreenProps) {
  const c: SampleCandidate = (data as Sample).recruiter.candidates[1];
  return (
    <Shell>
      <Back onClick={() => go("shortlist")}>Back to the list</Back>
      <div className="grid gap-6 @2xl:grid-cols-[auto_1fr] @2xl:gap-12">
        <header className="flex items-center gap-4 @2xl:w-56 @2xl:flex-col @2xl:items-start">
          <div className="w-28 shrink-0 @2xl:w-full"><Ring n={c.score} /></div>
          <div className="min-w-0 space-y-1"><h3 className="font-display text-3xl font-black tracking-tight">{c.name}</h3><p className="text-[#2F4A47]">{c.headline}</p></div>
        </header>
        <div className="space-y-6">
          <section className="space-y-3">
            <p className={LABEL}>Why they fit</p>
            <ul className="space-y-3">
              {c.why.map((w) => (
                <li key={w} className="flex items-start gap-3 text-[16px]"><span aria-hidden="true" className="mt-1.5 h-4 w-4 shrink-0 rounded-full" style={{ background: YOU }} />{w}</li>
              ))}
            </ul>
          </section>
          <section className="space-y-1.5 rounded-3xl border-2 border-dashed border-[#0B2A2A] p-4"><p className={LABEL}>Worth checking</p><p className="text-[16px]">{c.check}</p></section>
          <section className="space-y-1.5"><p className={LABEL}>A first question</p><p className="font-display text-2xl font-bold leading-tight @2xl:text-3xl">{c.ask}</p></section>
          <div className="flex flex-wrap gap-3">
            <button onClick={() => go("shortlist")} className={`${BTN} flex-1 bg-[#0B2A2A] text-[#E3EDE8] hover:bg-[#0E5F5A] @2xl:flex-none`}>Accept</button>
            <button onClick={() => go("shortlist")} className={`${BTN} flex-1 border-2 border-[#0B2A2A] hover:bg-[#0B2A2A]/10 @2xl:flex-none`}>Decline</button>
          </div>
        </div>
      </div>
    </Shell>
  );
}

const visionary: StyleVersion = {
  slug: "visionary",
  name: "Visionary",
  idea: "Two circles that meet and overlap show that two agents agreed, and the meeting time is the biggest thing on the screen.",
  differences: ["The overlap of two circles replaces the cards", "The recruiter sees candidates spread by score, not in rows", "Pine, amber and mist green instead of white and blue"],
  screens: { results: Results, match: Match, shortlist: Shortlist, brief: Brief },
};
export default visionary;
