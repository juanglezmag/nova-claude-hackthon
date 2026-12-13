"use client";

import { Chip } from "@/components/states";
import { Avatar, Button, Label, SectionTitle } from "@/components/ui";
import type { ScreenProps, StyleVersion } from "../types";

// The example to copy from: today's look, so the other versions have something to be compared with.

const card = "w-full rounded-xl border border-ink/20 bg-white p-5 text-left";

function Shell({ children }: { children: React.ReactNode }) {
  return <div className="min-h-full bg-white text-ink"><div className="mx-auto max-w-2xl space-y-6 px-4 py-6 @2xl:py-10">{children}</div></div>;
}

function Back({ onClick, children }: { onClick: () => void; children: React.ReactNode }) {
  return <button onClick={onClick} className="inline-flex min-h-11 items-center underline decoration-ink/30 underline-offset-4 hover:decoration-ink">{children}</button>;
}

function Score({ n }: { n: number }) {
  return <span className="shrink-0 font-display text-lg font-bold tabular-nums">{n}<span className="text-sm font-normal text-neutral-500">/100</span></span>;
}

function Dots({ label, n }: { label: string; n: number }) {
  return (
    <p className="flex items-center gap-2 text-[13px] font-medium text-neutral-500">
      {label}
      <span role="img" aria-label={`${n} out of 5`} className="flex gap-1">{[1, 2, 3, 4, 5].map((i) => <span key={i} className={`h-2.5 w-2.5 rounded-full ${i <= n ? "bg-cobalt" : "bg-ink/35"}`} />)}</span>
    </p>
  );
}

function Why({ title, items }: { title: string; items: string[] }) {
  return <div className="space-y-1.5"><Label>{title}</Label><ul className="list-disc space-y-1 pl-5 text-[15px]">{items.map((w) => <li key={w}>{w}</li>)}</ul></div>;
}

function Results({ data, go }: ScreenProps) {
  const { seeker } = data;
  return (
    <Shell>
      <div className="space-y-2">
        <h3 className="font-display text-3xl font-bold tracking-tight">{seeker.matches.length} worth meeting</h3>
        <p className="text-neutral-600">Your agent had {seeker.conversations} conversations at {data.event}.</p>
      </div>
      <ul className="space-y-3">
        {seeker.matches.map((m) => (
          <li key={m.id}>
            <button onClick={() => go("match")} className={`${card} transition-colors hover:border-ink/50`}>
              <span className="flex items-start gap-3">
                <Avatar name={m.company} />
                <span className="min-w-0 flex-1"><span className="block font-semibold">{m.company}</span><span className="block text-[15px] text-neutral-600">{m.role}</span></span>
                <Score n={m.score} />
              </span>
              {m.meeting && <span className="mt-4 flex items-center justify-between gap-3 border-t border-line pt-3 text-[15px]"><span>{m.meeting.time} · {m.meeting.place}</span><Chip tone={m.meeting.status === "Confirmed" ? "good" : "muted"}>{m.meeting.status}</Chip></span>}
            </button>
          </li>
        ))}
      </ul>
      <div className="space-y-2">
        <SectionTitle>Your agent said no for you</SectionTitle>
        {seeker.saidNo.map((n) => <p key={n.company} className="text-[15px] text-neutral-600"><b className="font-medium text-ink">{n.company}.</b> {n.reason}</p>)}
      </div>
    </Shell>
  );
}

function Match({ data, go }: ScreenProps) {
  const m = data.seeker.matches[0];
  return (
    <Shell>
      <Back onClick={() => go("results")}>Back to results</Back>
      <div className="space-y-5 rounded-xl border border-cobalt bg-white p-5 ring-1 ring-cobalt">
        <div className="flex items-start gap-3"><Avatar name={m.company} /><div className="min-w-0 flex-1"><h3 className="text-xl font-semibold">{m.company}</h3><p className="text-[15px] text-neutral-600">{m.role}</p></div><Score n={m.score} /></div>
        {m.meeting && <div className="flex items-center justify-between gap-3 rounded-lg bg-wash p-4"><div><p className="font-display text-2xl font-bold tabular-nums">{m.meeting.time}</p><p className="text-[15px]">{m.meeting.day} · {m.meeting.place}</p></div><Chip tone="good">{m.meeting.status}</Chip></div>}
        <div className="space-y-1.5"><Label>Ask them first</Label><p className="text-lg font-medium leading-snug">{m.ask}</p></div>
        <div className="flex flex-wrap gap-x-6 gap-y-2"><Dots label="Good for you" n={m.goodForYou} /><Dots label="Good for them" n={m.goodForThem} /></div>
        <Why title="Why you fit" items={m.why} />
      </div>
    </Shell>
  );
}

function Shortlist({ data, go }: ScreenProps) {
  const r = data.recruiter;
  const stats = [[r.talked, "Candidates talked to"], [r.goodFits, "Good fits"], [r.meetings, "Meetings"], [r.waiting, "Waiting for you"]] as const;
  return (
    <Shell>
      <div className="space-y-2"><h3 className="font-display text-3xl font-bold tracking-tight">{r.company}</h3><p className="text-neutral-600">{r.role} · {data.event}</p></div>
      <dl className="grid grid-cols-2 gap-2 @2xl:grid-cols-4">
        {stats.map(([n, label]) => <div key={label} className="flex flex-col-reverse justify-end rounded-xl border border-ink/20 p-4"><dt className="text-sm text-neutral-600">{label}</dt><dd className="font-display text-2xl font-bold tabular-nums">{n}</dd></div>)}
      </dl>
      <ul className="space-y-2">
        {r.candidates.map((c) => (
          <li key={c.id}>
            <button onClick={() => go("brief")} className={`${card} flex items-center gap-3 p-4 transition-colors hover:border-ink/50`}>
              <Avatar name={c.name} />
              <span className="min-w-0 flex-1"><span className="block font-semibold">{c.name}</span><span className="block text-[15px] text-neutral-600">{c.headline}</span><span className="mt-1.5 block text-sm text-neutral-500">{c.status}{c.time ? ` · ${c.time}` : ""}</span></span>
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
      <Back onClick={() => go("shortlist")}>Back to the list</Back>
      <div className="space-y-5 rounded-xl border border-ink/20 bg-white p-5">
        <div className="flex items-start gap-3"><Avatar name={c.name} /><div className="min-w-0 flex-1"><h3 className="text-xl font-semibold">{c.name}</h3><p className="text-[15px] text-neutral-600">{c.headline}</p></div><Score n={c.score} /></div>
        <Why title="Why they fit" items={c.why} />
        <div className="space-y-1.5"><Label>Worth checking</Label><p className="text-[15px]">{c.check}</p></div>
        <div className="space-y-1.5"><Label>A first question</Label><p className="text-lg font-medium leading-snug">{c.ask}</p></div>
        <div className="flex gap-3"><Button className="flex-1" onClick={() => go("shortlist")}>Accept</Button><Button variant="secondary" className="flex-1" onClick={() => go("shortlist")}>Decline</Button></div>
      </div>
    </Shell>
  );
}

const today: StyleVersion = {
  slug: "today",
  name: "Today",
  idea: "The look the app has now, to compare the others with.",
  differences: ["White, black and one blue", "Blue always means yes", "Plain cards with thin lines"],
  screens: { results: Results, match: Match, shortlist: Shortlist, brief: Brief },
};
export default today;
