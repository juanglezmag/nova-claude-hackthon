"use client";

import type { ReactNode } from "react";
import type { Screen, ScreenProps, StyleVersion } from "../types";

// High contrast: transport signage. Black page, pure white text, one yellow for the thing to act on.
// Only three colours: #000 black, #fff white, #ffe600 yellow. White on black 21:1, yellow on black 16.6:1, black on yellow 16.6:1, black on white 21:1.
// Smallest text 18 px, names 24 px or more, time and stand 40 px or more. Buttons and rows 56 px or more. Borders 3 px, focus ring 4 px.

const Y = "#ffe600";
const FOCUS = `focus-visible:[outline:4px_solid_${Y}] focus-visible:[outline-offset:4px]`;
const ROW = `group flex w-full items-stretch border-[3px] border-white bg-black text-left text-white hover:bg-white hover:text-black ${FOCUS}`;

function Arrow({ dir = "right" }: { dir?: "left" | "right" }) {
  return (
    <svg aria-hidden viewBox="0 0 32 32" className={`h-8 w-8 shrink-0 ${dir === "left" ? "rotate-180" : ""}`} fill="none" stroke="currentColor" strokeWidth="4" strokeLinecap="square">
      <path d="M3 16h24M17 6l10 10-10 10" />
    </svg>
  );
}

// Tick = done, empty square = waiting for something, filled square = parked. Always next to the word.
function Shape({ kind }: { kind: "tick" | "empty" | "filled" }) {
  return (
    <svg aria-hidden viewBox="0 0 24 24" className="h-6 w-6 shrink-0" fill="none" stroke="currentColor" strokeWidth="3">
      <rect x="2" y="2" width="20" height="20" fill={kind === "filled" ? "currentColor" : "none"} />
      {kind === "tick" && <path d="M6 12.5l4 4 8-9" strokeLinecap="square" />}
    </svg>
  );
}

const SHAPES: Record<string, "tick" | "empty" | "filled"> = { Confirmed: "tick", Accepted: "tick", Waiting: "empty", "Needs your answer": "empty", "On the waitlist": "filled" };

function Status({ s }: { s: string }) {
  const act = s === "Needs your answer";
  return (
    <span className={`inline-flex items-center gap-2 text-xl font-bold ${act ? "bg-[#ffe600] px-2 py-1 text-black" : ""}`}>
      <Shape kind={SHAPES[s]} />{s}
    </span>
  );
}

function Shell({ bar, who, children }: { bar: string; who: string; children: ReactNode }) {
  return (
    <div className="flow-root min-h-full bg-black text-white [color-scheme:dark]">
      <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-1 bg-white px-4 py-3 text-black @2xl:px-8">
        <p className="text-2xl font-bold">{bar}</p>
        <p className="text-xl font-bold">{who}</p>
      </div>
      <div className="mx-auto w-full max-w-6xl space-y-6 px-4 py-6 @2xl:space-y-8 @2xl:px-8 @2xl:py-8">{children}</div>
    </div>
  );
}

function Back({ to, go, children }: { to: Screen; go: ScreenProps["go"]; children: ReactNode }) {
  return (
    <button onClick={() => go(to)} className={`inline-flex min-h-14 items-center gap-3 text-xl font-bold underline decoration-[3px] underline-offset-[6px] ${FOCUS}`}>
      <Arrow dir="left" />{children}
    </button>
  );
}

function Panel({ label, children }: { label: string; children: ReactNode }) {
  return (
    <section className="border-[3px] border-white">
      <h4 className="bg-white px-4 py-2 text-lg font-bold uppercase tracking-wide text-black">{label}</h4>
      <div className="space-y-3 p-4">{children}</div>
    </section>
  );
}

function Score({ n }: { n: number }) {
  return <span className="block whitespace-nowrap pb-1 text-xl font-bold tabular-nums"><span className="text-4xl leading-none">{n}</span> of 100</span>;
}

function Rating({ label, n }: { label: string; n: number }) {
  return (
    <div className="space-y-2">
      <p className="text-xl font-bold">{label}: <span className="text-3xl tabular-nums">{n} of 5</span></p>
      <span role="img" aria-label={`${n} of 5`} className="flex gap-2">
        {[1, 2, 3, 4, 5].map((i) => <span key={i} className={`h-6 w-6 border-[3px] border-white ${i <= n ? "bg-white" : ""}`} />)}
      </span>
    </div>
  );
}

function Why({ title, items }: { title: string; items: string[] }) {
  return (
    <Panel label={title}>
      <ul className="space-y-3 text-xl leading-snug">{items.map((w) => <li key={w} className="flex gap-3"><span aria-hidden className="mt-2 h-3 w-3 shrink-0 bg-white" />{w}</li>)}</ul>
    </Panel>
  );
}

/** `wide`: time and stand share one line on the laptop, as on a departures board. */
function Sign({ time, place, wide = false, children }: { time: string; place: string; wide?: boolean; children?: ReactNode }) {
  return (
    <span className="block space-y-2">
      <span className={wide ? "block space-y-2 @3xl:flex @3xl:items-baseline @3xl:gap-x-12 @3xl:space-y-0" : "block space-y-2"}>
        <span className={`block text-[44px] font-bold leading-none tabular-nums @2xl:text-[56px] ${wide ? "@3xl:text-[88px]" : ""}`}>{time}</span>
        <span className={`block text-[40px] font-bold leading-none ${wide ? "@3xl:text-[88px]" : ""}`}>{place}</span>
      </span>
      {children}
    </span>
  );
}

const grid = "grid gap-6 @3xl:grid-cols-[21rem_1fr] @3xl:grid-rows-[auto_1fr] @3xl:items-start @3xl:gap-8";
const colA = "space-y-6 @3xl:col-start-1 @3xl:row-start-1";

function Results({ data, go }: ScreenProps) {
  const { seeker } = data;
  const next = seeker.matches[0];
  return (
    <Shell bar={data.event} who={seeker.name}>
      {next.meeting && (
        <button onClick={() => go("match")} className={`group flex w-full items-stretch border-[3px] border-[#ffe600] bg-[#ffe600] text-left text-black hover:border-white hover:bg-white ${FOCUS}`}>
          <span className="flex-1 space-y-3 p-4 @2xl:p-6">
            <span className="block text-xl font-bold uppercase tracking-wide">Next meeting · {next.meeting.day}</span>
            <Sign wide time={next.meeting.time} place={next.meeting.place} />
            <span className="block text-2xl font-bold">{next.company}</span>
          </span>
          <span className="flex w-16 items-center justify-center border-l-[3px] border-current @2xl:w-24"><Arrow /></span>
        </button>
      )}
      <div className={grid}>
        <div className={colA}>
          <div className="space-y-3">
            <h3 className="text-4xl font-bold leading-tight">{seeker.matches.length} worth meeting</h3>
            <p className="text-xl leading-snug">Your agent had <b className="text-3xl tabular-nums">{seeker.conversations}</b> conversations at {data.event}.</p>
          </div>
        </div>
        <ul className="space-y-4 @3xl:col-start-2 @3xl:row-span-2 @3xl:row-start-1">
          {seeker.matches.map((m) => (
            <li key={m.id}>
              <button onClick={() => go("match")} className={ROW}>
                <span className="min-w-0 flex-1 space-y-3 p-4">
                  <span className="block text-2xl font-bold leading-tight">{m.company}</span>
                  <span className="block text-xl leading-snug">{m.role}</span>
                  <Score n={m.score} />
                  {m.meeting && (
                    <span className="block space-y-2 border-t-[3px] border-current pt-3">
                      <span className="flex flex-wrap items-baseline gap-x-5 gap-y-1 text-[40px] font-bold leading-none tabular-nums"><span>{m.meeting.time}</span><span>{m.meeting.place}</span></span>
                      <Status s={m.meeting.status} />
                    </span>
                  )}
                </span>
                <span className="flex w-14 shrink-0 items-center justify-center border-l-[3px] border-current"><Arrow /></span>
              </button>
            </li>
          ))}
        </ul>
        <div className="@3xl:col-start-1 @3xl:row-start-2">
          <Panel label="Your agent said no for you">
            {seeker.saidNo.map((n) => <p key={n.company} className="text-xl leading-snug"><b className="block text-2xl">{n.company}</b>{n.reason}</p>)}
          </Panel>
        </div>
      </div>
    </Shell>
  );
}

function Match({ data, go }: ScreenProps) {
  const m = data.seeker.matches[0];
  return (
    <Shell bar={data.event} who={data.seeker.name}>
      <Back to="results" go={go}>Back to results</Back>
      <div className="space-y-2"><h3 className="text-4xl font-bold leading-tight">{m.company}</h3><p className="text-2xl leading-snug">{m.role}</p></div>
      <div className={grid}>
        <div className={colA}>
          {m.meeting && <Panel label={`Meeting · ${m.meeting.day}`}><Sign time={m.meeting.time} place={m.meeting.place}><Status s={m.meeting.status} /></Sign></Panel>}
          <Panel label="Fit score"><Score n={m.score} /></Panel>
          <Panel label="Fit for both sides"><Rating label="Good for you" n={m.goodForYou} /><Rating label="Good for them" n={m.goodForThem} /></Panel>
        </div>
        <div className="space-y-6 @3xl:col-start-2 @3xl:row-start-1">
          <section className="border-[3px] border-[#ffe600] bg-[#ffe600] p-4 text-black @2xl:p-6">
            <h4 className="text-lg font-bold uppercase tracking-wide">Ask them first</h4>
            <p className="mt-2 text-3xl font-bold leading-tight">{m.ask}</p>
          </section>
          <Why title="Why you fit" items={m.why} />
        </div>
      </div>
    </Shell>
  );
}

function Shortlist({ data, go }: ScreenProps) {
  const r = data.recruiter;
  const stats = [[r.talked, "Candidates talked to"], [r.goodFits, "Good fits"], [r.meetings, "Meetings"], [r.waiting, "Waiting for you"]] as const;
  return (
    <Shell bar={data.event} who={r.name}>
      <div className="space-y-2"><h3 className="text-4xl font-bold leading-tight">{r.company}</h3><p className="text-2xl leading-snug">{r.role}</p></div>
      <div className={grid}>
        <dl className="grid grid-cols-2 gap-3 @3xl:col-start-1 @3xl:row-start-1 @3xl:grid-cols-1">
          {stats.map(([n, label]) => (
            <div key={label} className="flex flex-col-reverse justify-end gap-1 border-[3px] border-white p-4 @3xl:flex-row-reverse @3xl:items-center @3xl:justify-between">
              <dt className="text-xl font-bold leading-snug">{label}</dt>
              <dd className="text-5xl font-bold leading-none tabular-nums">{n}</dd>
            </div>
          ))}
        </dl>
        <ul className="space-y-4 @3xl:col-start-2 @3xl:row-start-1">
          {r.candidates.map((c) => (
            <li key={c.id}>
              <button onClick={() => go("brief")} className={ROW}>
                <span className="min-w-0 flex-1 space-y-3 p-4">
                  <span className="block text-2xl font-bold leading-tight">{c.name}</span>
                  <span className="block text-xl leading-snug">{c.headline}</span>
                  <Score n={c.score} />
                  <span className="block space-y-2 border-t-[3px] border-current pt-3">
                    {c.time && <span className="block text-[40px] font-bold leading-none tabular-nums">{c.time}</span>}
                    <Status s={c.status} />
                  </span>
                </span>
                <span className="flex w-14 shrink-0 items-center justify-center border-l-[3px] border-current"><Arrow /></span>
              </button>
            </li>
          ))}
        </ul>
      </div>
    </Shell>
  );
}

function Brief({ data, go }: ScreenProps) {
  const c = data.recruiter.candidates[1];
  const btn = `inline-flex min-h-16 w-full items-center justify-between gap-3 border-[3px] px-5 text-2xl font-bold ${FOCUS}`;
  return (
    <Shell bar={data.event} who={data.recruiter.name}>
      <Back to="shortlist" go={go}>Back to the list</Back>
      <div className="space-y-2"><h3 className="text-4xl font-bold leading-tight">{c.name}</h3><p className="text-2xl leading-snug">{c.headline}</p></div>
      <div className={grid}>
        <div className={colA}>
          <Panel label="Fit score"><Score n={c.score} /></Panel>
          <Panel label="Status"><Status s={c.status} />{c.time && <p className="text-[40px] font-bold leading-none tabular-nums">{c.time}</p>}</Panel>
        </div>
        <div className="space-y-6 @3xl:col-start-2 @3xl:row-start-1">
          <Why title="Why they fit" items={c.why} />
          <Panel label="Worth checking"><p className="text-xl leading-snug">{c.check}</p></Panel>
          <Panel label="A first question"><p className="text-3xl font-bold leading-tight">{c.ask}</p></Panel>
          <div className="grid gap-4 @2xl:grid-cols-2">
            <button onClick={() => go("shortlist")} className={`${btn} border-[#ffe600] bg-[#ffe600] text-black hover:border-white hover:bg-white`}>Accept<Arrow /></button>
            <button onClick={() => go("shortlist")} className={`${btn} border-white bg-black text-white hover:bg-white hover:text-black`}>Decline</button>
          </div>
        </div>
      </div>
    </Shell>
  );
}

const highContrast: StyleVersion = {
  slug: "high-contrast",
  name: "High contrast",
  idea: "Transport signage: made to read at arm's length in a bright hall.",
  differences: ["Black and white with one yellow, 7:1 or better everywhere", "Big signs: time and stand at 40 px or more", "Status as word plus shape, scores as \"5 of 5\""],
  screens: { results: Results, match: Match, shortlist: Shortlist, brief: Brief },
};
export default highContrast;
