"use client";

import type { ReactNode } from "react";
import type { SampleMatch } from "../sample";
import type { ScreenProps, StyleVersion } from "../types";

// Paper things from a fair: a lanyard badge with a tear-off meeting stub, a check-in list, rubber stamps.
// Ink colours on card stock: deep green #0d4631 (8.7:1 on the card stock, 10.2:1 on the badge paper)
// and orange-red #b8350f (4.7:1 on the card stock, 5.6:1 on the badge paper). Muted text #47564e is 6.2:1 or better.

const MUTED = "text-[#47564e]";
const focus = "focus-visible:outline focus-visible:outline-[3px] focus-visible:outline-offset-4 focus-visible:outline-[#b8350f]";
const lbl = `font-mono text-xs font-bold uppercase tracking-[0.16em] ${MUTED}`;
const big = "font-mono text-4xl font-bold leading-none tabular-nums";

function Page({ children }: { children: ReactNode }) {
  return (
    <div className="flow-root min-h-full bg-[#eee5d0] font-sans text-[#16241d]">
      <div className="mx-auto max-w-5xl px-4 py-6 @2xl:px-8 @2xl:py-10">{children}</div>
    </div>
  );
}

function Back({ onClick, children }: { onClick: () => void; children: ReactNode }) {
  return <button onClick={onClick} className={`mb-6 inline-flex min-h-11 items-center gap-2 rounded-full border-2 border-[#0d4631] px-4 font-semibold text-[#0d4631] hover:bg-[#0d4631] hover:text-[#fcf8ec] ${focus}`}><span aria-hidden="true">←</span>{children}</button>;
}

/** A round rubber stamp with a double rule. Green = settled, orange-red = needs someone, dashed grey = parked. */
function Stamp({ tone, children }: { tone: "done" | "act" | "wait"; children: ReactNode }) {
  const t = { done: `border-[#0d4631] text-[#0d4631]`, act: `border-[#b8350f] text-[#b8350f]`, wait: "border-dashed border-[#47564e] text-[#47564e]" }[tone];
  return <span className={`inline-block -rotate-2 rounded-md border-2 px-2.5 py-1 text-center font-mono text-xs font-bold uppercase leading-tight tracking-[0.14em] shadow-[inset_0_0_0_2px_#fcf8ec,inset_0_0_0_3px_currentColor] ${t}`}>{children}</span>;
}

const meetTone = (s: string) => (s === "Confirmed" ? "done" : "act");
const candTone = (s: string) => (s === "Accepted" ? "done" : s === "On the waitlist" ? "wait" : "act");

/** The lanyard badge: slot, coloured band with the event, big name, and a stub behind a perforated line. */
function Badge({ onClick, event, tag, first, rest, sub, stub, name, size = "text-6xl", className = "" }: { size?: string; onClick?: () => void; event: string; tag: string; first: string; rest?: string; sub: string; stub?: ReactNode; name?: string; className?: string }) {
  const inner = (
    <>
      <span className="block bg-[#0d4631] px-4 pb-3 pt-3 text-[#f3ead3]">
        <span aria-hidden="true" className="mx-auto mb-3 block h-3 w-16 rounded-full border-2 border-[#16241d]/40 bg-[#eee5d0]" />
        <span className="flex items-center justify-between gap-3 font-mono text-xs font-bold uppercase tracking-[0.14em]"><span>{event}</span><span className="shrink-0 whitespace-nowrap">{tag}</span></span>
      </span>
      <span aria-hidden="true" className="block h-1.5 bg-[#b8350f]" />
      <span className="block px-5 pb-5 pt-5">
        {onClick ? <span className={`block font-display font-black uppercase leading-[0.9] tracking-tight ${size}`}>{first}</span> : <h3 className={`font-display font-black uppercase leading-[0.9] tracking-tight ${size}`}>{first}</h3>}
        {rest && <span className="mt-1.5 block font-display text-2xl font-bold leading-tight">{rest}</span>}
        <span className={`mt-3 block text-[15px] leading-snug ${MUTED}`}>{sub}</span>
      </span>
      {stub && (
        <span className="relative mt-auto block border-t-2 border-dashed border-[#0d4631]/70 px-5 pb-5 pt-5">
          <span aria-hidden="true" className="absolute -left-3 -top-[13px] block h-6 w-6 rounded-full border-2 border-[#0d4631] bg-[#eee5d0]" />
          <span aria-hidden="true" className="absolute -right-3 -top-[13px] block h-6 w-6 rounded-full border-2 border-[#0d4631] bg-[#eee5d0]" />
          {stub}
        </span>
      )}
    </>
  );
  const cls = `relative flex w-full flex-col overflow-hidden rounded-xl border-2 border-[#0d4631] bg-[#fcf8ec] text-left shadow-[5px_6px_0_#0d4631] ${className}`;
  return onClick ? (
    <button onClick={onClick} aria-label={name} className={`${cls} motion-safe:transition-transform motion-safe:duration-200 motion-safe:hover:-translate-y-1 ${focus}`}>{inner}</button>
  ) : (
    <div className={cls}>{inner}</div>
  );
}

/** The meeting on the stub: time and stand, both in big digits. */
function MeetingStub({ m }: { m: NonNullable<SampleMatch["meeting"]> }) {
  const parts = m.place.match(/^(\D+?)\s*(\d+)$/);
  return (
    <span className="block">
      <span className="flex items-end gap-5">
        <span className="block"><span className={`mb-1.5 block ${lbl}`}>{m.day}</span><span className={`block text-[#0d4631] ${big}`}>{m.time}</span></span>
        <span className="block border-l-2 border-dotted border-[#0d4631]/60 pl-5"><span className={`mb-1.5 block ${lbl}`}>{parts ? parts[1] : "Place"}</span><span className={`block ${big}`}>{parts ? parts[2] : m.place}</span></span>
      </span>
      <span className="mt-4 block"><Stamp tone={meetTone(m.status)}>{m.status}</Stamp></span>
    </span>
  );
}

function Holes({ label, n }: { label: string; n: number }) {
  return (
    <p className="flex items-center justify-between gap-3 border-b-2 border-dotted border-[#0d4631]/40 py-2.5">
      <span className="font-semibold">{label}</span>
      <span className="flex items-center gap-2.5">
        <span role="img" aria-label={`${n} out of 5`} className="flex gap-1.5">{[1, 2, 3, 4, 5].map((i) => <span key={i} className={`h-4 w-4 rounded-full border-2 border-[#0d4631] ${i <= n ? "bg-[#0d4631]" : "bg-transparent"}`} />)}</span>
        <span aria-hidden="true" className="w-8 font-mono text-sm font-bold">{n}/5</span>
      </span>
    </p>
  );
}

/** Numbered lines: the number is only the position in the list. */
function Steps({ title, items }: { title: string; items: string[] }) {
  return (
    <section className="space-y-3">
      <h4 className={lbl}>{title}</h4>
      <ol className="space-y-2.5">{items.map((w, i) => <li key={w} className="flex items-start gap-3 text-[16px] leading-snug"><span aria-hidden="true" className="mt-px flex h-6 w-6 shrink-0 items-center justify-center rounded-sm bg-[#0d4631] font-mono text-sm font-bold text-[#fcf8ec]">{i + 1}</span>{w}</li>)}</ol>
    </section>
  );
}

const sheet = "space-y-6 rounded-xl border-2 border-dashed border-[#0d4631]/70 bg-[#fcf8ec] p-5 @2xl:p-7";
const words = (s: string) => { const [first, ...rest] = s.split(" "); return { first, rest: rest.join(" ") }; };
const Question = ({ title, text }: { title: string; text: string }) => <section className="space-y-2"><h4 className={lbl}>{title}</h4><p className="font-display text-2xl font-bold leading-tight">{text}</p></section>;

function Results({ data, go }: ScreenProps) {
  const { seeker } = data;
  return (
    <Page>
      <header className="mb-8 space-y-2">
        <p className={lbl}>{data.event} · Pass for {seeker.name}</p>
        <h3 className="font-display text-4xl font-black uppercase leading-none tracking-tight @2xl:text-6xl">{seeker.matches.length} worth meeting</h3>
        <p className={`text-[17px] ${MUTED}`}>Your agent had {seeker.conversations} conversations at {data.event}.</p>
      </header>
      <ul className="grid items-stretch gap-8 @3xl:grid-cols-3 @3xl:gap-6">
        {seeker.matches.map((m) => {
          const { first, rest } = words(m.company);
          return (
            <li key={m.id} className="flex">
              <Badge onClick={() => go("match")} name={`${m.company}, ${m.role}`} event={data.event} tag={`Fit ${m.score}/100`} first={first} rest={rest} sub={m.role}
                stub={m.meeting ? <MeetingStub m={m.meeting} /> : <span className={`block min-h-[6.5rem] text-[15px] font-semibold ${MUTED}`}>No meeting yet</span>} />
            </li>
          );
        })}
      </ul>
      <section className="mt-10 rounded-xl border-2 border-dashed border-[#0d4631]/70 p-5">
        <h4 className={lbl}>Your agent said no for you</h4>
        <ul className="mt-3 space-y-3">{seeker.saidNo.map((n) => <li key={n.company} className="flex flex-wrap items-center gap-x-4 gap-y-2"><Stamp tone="act">Said no</Stamp><span className="min-w-0 flex-1 basis-56 text-[16px]"><b className="line-through decoration-2">{n.company}</b>. {n.reason}</span></li>)}</ul>
      </section>
    </Page>
  );
}

function Match({ data, go }: ScreenProps) {
  const m = data.seeker.matches[0];
  const { first, rest } = words(m.company);
  return (
    <Page>
      <Back onClick={() => go("results")}>Back to results</Back>
      <div className="grid items-start gap-8 @3xl:grid-cols-[22rem_minmax(0,1fr)] @3xl:gap-10">
        <Badge event={data.event} tag={`Fit ${m.score}/100`} first={first} rest={rest} sub={m.role} stub={m.meeting && <MeetingStub m={m.meeting} />} />
        <div className={sheet}>
          <Question title="Ask them first" text={m.ask} />
          <section><h4 className="sr-only">How good the fit is</h4><Holes label="Good for you" n={m.goodForYou} /><Holes label="Good for them" n={m.goodForThem} /></section>
          <Steps title="Why you fit" items={m.why} />
        </div>
      </div>
    </Page>
  );
}

function Shortlist({ data, go }: ScreenProps) {
  const r = data.recruiter;
  const stats = [[r.talked, "Candidates talked to"], [r.goodFits, "Good fits"], [r.meetings, "Meetings"], [r.waiting, "Waiting for you"]] as const;
  return (
    <Page>
      <header className="mb-6 space-y-2">
        <p className={lbl}>Check-in desk · {r.name}</p>
        <h3 className="font-display text-4xl font-black uppercase leading-none tracking-tight @2xl:text-6xl">{r.company}</h3>
        <p className={`text-[17px] ${MUTED}`}>{r.role} · {data.event}</p>
      </header>
      <dl className="mb-10 grid grid-cols-2 overflow-hidden rounded-xl border-2 border-[#0d4631] bg-[#fcf8ec] @3xl:grid-cols-4">
        {stats.map(([n, label], i) => (
          <div key={label} className={`flex flex-col-reverse justify-end gap-1.5 border-dashed border-[#0d4631]/70 p-4 @3xl:border-b-0 @3xl:border-r-2 @3xl:p-5 @3xl:last:border-r-0 ${i % 2 === 0 ? "border-r-2" : ""} ${i < 2 ? "border-b-2" : ""}`}>
            <dt className={`text-sm font-medium leading-tight ${MUTED}`}>{label}</dt><dd className="font-mono text-4xl font-bold leading-none tabular-nums">{n}</dd>
          </div>
        ))}
      </dl>
      <h4 className="sr-only">Candidates in order</h4>
      <ol className="grid items-stretch gap-8 @3xl:grid-cols-4 @3xl:gap-5">
        {r.candidates.map((c, i) => {
          const { first, rest } = words(c.name);
          return (
            <li key={c.id} className="flex">
              <Badge size="text-6xl @3xl:text-5xl" onClick={() => go("brief")} name={`${c.name}, ${c.headline}`} event={`No. ${i + 1}`} tag={`Fit ${c.score}/100`} first={first} rest={rest} sub={c.headline}
                stub={<span className="flex flex-wrap items-center justify-between gap-x-3 gap-y-3"><Stamp tone={candTone(c.status)}>{c.status}</Stamp>{c.time && <span className={`text-[#0d4631] ${big}`}>{c.time}</span>}</span>} />
            </li>
          );
        })}
      </ol>
    </Page>
  );
}

function Brief({ data, go }: ScreenProps) {
  const cs = data.recruiter.candidates;
  const c = cs[1];
  const { first, rest } = words(c.name);
  const btn = `inline-flex min-h-12 flex-1 items-center justify-center rounded-md border-2 border-[#0d4631] px-5 text-[17px] font-bold ${focus}`;
  return (
    <Page>
      <Back onClick={() => go("shortlist")}>Back to the list</Back>
      <div className="grid items-start gap-8 @3xl:grid-cols-[22rem_minmax(0,1fr)] @3xl:gap-10">
        <Badge event={`No. ${cs.indexOf(c) + 1}`} tag={`Fit ${c.score}/100`} first={first} rest={rest} sub={c.headline}
          stub={<span className="flex flex-wrap items-center justify-between gap-3"><Stamp tone={candTone(c.status)}>{c.status}</Stamp>{c.time && <span className={`text-[#0d4631] ${big}`}>{c.time}</span>}</span>} />
        <div className={sheet}>
          <Steps title="Why they fit" items={c.why} />
          <section className="space-y-1.5 border-l-4 border-[#b8350f] pl-4"><h4 className={`${lbl} text-[#b8350f]`}>Worth checking</h4><p className="text-[16px] leading-snug">{c.check}</p></section>
          <Question title="A first question" text={c.ask} />
          <div className="flex gap-3 border-t-2 border-dotted border-[#0d4631]/50 pt-5">
            <button onClick={() => go("shortlist")} className={`${btn} bg-[#0d4631] text-[#fcf8ec] hover:bg-[#16241d]`}>Accept</button>
            <button onClick={() => go("shortlist")} className={`${btn} bg-transparent text-[#0d4631] hover:bg-[#0d4631]/10`}>Decline</button>
          </div>
        </div>
      </div>
    </Page>
  );
}

const eventBadge: StyleVersion = {
  slug: "event-badge",
  name: "Event badge",
  idea: "Every match is a lanyard badge with a tear-off meeting stub, as at a real fair.",
  differences: ["Badges and a check-in list, not plain cards", "Deep green and orange-red ink on card stock", "Rubber stamps for status, time and stand in big digits"],
  screens: { results: Results, match: Match, shortlist: Shortlist, brief: Brief },
};
export default eventBadge;
