"use client";

import type { ReactNode } from "react";
import type { ScreenProps, StyleVersion } from "../types";

// Bold and playful: every match is a full colour block, scores are shapes and huge digits. Near-black text on every block.

const TONES = {
  tomato: "bg-[#FF6B4A] text-[#14110F]",
  sun: "bg-[#FFC93C] text-[#14110F]",
  mint: "bg-[#5FD3A8] text-[#14110F]",
  lilac: "bg-[#B9A3FF] text-[#14110F]",
  ink: "bg-[#14110F] text-[#FFF6E8]",
  white: "bg-white text-[#14110F]",
};
type Tone = keyof typeof TONES;
const CYCLE: Tone[] = ["tomato", "sun", "mint", "lilac"];

const press = "motion-safe:transition-transform motion-safe:duration-150 motion-safe:ease-out motion-safe:active:scale-[0.97]";
const focusInk = "focus-visible:outline focus-visible:outline-4 focus-visible:outline-offset-[-8px] focus-visible:outline-[#14110F]";
const digits = "font-display font-black leading-[0.85] tracking-tighter tabular-nums";

function Shell({ children }: { children: ReactNode }) {
  return (
    <div className="min-h-full flow-root bg-[#FFF6E8] font-sans text-[#14110F]">
      <div className="grid grid-cols-6 @3xl:grid-cols-12 @3xl:gap-3 @3xl:p-3">{children}</div>
    </div>
  );
}

function Block({ tone, className = "", children }: { tone: Tone; className?: string; children: ReactNode }) {
  return <section className={`${TONES[tone]} col-span-6 px-5 py-7 @3xl:rounded-[2rem] @3xl:p-8 ${className}`}>{children}</section>;
}

function Label({ children }: { children: ReactNode }) {
  return <h4 className="text-sm font-extrabold uppercase tracking-wider">{children}</h4>;
}

function Pill({ onClick, tone, className = "", children }: { onClick: () => void; tone: "cream" | "sun" | "plain"; className?: string; children: ReactNode }) {
  const t = { cream: "bg-[#FFF6E8] focus-visible:outline-[#FFF6E8]", sun: "bg-[#FFC93C] focus-visible:outline-[#FFF6E8]", plain: "border-[3px] border-[#14110F] focus-visible:outline-[#14110F]" }[tone];
  return <button onClick={onClick} className={`inline-flex min-h-14 items-center justify-center rounded-full px-7 text-lg font-extrabold text-[#14110F] ${t} ${press} focus-visible:outline focus-visible:outline-4 focus-visible:outline-offset-4 ${className}`}>{children}</button>;
}

function Back({ onClick, children }: { onClick: () => void; children: ReactNode }) {
  return <div className="col-span-6 px-5 py-4 @3xl:col-span-12 @3xl:row-start-1 @3xl:px-2 @3xl:py-1"><Pill tone="plain" onClick={onClick}>{"←"} {children}</Pill></div>;
}

/** Two circles that overlap more when the score is higher. The number next to it says the same thing. */
function Overlap({ score, d = 56 }: { score: number; d?: number }) {
  const off = Math.round(((100 - score) / 50) * d);
  const c = "absolute top-0 rounded-full border-[3px] border-[#14110F] bg-white/60";
  return (
    <span aria-hidden="true" className="relative block shrink-0" style={{ width: d * 1.6, height: d }}>
      <span className={c} style={{ left: 0, width: d, height: d }} />
      <span className={c} style={{ left: off, width: d, height: d }} />
    </span>
  );
}

function Score({ n, size = "text-8xl" }: { n: number; size?: string }) {
  return <span className="flex items-end gap-2"><span className={`${digits} ${size}`}>{n}</span><span className="pb-1 text-lg font-extrabold">/100</span></span>;
}

/** A shape and a word: filled, half or empty circle, so status never relies on colour. */
function Status({ s }: { s: string }) {
  const full = s === "Confirmed" || s === "Accepted";
  const half = s === "Needs your answer";
  return (
    <span className="inline-flex min-h-9 items-center gap-2 rounded-full border-[3px] border-[#14110F] bg-[#FFF6E8] px-3.5 text-[15px] font-bold text-[#14110F]">
      <span aria-hidden="true" className={`relative h-3.5 w-3.5 overflow-hidden rounded-full border-2 border-[#14110F] ${full ? "bg-[#14110F]" : ""}`}>{half && <span className="absolute inset-y-0 left-0 w-1/2 bg-[#14110F]" />}</span>
      {s}
    </span>
  );
}

function Rating({ label, n }: { label: string; n: number }) {
  return (
    <div role="img" aria-label={`${label}: ${n} out of 5`} className="space-y-3">
      <p className="text-lg font-extrabold">{label}</p>
      <p className="flex items-end gap-2"><span className={`${digits} text-7xl`}>{n}</span><span className="pb-1 text-lg font-bold">out of 5</span></p>
      <p className="flex gap-2">{[1, 2, 3, 4, 5].map((i) => <span key={i} className={`h-7 w-7 rounded-full border-[3px] border-[#14110F] ${i <= n ? "bg-[#14110F]" : ""}`} />)}</p>
    </div>
  );
}

function Bubble({ label, text }: { label: string; text: string }) {
  return (
    <div className="space-y-4 pb-4">
      <Label>{label}</Label>
      <div className="relative rounded-[2rem] bg-[#FFF6E8] p-6 @3xl:p-8">
        <p className="text-2xl font-extrabold leading-tight @3xl:text-4xl">{text}</p>
        <span aria-hidden="true" className="absolute -bottom-3 left-10 h-7 w-7 rotate-45 bg-[#FFF6E8]" />
      </div>
    </div>
  );
}

function Numbered({ title, items }: { title: string; items: string[] }) {
  return (
    <div className="space-y-4">
      <Label>{title}</Label>
      <ol className="space-y-3">{items.map((w, i) => <li key={w} className="flex items-start gap-3"><span aria-hidden="true" className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[#14110F] text-base font-black text-[#FFF6E8]">{i + 1}</span><span className="pt-0.5 text-xl font-bold leading-snug">{w}</span></li>)}</ol>
    </div>
  );
}

function Results({ data, go }: ScreenProps) {
  const { seeker } = data;
  return (
    <Shell>
      <Block tone="ink" className="@3xl:col-span-4 @3xl:row-start-1 @3xl:flex @3xl:flex-col @3xl:justify-between">
        <div className="space-y-4">
          <h3 className="font-display text-6xl font-black leading-[0.9] tracking-tight @3xl:text-6xl">{seeker.matches.length} worth meeting</h3>
          <p className="text-lg font-semibold">Your agent had {seeker.conversations} conversations at {data.event}.</p>
        </div>
        <div aria-hidden="true" className="mt-6 flex gap-2">{["bg-[#FF6B4A]", "bg-[#FFC93C]", "bg-[#5FD3A8]"].map((c) => <span key={c} className={`h-10 w-10 rounded-full ${c}`} />)}</div>
      </Block>
      {seeker.matches.map((m, i) => {
        const big = i === 0;
        const place = ["@3xl:col-span-8 @3xl:row-start-1", "@3xl:col-span-4 @3xl:row-start-2", "@3xl:col-span-4 @3xl:row-start-2"][i];
        return (
          <button key={m.id} onClick={() => go("match")} className={`${TONES[CYCLE[i]]} col-span-6 flex flex-col justify-start px-5 py-7 text-left @3xl:rounded-[2rem] @3xl:p-8 ${place} ${press} motion-safe:active:scale-[0.98] ${focusInk}`}>
            <span className="flex items-start justify-between gap-5">
              <span className="min-w-0"><span className="block text-3xl font-black leading-none @3xl:text-4xl">{m.company}</span><span className="mt-2 block text-lg font-semibold leading-snug">{m.role}</span></span>
              <Overlap score={m.score} d={big ? 72 : 48} />
            </span>
            <span className={`mt-6 flex ${big ? "@3xl:mt-14" : ""}`}><Score n={m.score} size={big ? "text-8xl @3xl:text-[9rem]" : "text-8xl"} /></span>
            {m.meeting && <span className="mt-6 flex flex-wrap items-center gap-2"><span className="inline-flex min-h-9 items-center rounded-full bg-[#14110F] px-4 text-[15px] font-bold text-[#FFF6E8]">{m.meeting.time} · {m.meeting.place}</span><Status s={m.meeting.status} /></span>}
          </button>
        );
      })}
      <Block tone="white" className="@3xl:col-span-4 @3xl:row-start-2 space-y-3">
        <Label>Your agent said no for you</Label>
        {seeker.saidNo.map((n) => <p key={n.company} className="text-lg font-semibold leading-snug"><b className="font-black">{n.company}.</b> {n.reason}</p>)}
      </Block>
    </Shell>
  );
}

function Match({ data, go }: ScreenProps) {
  const m = data.seeker.matches[0];
  return (
    <Shell>
      <Back onClick={() => go("results")}>Back to results</Back>
      <Block tone="tomato" className="@3xl:col-span-8 @3xl:col-start-1 @3xl:row-start-2">
        <div className="flex items-start justify-between gap-5">
          <div className="min-w-0 space-y-2"><h3 className="font-display text-[2.75rem] font-black leading-[0.95] tracking-tight @3xl:text-7xl">{m.company}</h3><p className="text-lg font-semibold">{m.role}</p></div>
          <Overlap score={m.score} d={72} />
        </div>
        <div className="mt-8"><Score n={m.score} size="text-9xl" /></div>
      </Block>
      {m.meeting && (
        <Block tone="ink" className="@3xl:col-span-4 @3xl:col-start-9 @3xl:row-start-2 @3xl:flex @3xl:flex-col @3xl:justify-between">
          <Label>Your meeting</Label>
          <div className="mt-3 space-y-3"><p className={`${digits} text-8xl`}>{m.meeting.time}</p><p className="text-xl font-bold">{m.meeting.day} · {m.meeting.place}</p><Status s={m.meeting.status} /></div>
        </Block>
      )}
      <Block tone="sun" className="@3xl:col-span-8 @3xl:col-start-1 @3xl:row-start-3"><Bubble label="Ask them first" text={m.ask} /></Block>
      <Block tone="mint" className="@3xl:col-span-4 @3xl:col-start-9 @3xl:row-start-3"><Rating label="Good for you" n={m.goodForYou} /></Block>
      <Block tone="lilac" className="@3xl:col-span-4 @3xl:col-start-9 @3xl:row-start-4"><Rating label="Good for them" n={m.goodForThem} /></Block>
      <Block tone="white" className="@3xl:col-span-8 @3xl:col-start-1 @3xl:row-start-4"><Numbered title="Why you fit" items={m.why} /></Block>
    </Shell>
  );
}

function Shortlist({ data, go }: ScreenProps) {
  const r = data.recruiter;
  const stats: [number, string, Tone, string][] = [
    [r.talked, "Candidates talked to", "tomato", "col-span-4 @3xl:col-span-5"],
    [r.goodFits, "Good fits", "mint", "col-span-2 @3xl:col-span-3"],
    [r.meetings, "Meetings", "sun", "col-span-2 @3xl:col-span-3"],
    [r.waiting, "Waiting for you", "lilac", "col-span-4 @3xl:col-span-5"],
  ];
  const spans = ["@3xl:col-span-7", "@3xl:col-span-5", "@3xl:col-span-5", "@3xl:col-span-7"];
  return (
    <Shell>
      <Block tone="ink" className="@3xl:col-span-4 @3xl:row-span-2 @3xl:flex @3xl:flex-col @3xl:justify-end">
        <h3 className="font-display text-6xl font-black leading-[0.9] tracking-tight">{r.company}</h3>
        <p className="mt-4 text-lg font-semibold">{r.role} · {data.event}</p>
      </Block>
      <dl className="contents">
        {stats.map(([n, label, tone, span]) => (
          <div key={label} className={`${TONES[tone]} ${span} flex flex-col-reverse justify-between gap-6 px-5 py-6 @3xl:rounded-[2rem] @3xl:p-8`}>
            <dt className="text-base font-extrabold">{label}</dt>
            <dd className={`${digits} text-8xl`}>{n}</dd>
          </div>
        ))}
      </dl>
      {r.candidates.map((c, i) => (
        <button key={c.id} onClick={() => go("brief")} className={`${TONES[CYCLE[(i + 1) % 4]]} col-span-6 flex items-center gap-4 px-5 py-6 text-left @3xl:rounded-[2rem] @3xl:p-8 ${spans[i]} ${press} motion-safe:active:scale-[0.98] ${focusInk}`}>
          <span className={`${digits} w-[2.1ch] shrink-0 text-7xl @3xl:text-8xl`}>{c.score}</span>
          <span className="min-w-0 flex-1 space-y-2"><span className="block text-2xl font-black leading-tight">{c.name}</span><span className="block text-base font-semibold leading-snug">{c.headline}</span><span className="flex flex-wrap items-center gap-2"><Status s={c.status} />{c.time && <span className="inline-flex min-h-9 items-center rounded-full bg-[#14110F] px-4 text-[15px] font-bold text-[#FFF6E8]">{c.time}</span>}</span></span>
        </button>
      ))}
    </Shell>
  );
}

function Brief({ data, go }: ScreenProps) {
  const c = data.recruiter.candidates[1];
  return (
    <Shell>
      <Back onClick={() => go("shortlist")}>Back to the list</Back>
      <Block tone="sun" className="@3xl:col-span-8">
        <div className="flex items-start justify-between gap-5">
          <div className="min-w-0 space-y-2"><h3 className="font-display text-[2.75rem] font-black leading-[0.95] tracking-tight @3xl:text-7xl">{c.name}</h3><p className="text-lg font-semibold">{c.headline}</p></div>
          <Overlap score={c.score} d={64} />
        </div>
        <div className="mt-8 flex flex-wrap items-end justify-between gap-4"><Score n={c.score} size="text-9xl" /><Status s={c.status} /></div>
      </Block>
      <Block tone="tomato" className="@3xl:col-span-4 space-y-3"><Label>Worth checking</Label><p className="text-2xl font-extrabold leading-tight">{c.check}</p></Block>
      <Block tone="mint" className="@3xl:col-span-6"><Numbered title="Why they fit" items={c.why} /></Block>
      <Block tone="lilac" className="@3xl:col-span-6"><Bubble label="A first question" text={c.ask} /></Block>
      <Block tone="ink" className="flex flex-col gap-3 @3xl:col-span-12 @3xl:flex-row">
        <Pill tone="sun" className="@3xl:flex-1" onClick={() => go("shortlist")}>Accept</Pill>
        <Pill tone="cream" className="@3xl:flex-1" onClick={() => go("shortlist")}>Decline</Pill>
      </Block>
    </Shell>
  );
}

const playful: StyleVersion = {
  slug: "playful",
  name: "Bold and playful",
  idea: "Each match is a full colour block with a huge score and two circles that overlap more as the fit grows.",
  differences: ["Full-width colour blocks, near-black text", "Scores as huge digits and overlapping circles", "Big pill buttons that press in; a mosaic on the laptop"],
  screens: { results: Results, match: Match, shortlist: Shortlist, brief: Brief },
};
export default playful;
