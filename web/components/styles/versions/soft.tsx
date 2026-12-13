"use client";

import type { ReactNode } from "react";
import type { Sample } from "../sample";
import type { ScreenProps, StyleVersion } from "../types";

type SampleMatch = Sample["seeker"]["matches"][number];
type SampleCandidate = Sample["recruiter"]["candidates"][number];

// "Softer": a kind voice, gentle tints instead of lines, big rounded corners (outer 28, inner 20, inner-inner 14),
// low wide green-tinted shadows used only on the main card. Three hues, each with one meaning:
// green = confirmed / yes, warm sand = waiting for someone, slate blue = neutral / on hold.
// Contrast (calculated): ink #1E2B33 on page #E7EEEE 12.3, on card #F5F9F8 13.7; soft text #46565F on card 7.2, on tile #E6EFEC 6.5;
// green #17492F on #D5EBDD 8.3; warm #6A4310 on #FAE8C8 7.2; slate #2C4256 on #DDE6EE 8.2; white on button #1D6149 7.3.

const T = {
  ink: "text-[#1E2B33]",
  soft: "text-[#46565F]",
};
const focus = "focus-visible:outline focus-visible:outline-[3px] focus-visible:outline-offset-2 focus-visible:outline-[#14503B]";
const press = "motion-safe:transition motion-safe:duration-150 motion-safe:active:scale-[0.98]";
const card = "rounded-[28px] bg-[#F5F9F8] p-5 @2xl:p-7 shadow-[0_18px_40px_-18px_rgba(29,97,73,0.28)]";
const tile = "rounded-[20px] bg-[#E6EFEC] p-4";

type Tone = "green" | "warm" | "slate";
const tones: Record<Tone, string> = {
  green: "bg-[#D5EBDD] text-[#17492F]",
  warm: "bg-[#FAE8C8] text-[#6A4310]",
  slate: "bg-[#DDE6EE] text-[#2C4256]",
};

function statusTone(s: string): Tone {
  return s === "Confirmed" || s === "Accepted" ? "green" : s === "Waiting" || s === "Needs your answer" ? "warm" : "slate";
}

function Pill({ tone, children }: { tone: Tone; children: ReactNode }) {
  return <span className={`inline-flex min-h-8 shrink-0 items-center gap-2 rounded-full px-3.5 py-1 text-sm font-semibold ${tones[tone]}`}><span aria-hidden className="h-2 w-2 rounded-full bg-current" />{children}</span>;
}

function Shell({ children }: { children: ReactNode }) {
  return <div className={`min-h-full bg-[#E7EEEE] ${T.ink} leading-relaxed`}><div className="mx-auto max-w-5xl space-y-6 px-4 py-6 @2xl:px-8 @2xl:py-10">{children}</div></div>;
}

function Back({ onClick, children }: { onClick: () => void; children: ReactNode }) {
  return <button onClick={onClick} className={`inline-flex min-h-11 items-center gap-2 rounded-full bg-[#F5F9F8] px-5 text-[15px] font-semibold text-[#17492F] hover:bg-[#D5EBDD] ${press} ${focus}`}><span aria-hidden>&larr;</span>{children}</button>;
}

function Avatar({ name, tone }: { name: string; tone: Tone }) {
  const initials = name.split(/\s+/).map((w) => w[0]).slice(0, 2).join("");
  return <span aria-hidden className={`flex h-12 w-12 shrink-0 items-center justify-center rounded-full text-base font-bold ${tones[tone]}`}>{initials}</span>;
}

function fitWord(n: number) {
  return n >= 90 ? "A wonderful fit" : n >= 80 ? "A strong fit" : n >= 70 ? "A good fit" : "Worth a chat";
}

function Score({ n }: { n: number }) {
  return <span className="inline-block shrink-0 rounded-[14px] bg-[#D5EBDD] px-3 py-1.5 text-center text-[#17492F]"><span className="block text-sm font-semibold leading-tight">{fitWord(n)}</span><span className="block text-xs font-medium tabular-nums">{n} out of 100</span></span>;
}

function Dots({ label, n }: { label: string; n: number }) {
  return (
    <div className={`${tile} flex items-center justify-between gap-3`}>
      <span className="text-[15px] font-medium">{label}</span>
      <span className="flex items-center gap-2"><span aria-hidden className="flex gap-1">{[1, 2, 3, 4, 5].map((i) => <span key={i} className={`h-3 w-3 rounded-full ${i <= n ? "bg-[#1D6149]" : "bg-[#7A918A]"}`} />)}</span><span className={`text-sm font-semibold tabular-nums ${T.soft}`}>{n} of 5</span></span>
    </div>
  );
}

function Why({ title, items }: { title: string; items: string[] }) {
  return (
    <section className="space-y-2.5">
      <h4 className="text-lg font-bold">{title}</h4>
      <ul className="space-y-2">{items.map((w) => <li key={w} className="flex gap-3 rounded-[14px] bg-[#E6EFEC] px-4 py-3 text-[15px]"><span aria-hidden className="mt-2 h-2 w-2 shrink-0 rounded-full bg-[#1D6149]" /><span>{w}</span></li>)}</ul>
    </section>
  );
}

function Question({ title, children }: { title: string; children: ReactNode }) {
  return <section className="space-y-2 rounded-[20px] bg-[#DDE6EE] p-4 text-[#2C4256]"><h4 className="text-sm font-bold">{title}</h4><p className="text-lg font-medium leading-snug">{children}</p></section>;
}

function meetingLine(m: NonNullable<SampleMatch["meeting"]>) {
  return m.status === "Confirmed" ? `You have a meeting at ${m.time}` : `${m.time} is held for you`;
}

function Meeting({ m, big }: { m: NonNullable<SampleMatch["meeting"]>; big?: boolean }) {
  const t = statusTone(m.status);
  return (
    <span className={`flex flex-wrap items-center justify-between gap-x-3 gap-y-2 rounded-[20px] p-4 ${tones[t]}`}>
      <span><span className={`block font-bold ${big ? "text-2xl" : "text-base"}`}>{meetingLine(m)}</span><span className="block text-[15px]">{m.day} &middot; {m.place}</span></span>
      <span className="inline-flex min-h-8 items-center rounded-full bg-white/60 px-3.5 text-sm font-semibold">{m.status}</span>
    </span>
  );
}

function Results({ data, go }: ScreenProps) {
  const { seeker } = data;
  const first = seeker.name.split(" ")[0];
  return (
    <Shell>
      <header className="space-y-2">
        <h3 className="text-3xl font-bold leading-tight tracking-tight @2xl:text-4xl">{first}, {seeker.matches.length} companies are worth meeting</h3>
        <p className={`text-lg ${T.soft}`}>Your agent had {seeker.conversations} conversations at {data.event}. Here is what it found.</p>
      </header>
      <div className="grid gap-6 @2xl:grid-cols-[minmax(0,1fr)_19rem] @2xl:items-start">
        <ul className="space-y-4">
          {seeker.matches.map((m) => (
            <li key={m.id}>
              <button onClick={() => go("match")} className={`${card} block w-full space-y-4 text-left hover:bg-white ${press} ${focus}`}>
                <span className="flex items-start gap-3">
                  <Avatar name={m.company} tone={m.meeting ? statusTone(m.meeting.status) : "slate"} />
                  <span className="min-w-0 flex-1"><span className="block text-lg font-bold">{m.company}</span><span className={`block text-[15px] ${T.soft}`}>{m.role}</span></span>
                </span>
                <span className="flex"><Score n={m.score} /></span>
                {m.meeting ? <Meeting m={m.meeting} /> : <span className={`${tile} block text-[15px] ${T.soft}`}>No time yet. You can still go and say hello.</span>}
              </button>
            </li>
          ))}
        </ul>
        <aside className="space-y-4">
          <section className={`${tile} space-y-1 bg-[#DDE6EE] text-[#2C4256]`}>
            <h4 className="text-lg font-bold">{seeker.name}</h4>
            <p className="text-[15px]">{seeker.headline}</p>
          </section>
          <section className="space-y-3 rounded-[28px] bg-[#FAE8C8] p-5 text-[#6A4310]">
            <h4 className="text-lg font-bold">Your agent said no for you</h4>
            {seeker.saidNo.map((n) => <p key={n.company} className="rounded-[20px] bg-white/55 p-4 text-[15px]"><b className="font-bold">{n.company}.</b> {n.reason}</p>)}
          </section>
        </aside>
      </div>
    </Shell>
  );
}

function Match({ data, go }: ScreenProps) {
  const m = data.seeker.matches[0];
  return (
    <Shell>
      <Back onClick={() => go("results")}>Back to results</Back>
      <div className={`${card} space-y-6`}>
        <div className="flex items-start gap-3">
          <Avatar name={m.company} tone="green" />
          <div className="min-w-0 flex-1 space-y-1"><h3 className="text-2xl font-bold leading-tight">{m.company}</h3><p className={`text-[15px] ${T.soft}`}>{m.team} &middot; {m.role}</p></div>
        </div>
        <Score n={m.score} />
        {m.meeting && <Meeting m={m.meeting} big />}
        <div className="grid gap-6 @2xl:grid-cols-2">
          <div className="space-y-4">
            <Question title="A good first thing to ask">{m.ask}</Question>
            <div className="space-y-2"><Dots label="Good for you" n={m.goodForYou} /><Dots label="Good for them" n={m.goodForThem} /></div>
          </div>
          <Why title="Why this fits you" items={m.why} />
        </div>
      </div>
    </Shell>
  );
}

function CandidateRow({ c, onOpen }: { c: SampleCandidate; onOpen: () => void }) {
  return (
    <button onClick={onOpen} className={`${card} flex h-full w-full flex-col gap-4 text-left hover:bg-white ${press} ${focus}`}>
      <span className="flex items-start gap-3">
        <Avatar name={c.name} tone={statusTone(c.status)} />
        <span className="min-w-0 flex-1"><span className="block text-lg font-bold">{c.name}</span><span className={`block text-[15px] ${T.soft}`}>{c.headline}</span></span>
      </span>
      <span className="flex flex-wrap items-center gap-2"><Score n={c.score} /><Pill tone={statusTone(c.status)}>{c.status}{c.time ? ` · ${c.time}` : ""}</Pill></span>
    </button>
  );
}

function Shortlist({ data, go }: ScreenProps) {
  const r = data.recruiter;
  const stats: [number, string, Tone][] = [[r.talked, "Candidates talked to", "slate"], [r.goodFits, "Good fits", "green"], [r.meetings, "Meetings", "green"], [r.waiting, "Waiting for you", "warm"]];
  return (
    <Shell>
      <header className="space-y-2">
        <h3 className="text-3xl font-bold leading-tight tracking-tight @2xl:text-4xl">{r.company}: {r.waiting} people are waiting for your answer</h3>
        <p className={`text-lg ${T.soft}`}>{r.role} &middot; {data.event}</p>
      </header>
      <dl className="grid grid-cols-2 gap-3 @2xl:grid-cols-4">
        {stats.map(([n, label, t]) => <div key={label} className={`flex flex-col-reverse justify-end gap-1 rounded-[20px] p-4 ${tones[t]}`}><dt className="text-sm font-medium">{label}</dt><dd className="text-3xl font-bold tabular-nums">{n}</dd></div>)}
      </dl>
      <ul className="grid gap-4 @2xl:grid-cols-2">{r.candidates.map((c) => <li key={c.id}><CandidateRow c={c} onOpen={() => go("brief")} /></li>)}</ul>
    </Shell>
  );
}

function Brief({ data, go }: ScreenProps) {
  const c = data.recruiter.candidates[1];
  return (
    <Shell>
      <Back onClick={() => go("shortlist")}>Back to the list</Back>
      <div className={`${card} space-y-6`}>
        <div className="flex items-start gap-3">
          <Avatar name={c.name} tone={statusTone(c.status)} />
          <div className="min-w-0 flex-1 space-y-1"><h3 className="text-2xl font-bold leading-tight">{c.name}</h3><p className={`text-[15px] ${T.soft}`}>{c.headline}</p></div>
        </div>
        <div className="flex flex-wrap items-center gap-2"><Score n={c.score} /><Pill tone={statusTone(c.status)}>{c.status}</Pill></div>
        <div className="grid gap-6 @2xl:grid-cols-2">
          <Why title="Why they fit" items={c.why} />
          <div className="space-y-4">
            <section className="space-y-2 rounded-[20px] bg-[#FAE8C8] p-4 text-[#6A4310]"><h4 className="text-sm font-bold">Worth checking</h4><p className="text-[15px]">{c.check}</p></section>
            <Question title="A first question">{c.ask}</Question>
          </div>
        </div>
        <div className="flex flex-col gap-3 @2xl:flex-row">
          <button onClick={() => go("shortlist")} className={`min-h-12 flex-1 rounded-full bg-[#1D6149] px-6 text-base font-bold text-white hover:bg-[#17503C] ${press} ${focus}`}>Accept</button>
          <button onClick={() => go("shortlist")} className={`min-h-12 flex-1 rounded-full bg-[#DDE6EE] px-6 text-base font-bold text-[#2C4256] hover:bg-[#CDDAE5] ${press} ${focus}`}>Decline</button>
        </div>
      </div>
    </Shell>
  );
}

const soft: StyleVersion = {
  slug: "soft",
  name: "Softer",
  idea: "A calm, kind voice with gentle tints, big round corners and words before numbers, so a nervous candidate feels looked after.",
  differences: ["Tints and soft shadows instead of lines", "Green for confirmed, sand for waiting, slate for the rest", "Warm headings and fit in words, with the number beside it"],
  screens: { results: Results, match: Match, shortlist: Shortlist, brief: Brief },
};
export default soft;
