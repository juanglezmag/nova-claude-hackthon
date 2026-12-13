"use client";

import type { CSSProperties, ReactNode } from "react";
import type { ScreenProps, StyleVersion } from "../types";

// A newspaper: serif type, ink on paper, rules instead of boxes, one red used for kickers and the key notice.
// Red #b0121b is 7.1:1 on white and 6.8:1 on the paper. Grey text is neutral-600 (7.5:1 on the paper).

const serif: CSSProperties = { fontFamily: '"Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif' };
const focus = "focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink";
const red = "text-[#b0121b]";
const kicker = `font-sans text-xs font-bold uppercase tracking-[0.14em] ${red}`;
const label = "font-sans text-xs font-bold uppercase tracking-[0.12em] text-neutral-600";

function Paper({ children }: { children: ReactNode }) {
  return (
    <div className="min-h-full flow-root bg-neutral-50 text-ink" style={serif}>
      <div className="mx-auto max-w-5xl px-5 py-6 @2xl:px-10 @2xl:py-10">{children}</div>
    </div>
  );
}

function Back({ onClick, children }: { onClick: () => void; children: ReactNode }) {
  return (
    <button onClick={onClick} className={`mb-4 inline-flex min-h-11 items-center gap-2 font-sans text-sm font-semibold underline decoration-ink/40 underline-offset-4 hover:decoration-ink ${focus}`}>
      <span aria-hidden="true">←</span>{children}
    </button>
  );
}

function Score({ n, big = false }: { n: number; big?: boolean }) {
  return (
    <span className="shrink-0 whitespace-nowrap tabular-nums">
      <span className={big ? "text-5xl font-bold leading-none @2xl:text-6xl" : "text-2xl font-bold leading-none"}>{n}</span>
      <span className="font-sans text-xs text-neutral-600"> /100</span>
    </span>
  );
}

function Dots({ name, n }: { name: string; n: number }) {
  return (
    <div className="flex items-center justify-between gap-3 border-t border-ink/25 py-2.5 font-sans text-sm">
      <dt className="font-semibold">{name}</dt>
      <dd className="flex items-center gap-2">
        <span role="img" aria-label={`${n} out of 5`} className="flex gap-1">
          {[1, 2, 3, 4, 5].map((i) => <span key={i} className={`h-2.5 w-2.5 border border-ink ${i <= n ? "bg-ink" : "bg-transparent"}`} />)}
        </span>
        <span className="tabular-nums text-neutral-600">{n}/5</span>
      </dd>
    </div>
  );
}

function Fact({ name, children }: { name: string; children: ReactNode }) {
  return <div className="flex items-baseline justify-between gap-3 border-t border-ink/25 py-2.5 font-sans text-sm"><dt className="font-semibold">{name}</dt><dd className="text-right">{children}</dd></div>;
}

/** A pull quote: the question to ask, between two rules. */
function Pull({ title, children }: { title: string; children: ReactNode }) {
  return (
    <figure className="my-8 border-y-4 border-double border-ink py-6">
      <figcaption className={`${kicker} mb-3`}>{title}</figcaption>
      <blockquote className="text-3xl font-medium italic leading-tight @2xl:text-4xl"><span aria-hidden="true" className={red}>“</span>{children}<span aria-hidden="true" className={red}>”</span></blockquote>
    </figure>
  );
}

function Points({ title, items }: { title: string; items: string[] }) {
  return (
    <section>
      <h4 className={`${label} mb-3 border-b border-ink pb-2`}>{title}</h4>
      <ul className="space-y-3 text-lg leading-snug">
        {items.map((w) => <li key={w} className="flex gap-3"><span aria-hidden="true" className={`${red} mt-px font-sans text-sm leading-7`}>■</span><span>{w}</span></li>)}
      </ul>
    </section>
  );
}

function Results({ data, go }: ScreenProps) {
  const { seeker } = data;
  const [lead, ...rest] = seeker.matches;
  return (
    <Paper>
      <header className="border-t-[6px] border-ink text-center">
        <p className="pt-3 font-sans text-xs font-semibold uppercase tracking-[0.2em] text-neutral-600">Your results</p>
        <h3 className="px-1 pb-3 pt-1 text-4xl font-bold leading-none tracking-tight @2xl:text-7xl">{data.event}</h3>
        <p className="flex flex-wrap items-center justify-center gap-x-4 gap-y-1 border-y border-ink py-2 font-sans text-xs font-semibold uppercase tracking-wider">
          <span>{seeker.name}</span><span>{seeker.matches.length} worth meeting</span><span>{seeker.conversations} conversations held by your agent</span>
        </p>
      </header>

      <button onClick={() => go("match")} className={`group mt-6 grid w-full gap-5 border-b-2 border-ink pb-6 text-left @2xl:grid-cols-[minmax(0,1fr)_15rem] @2xl:gap-10 ${focus}`}>
        <span className="block min-w-0">
          <span className={kicker}>Best match</span>
          <span className="mt-2 block text-5xl font-bold leading-[0.95] tracking-tight underline-offset-8 decoration-2 group-hover:underline @2xl:text-7xl">{lead.company}</span>
          <span className="mt-3 block text-xl italic leading-snug text-neutral-700 @2xl:text-2xl">{lead.role}</span>
          <span className="mt-4 block text-lg leading-snug">{lead.why[0]}. {lead.why[1]}.</span>
        </span>
        <span className="flex flex-wrap items-end gap-x-6 gap-y-3 border-t border-ink pt-4 @2xl:flex-col @2xl:items-start @2xl:border-l @2xl:border-t-0 @2xl:pl-6 @2xl:pt-0">
          <Score n={lead.score} big />
          {lead.meeting && <span className="block font-sans text-sm"><b className="block text-2xl font-bold tabular-nums" style={serif}>{lead.meeting.time}</b>{lead.meeting.day} · {lead.meeting.place}<span className="block font-semibold">{lead.meeting.status}</span></span>}
        </span>
      </button>

      <ul className="divide-y divide-ink/30 border-b border-ink @2xl:grid @2xl:grid-cols-2 @2xl:divide-x @2xl:divide-y-0">
        {rest.map((m) => (
          <li key={m.id} className="@2xl:px-6 @2xl:first:pl-0 @2xl:last:pr-0">
            <button onClick={() => go("match")} className={`group flex w-full flex-col gap-1 py-5 text-left ${focus}`}>
              <span className="flex items-start justify-between gap-4">
                <span className="text-2xl font-bold leading-tight group-hover:underline">{m.company}</span>
                <Score n={m.score} />
              </span>
              <span className="text-lg italic text-neutral-700">{m.role}</span>
              <span className="mt-1 font-sans text-sm">{m.meeting ? <>{m.meeting.time} · {m.meeting.place} · <b>{m.meeting.status}</b></> : <span className="text-neutral-600">No meeting yet</span>}</span>
            </button>
          </li>
        ))}
      </ul>

      <aside className="mt-6 border-l-4 border-[#b0121b] pl-4">
        <h4 className={kicker}>Your agent said no for you</h4>
        {seeker.saidNo.map((n) => <p key={n.company} className="mt-1 text-base leading-snug"><b>{n.company}.</b> {n.reason}</p>)}
      </aside>
    </Paper>
  );
}

function Match({ data, go }: ScreenProps) {
  const m = data.seeker.matches[0];
  return (
    <Paper>
      <Back onClick={() => go("results")}>Back to results</Back>
      <article className="grid gap-x-12 @2xl:grid-cols-[minmax(0,1fr)_17rem]">
        <div className="min-w-0 @2xl:col-start-1">
          <p className={kicker}>One match · {m.team}</p>
          <h3 className="mt-2 text-5xl font-bold leading-[0.95] tracking-tight @2xl:text-6xl">{m.company}</h3>
          <p className="mt-3 text-xl italic leading-snug text-neutral-700">{m.role}</p>
          <Pull title="Ask them first">{m.ask}</Pull>
        </div>
        <aside className="mb-8 min-w-0 @2xl:col-start-2 @2xl:row-span-2 @2xl:row-start-1 @2xl:mb-0 @2xl:pt-6">
          <div className="border-y-4 border-ink pb-1">
            <h4 className="flex items-end justify-between gap-3 py-3"><span className={label}>The meeting</span><Score n={m.score} /></h4>
            <dl>
              {m.meeting && <>
                <Fact name="Time"><b className="text-base tabular-nums" style={serif}>{m.meeting.time}</b></Fact>
                <Fact name="Day">{m.meeting.day}</Fact>
                <Fact name="Place">{m.meeting.place}</Fact>
                <Fact name="Status"><b>{m.meeting.status}</b></Fact>
              </>}
              <Dots name="Good for you" n={m.goodForYou} />
              <Dots name="Good for them" n={m.goodForThem} />
            </dl>
          </div>
        </aside>
        <div className="min-w-0 @2xl:col-start-1"><Points title="Why you fit" items={m.why} /></div>
      </article>
    </Paper>
  );
}

function Shortlist({ data, go }: ScreenProps) {
  const r = data.recruiter;
  const stats = [[r.talked, "candidates talked to"], [r.goodFits, "good fits"], [r.meetings, "meetings"], [r.waiting, "waiting for you"]] as const;
  return (
    <Paper>
      <header className="border-t-[6px] border-ink pb-4 pt-3">
        <p className={kicker}>{r.role} · {data.event}</p>
        <h3 className="mt-1 text-4xl font-bold leading-none tracking-tight @2xl:text-6xl">{r.company}</h3>
      </header>
      <dl className="flex flex-wrap gap-x-5 gap-y-2 border-y border-ink py-3 font-sans text-sm">
        {stats.map(([n, name]) => <div key={name} className="flex items-baseline gap-1.5"><dd className="order-first text-2xl font-bold tabular-nums" style={serif}>{n}</dd><dt className="text-neutral-700">{name}</dt></div>)}
      </dl>
      <ol className="mt-2 divide-y divide-ink/30 border-b-2 border-ink">
        {r.candidates.map((c, i) => (
          <li key={c.id}>
            <button onClick={() => go("brief")} className={`group flex w-full items-start gap-4 py-5 text-left @2xl:gap-8 ${focus}`}>
              <span aria-hidden="true" className={`w-10 shrink-0 text-6xl font-bold leading-[0.85] tabular-nums @2xl:w-16 @2xl:text-7xl ${i === 0 ? red : "text-ink"}`}>{i + 1}</span>
              <span className="min-w-0 flex-1">
                <span className="block text-2xl font-bold leading-tight group-hover:underline">{c.name}</span>
                <span className="block text-lg italic leading-snug text-neutral-700">{c.headline}</span>
                <span className="mt-2 hidden max-w-xl text-base leading-snug @2xl:block">{c.why[0]}.</span>
                <span className="mt-2 block font-sans text-sm font-semibold">{c.status}{c.time ? ` · ${c.time}` : ""}</span>
              </span>
              <Score n={c.score} />
            </button>
          </li>
        ))}
      </ol>
    </Paper>
  );
}

function Brief({ data, go }: ScreenProps) {
  const c = data.recruiter.candidates[1];
  return (
    <Paper>
      <Back onClick={() => go("shortlist")}>Back to the list</Back>
      <article className="grid gap-x-12 @2xl:grid-cols-[minmax(0,1fr)_18rem]">
        <header className="@2xl:col-span-2">
          <p className={kicker}>Candidate brief</p>
          <h3 className="mt-2 text-5xl font-bold leading-[0.95] tracking-tight @2xl:text-7xl">{c.name}</h3>
          <p className="mb-6 mt-3 flex flex-wrap items-end justify-between gap-x-6 gap-y-2 border-b border-ink pb-4 text-xl italic leading-snug text-neutral-700 @2xl:text-2xl">
            <span>{c.headline}</span><Score n={c.score} />
          </p>
        </header>
        <div className="min-w-0 space-y-8">
          <Points title="Why they fit" items={c.why} />
          <section className="border-l-4 border-[#b0121b] pl-4">
            <h4 className={kicker}>Worth checking</h4>
            <p className="mt-1 text-lg leading-snug">{c.check}</p>
          </section>
        </div>
        <aside className="min-w-0 @2xl:border-l @2xl:border-ink @2xl:pl-8">
          <Pull title="A first question">{c.ask}</Pull>
          <div className="flex flex-col gap-3 font-sans">
            <button onClick={() => go("shortlist")} className={`min-h-12 border-2 border-ink bg-ink px-5 text-sm font-bold uppercase tracking-wider text-white hover:bg-neutral-800 ${focus}`}>Accept</button>
            <button onClick={() => go("shortlist")} className={`min-h-12 border-2 border-ink bg-transparent px-5 text-sm font-bold uppercase tracking-wider hover:bg-ink/10 ${focus}`}>Decline</button>
          </div>
        </aside>
      </article>
    </Paper>
  );
}

const editorial: StyleVersion = {
  slug: "editorial",
  name: "Editorial",
  idea: "A well-made newspaper: the best match is the front-page story.",
  differences: ["Serif type, ruled columns, no cards", "One lead story, the rest in columns", "Red only for kickers and the key notice"],
  screens: { results: Results, match: Match, shortlist: Shortlist, brief: Brief },
};
export default editorial;
