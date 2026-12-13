"use client";

import type { ReactNode } from "react";
import type { Screen, ScreenProps, StyleVersion } from "../types";

// Dark: the same brand on a dark page, comfortable in a dim hall and on a projector.
// Surfaces (height = lighter, no shadows): s0 #0b0d12 page, s1 #12151c cards, s2 #1a1e28 raised and hover, s3 #242a37 chips and inset.
// Text on s0..s3: #f2f4f9 (13.1 to 17.7), #b7bfd0 (7.8 to 10.5), #97a1b7 (5.5 to 7.5). Link/label blue #a9b8ff (7.5 to 10.2).
// Strong cobalt #1f3bff is for fills only, with white text (6.7:1). Dots and borders use #6f84ff.

const BORDER = "border-[#2c3342]";
const FOCUS = "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#a9b8ff] focus-visible:ring-offset-2 focus-visible:ring-offset-[#0b0d12]";
const MOTION = "transition-colors duration-150 motion-reduce:transition-none";
const card = `block w-full rounded-2xl border ${BORDER} bg-[#12151c] p-5 text-left hover:bg-[#1a1e28] hover:border-[#3d4660] ${MOTION} ${FOCUS}`;

function Shell({ children }: { children: ReactNode }) {
  return (
    <div className="min-h-full bg-[#0b0d12] text-[#f2f4f9] [color-scheme:dark]" style={{ colorScheme: "dark" }}>
      <div className="mx-auto w-full max-w-5xl space-y-6 px-4 py-6 @2xl:px-8 @2xl:py-10">{children}</div>
    </div>
  );
}

function Back({ to, go, children }: { to: Screen; go: ScreenProps["go"]; children: ReactNode }) {
  return (
    <button onClick={() => go(to)} className={`inline-flex min-h-11 items-center gap-2 rounded-lg px-2 -ml-2 text-[15px] font-medium text-[#a9b8ff] hover:bg-[#1a1e28] ${MOTION} ${FOCUS}`}>
      <span aria-hidden>←</span>{children}
    </button>
  );
}

function Label({ children }: { children: ReactNode }) {
  return <p className="text-xs font-semibold uppercase tracking-wider text-[#97a1b7]">{children}</p>;
}

function Initials({ name }: { name: string }) {
  const t = name.split(" ").map((w) => w[0]).slice(0, 2).join("");
  return <span aria-hidden className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-[#242a37] text-sm font-semibold text-[#f2f4f9]">{t}</span>;
}

function Score({ n }: { n: number }) {
  return <span className="shrink-0 text-right text-xl font-bold tabular-nums text-[#f2f4f9]">{n}<span className="text-sm font-normal text-[#97a1b7]">/100</span></span>;
}

function Dots({ label, n }: { label: string; n: number }) {
  return (
    <p className="flex items-center justify-between gap-3 text-sm text-[#b7bfd0]">
      {label}
      <span role="img" aria-label={`${n} out of 5`} className="flex gap-1.5">
        {[1, 2, 3, 4, 5].map((i) => <span key={i} className={`h-3 w-3 rounded-full ${i <= n ? "bg-[#6f84ff]" : "bg-[#3a4254]"}`} />)}
      </span>
    </p>
  );
}

function Pill({ yes, children }: { yes?: boolean; children: ReactNode }) {
  return <span className={`inline-flex shrink-0 items-center rounded-full px-2.5 py-1 text-xs font-semibold ${yes ? "bg-[#1f3bff] text-white" : "bg-[#242a37] text-[#b7bfd0]"}`}>{children}</span>;
}

function Why({ title, items }: { title: string; items: string[] }) {
  return (
    <div className="space-y-2">
      <Label>{title}</Label>
      <ul className="space-y-2 text-[15px] text-[#f2f4f9]">
        {items.map((w) => <li key={w} className="flex gap-3"><span aria-hidden className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-[#6f84ff]" />{w}</li>)}
      </ul>
    </div>
  );
}

type Meeting = NonNullable<ScreenProps["data"]["seeker"]["matches"][number]["meeting"]>;

/** The next meeting: the brightest thing on the screen. Confirmed = cobalt fill, white text. */
function Next({ m, big }: { m: Meeting; big?: boolean }) {
  const yes = m.status === "Confirmed";
  return (
    <div className={`flex items-center justify-between gap-3 rounded-xl ${big ? "p-5" : "p-3"} ${yes ? "bg-[#1f3bff] text-white" : "bg-[#242a37] text-[#f2f4f9]"}`}>
      <div>
        <p className={`${big ? "text-5xl @2xl:text-6xl" : "text-2xl"} font-bold leading-none tabular-nums`}>{m.time}</p>
        <p className={`mt-2 text-[15px] ${yes ? "text-white" : "text-[#b7bfd0]"}`}>{m.day} · {m.place}</p>
      </div>
      <span className={`shrink-0 rounded-full px-2.5 py-1 text-xs font-semibold ${yes ? "bg-white text-[#0b0d12]" : "bg-[#0b0d12] text-[#b7bfd0]"}`}>{m.status}</span>
    </div>
  );
}

function Results({ data, go }: ScreenProps) {
  const { seeker } = data;
  return (
    <Shell>
      <div className="space-y-2">
        <h3 className="text-3xl font-bold tracking-tight @2xl:text-4xl">{seeker.matches.length} worth meeting</h3>
        <p className="text-[#b7bfd0]">Your agent had {seeker.conversations} conversations at {data.event}.</p>
      </div>
      <ul className="grid gap-3 @3xl:grid-cols-3">
        {seeker.matches.map((m) => (
          <li key={m.id} className="flex">
            <button onClick={() => go("match")} className={`${card} flex flex-col gap-4`}>
              <span className="flex items-start gap-3">
                <Initials name={m.company} />
                <span className="min-w-0 flex-1"><span className="block font-semibold">{m.company}</span><span className="block text-[15px] text-[#b7bfd0]">{m.role}</span></span>
                <Score n={m.score} />
              </span>
              <span className="mt-auto block">
                {m.meeting
                  ? <Next m={m.meeting} />
                  : <span className="block rounded-xl border border-dashed border-[#3d4660] p-3 text-[15px] text-[#97a1b7]">No time yet</span>}
              </span>
            </button>
          </li>
        ))}
      </ul>
      <section className={`space-y-2 rounded-2xl border ${BORDER} bg-[#0b0d12] p-5`}>
        <h4 className="text-xs font-semibold uppercase tracking-wider text-[#97a1b7]">Your agent said no for you</h4>
        {seeker.saidNo.map((n) => <p key={n.company} className="text-[15px] text-[#b7bfd0]"><b className="font-semibold text-[#f2f4f9]">{n.company}.</b> {n.reason}</p>)}
      </section>
    </Shell>
  );
}

function Match({ data, go }: ScreenProps) {
  const m = data.seeker.matches[0];
  return (
    <Shell>
      <Back to="results" go={go}>Back to results</Back>
      <div className="flex items-start gap-3">
        <Initials name={m.company} />
        <div className="min-w-0 flex-1"><h3 className="text-2xl font-bold tracking-tight">{m.company}</h3><p className="text-[15px] text-[#b7bfd0]">{m.team} · {m.role}</p></div>
        <Score n={m.score} />
      </div>
      <div className="grid gap-4 @3xl:grid-cols-5">
        <div className="space-y-4 @3xl:col-span-3">
          {m.meeting && <Next m={m.meeting} big />}
          <section className={`space-y-2 rounded-2xl border ${BORDER} bg-[#12151c] p-5`}>
            <h4 className="text-xs font-semibold uppercase tracking-wider text-[#a9b8ff]">Ask them first</h4>
            <p className="text-xl font-medium leading-snug">{m.ask}</p>
          </section>
        </div>
        <div className="space-y-4 @3xl:col-span-2">
          <section className={`space-y-3 rounded-2xl border ${BORDER} bg-[#12151c] p-5`}>
            <h4 className="sr-only">Fit</h4>
            <Dots label="Good for you" n={m.goodForYou} />
            <Dots label="Good for them" n={m.goodForThem} />
          </section>
          <section className={`rounded-2xl border ${BORDER} bg-[#12151c] p-5`}><Why title="Why you fit" items={m.why} /></section>
        </div>
      </div>
    </Shell>
  );
}

function Shortlist({ data, go }: ScreenProps) {
  const r = data.recruiter;
  const stats = [[r.talked, "Candidates talked to"], [r.goodFits, "Good fits"], [r.meetings, "Meetings"], [r.waiting, "Waiting for you"]] as const;
  return (
    <Shell>
      <div className="space-y-2"><h3 className="text-3xl font-bold tracking-tight @2xl:text-4xl">{r.company}</h3><p className="text-[#b7bfd0]">{r.role} · {data.event}</p></div>
      <dl className="grid grid-cols-2 gap-3 @2xl:grid-cols-4">
        {stats.map(([n, label]) => (
          <div key={label} className={`flex flex-col-reverse justify-end rounded-2xl border ${BORDER} bg-[#12151c] p-4`}>
            <dt className="text-sm text-[#b7bfd0]">{label}</dt>
            <dd className="text-3xl font-bold tabular-nums">{n}</dd>
          </div>
        ))}
      </dl>
      <ul className="grid gap-3 @3xl:grid-cols-2">
        {r.candidates.map((c) => (
          <li key={c.id} className="flex">
            <button onClick={() => go("brief")} className={`${card} flex items-center gap-3 p-4`}>
              <Initials name={c.name} />
              <span className="min-w-0 flex-1">
                <span className="block font-semibold">{c.name}</span>
                <span className="block text-[15px] text-[#b7bfd0]">{c.headline}</span>
                <span className="mt-2 flex flex-wrap items-center gap-2">
                  <Pill yes={c.status === "Accepted"}>{c.status}</Pill>
                  {c.time && <span className="text-sm font-semibold tabular-nums text-[#f2f4f9]">{c.time}</span>}
                </span>
              </span>
              <Score n={c.score} />
            </button>
          </li>
        ))}
      </ul>
    </Shell>
  );
}

function Brief({ data, go }: ScreenProps) {
  const c = data.recruiter.candidates[1];
  return (
    <Shell>
      <Back to="shortlist" go={go}>Back to the list</Back>
      <div className="flex items-start gap-3">
        <Initials name={c.name} />
        <div className="min-w-0 flex-1"><h3 className="text-2xl font-bold tracking-tight">{c.name}</h3><p className="text-[15px] text-[#b7bfd0]">{c.headline}</p></div>
        <Score n={c.score} />
      </div>
      <div className="grid gap-4 @3xl:grid-cols-5">
        <div className="space-y-4 @3xl:col-span-3">
          <section className={`rounded-2xl border ${BORDER} bg-[#12151c] p-5`}><Why title="Why they fit" items={c.why} /></section>
          <section className={`space-y-2 rounded-2xl border ${BORDER} bg-[#12151c] p-5`}>
            <h4 className="text-xs font-semibold uppercase tracking-wider text-[#97a1b7]">Worth checking</h4>
            <p className="text-[15px]">{c.check}</p>
          </section>
        </div>
        <div className="space-y-4 @3xl:col-span-2">
          <section className={`space-y-2 rounded-2xl border ${BORDER} bg-[#1a1e28] p-5`}>
            <h4 className="text-xs font-semibold uppercase tracking-wider text-[#a9b8ff]">A first question</h4>
            <p className="text-xl font-medium leading-snug">{c.ask}</p>
          </section>
          <div className="flex gap-3">
            <button onClick={() => go("shortlist")} className={`min-h-11 flex-1 rounded-xl bg-[#1f3bff] px-4 font-semibold text-white hover:bg-[#3350ff] ${MOTION} ${FOCUS}`}>Accept</button>
            <button onClick={() => go("shortlist")} className={`min-h-11 flex-1 rounded-xl border border-[#3d4660] bg-[#242a37] px-4 font-semibold text-[#f2f4f9] hover:bg-[#2e3546] ${MOTION} ${FOCUS}`}>Decline</button>
          </div>
        </div>
      </div>
    </Shell>
  );
}

const dark: StyleVersion = {
  slug: "dark",
  name: "Dark",
  idea: "The same brand on an ink page, with height shown by lighter surfaces and the next meeting time as the brightest thing on screen.",
  differences: ["Four surface steps instead of shadows", "Lighter blue for text, strong blue only for yes", "The meeting time is a bright blue block"],
  screens: { results: Results, match: Match, shortlist: Shortlist, brief: Brief },
};
export default dark;
