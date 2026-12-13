"use client";

import { useState } from "react";
import { Chip, Empty } from "@/components/states";
import { Announce, BriefShell, CandidateRow, StatRow, TabBar, useBrief, type TabId } from "@/components/stand-board";
import { Avatar, Button, Label, PageTitle, SectionTitle } from "@/components/ui";
import {
  DEMO_CANDIDATES,
  DEMO_ROLE,
  accept,
  cancel,
  decline,
  eventText,
  meetingTime,
  notThisTime,
  schedule,
  shortlist,
  startDemo,
  stats,
  undo,
  waitlist,
  type DemoCandidate,
  type DemoEvent,
  type DemoState,
} from "@/lib/recruiter-demo";
import { setDemo } from "@/lib/recruiter-demo-store";

const linkBtn = "inline-flex min-h-11 items-center text-[15px] underline decoration-ink/30 underline-offset-4 hover:decoration-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-cobalt";

/** The demo stand: invented candidates, everything local. Nothing here is sent anywhere. */
export function DemoStand({ state }: { state: DemoState }) {
  const [tab, setTab] = useState<TabId>("shortlist");
  const [note, setNote] = useState("");
  const brief = useBrief();
  const find = (id: string) => DEMO_CANDIDATES.find((c) => c.id === id)!;

  function run(f: (s: DemoState, id: string) => { state: DemoState; event: DemoEvent }, id: string) {
    const r = f(state, id);
    setDemo(r.state);
    setNote(eventText(r.event));
  }

  const n = stats(state);
  const short = shortlist(state);
  const wait = waitlist(state).map(find);
  const sched = schedule(state);
  const out = notThisTime(state);
  const open = brief.openId ? find(brief.openId) : null;

  return (
    <div className="space-y-8">
      <div className="space-y-4">
        <p className="inline-flex min-h-8 items-center rounded-md bg-ink px-3 text-sm font-medium text-white">Demo · invented candidates</p>
        <PageTitle title="Demo stand">
          <p className="mb-1 break-words font-medium text-ink">{state.company}</p>
          <p>
            A practice stand. Everyone here is made up, and nothing leaves this tab. Sample role: {DEMO_ROLE}. You have {sched.length} meeting slots of 15 minutes.
          </p>
        </PageTitle>
        <p className="flex flex-wrap items-center gap-x-4 text-[15px] text-neutral-600">
          <span>Demo as {state.recruiter}</span>
          <button
            type="button"
            className={linkBtn}
            onClick={() => {
              setDemo(startDemo(state.company, state.recruiter, new Date()));
              setNote("Started over. The candidates are back on the shortlist.");
              setTab("shortlist");
              brief.close();
            }}
          >
            Start over
          </button>
          <button type="button" className={linkBtn} onClick={() => setDemo(null)}>
            Leave demo
          </button>
        </p>
      </div>

      <StatRow
        items={[
          { label: "Candidates talked to", value: n.talked },
          { label: "Good fits", value: n.goodFits },
          { label: "Meetings", value: n.meetings },
          { label: "Waiting", value: n.waiting },
        ]}
      />
      <Announce text={note} />

      {open ? (
        <DemoBrief
          c={open}
          state={state}
          onBack={brief.close}
          onAccept={() => run(accept, open.id)}
          onDecline={() => run(decline, open.id)}
          onUndo={() => run(undo, open.id)}
          onCancel={() => run(cancel, open.id)}
        />
      ) : (
        <div className="space-y-5">
          <TabBar
            value={tab}
            onChange={setTab}
            tabs={[
              { id: "shortlist", label: "Shortlist", count: short.length },
              { id: "waitlist", label: "Waitlist", count: wait.length },
              { id: "schedule", label: "Schedule", count: n.meetings },
              { id: "declined", label: "Not this time", count: out.length },
            ]}
          />
          {tab === "shortlist" && (
            <section aria-label="Shortlist" className="space-y-3">
              <p className="text-[15px] text-neutral-600">Best fit first. Open someone to see why, then accept or decline.</p>
              {short.length === 0 ? (
                <Empty title="All answered">Everyone has an answer. Check the schedule and the waitlist.</Empty>
              ) : (
                <ul className="grid gap-2 lg:grid-cols-2 lg:gap-3 2xl:grid-cols-3">
                  {short.map((c) => (
                    <CandidateRow key={c.id} id={c.id} name={c.name} headline={c.headline} score={c.score} onOpen={brief.open} />
                  ))}
                </ul>
              )}
            </section>
          )}
          {tab === "waitlist" && (
            <section aria-label="Waitlist" className="space-y-3">
              <p className="text-[15px] text-neutral-600">Accepted while every slot was taken, best fit first. If a meeting is cancelled, the first one here gets its slot.</p>
              {wait.length === 0 ? (
                <Empty title="Nobody waiting">Accept more than {sched.length} people and the extra ones wait here.</Empty>
              ) : (
                <ul className="grid gap-2 lg:grid-cols-2 lg:gap-3 2xl:grid-cols-3">
                  {wait.map((c, i) => (
                    <CandidateRow key={c.id} id={c.id} name={c.name} headline={c.headline} score={c.score} right={<Chip>{`Number ${i + 1}`}</Chip>} onOpen={brief.open} />
                  ))}
                </ul>
              )}
            </section>
          )}
          {tab === "schedule" && (
            <section aria-label="Schedule" className="space-y-3">
              <SectionTitle aside={`${n.meetings} of ${sched.length} slots`}>Today</SectionTitle>
              <ul className="grid gap-2 lg:grid-cols-2 lg:gap-3 2xl:grid-cols-3">
                {sched.map((s, i) => {
                  const next = s.candidate && sched.findIndex((x) => x.candidate) === i;
                  return s.candidate ? (
                    <CandidateRow key={s.time} id={s.candidate.id} name={s.candidate.name} headline={s.candidate.headline} sub={s.time} right={next ? <Chip tone="good">Next</Chip> : undefined} lit onOpen={brief.open} />
                  ) : (
                    <li key={s.time} className="flex min-h-14 items-center gap-3 rounded-xl border border-dashed border-ink/25 p-3 text-neutral-600">
                      <span className="w-14 font-display text-lg font-semibold tabular-nums text-ink">{s.time}</span>
                      <span>Free slot</span>
                    </li>
                  );
                })}
              </ul>
            </section>
          )}
          {tab === "declined" && (
            <section aria-label="Not this time" className="space-y-3">
              {out.length === 0 ? (
                <Empty title="Nobody here">People you decline, or whose meeting you cancel, show up here. You can undo.</Empty>
              ) : (
                <ul className="grid gap-2 lg:grid-cols-2 lg:gap-3 2xl:grid-cols-3">
                  {out.map((c) => (
                    <CandidateRow key={c.id} id={c.id} name={c.name} headline={c.headline} right={<Chip tone="muted">{state.status[c.id] === "cancelled" ? "Cancelled" : "Declined"}</Chip>} onOpen={brief.open} />
                  ))}
                </ul>
              )}
            </section>
          )}
        </div>
      )}
    </div>
  );
}

function DemoBrief({ c, state, onBack, onAccept, onDecline, onUndo, onCancel }: { c: DemoCandidate; state: DemoState; onBack: () => void; onAccept: () => void; onDecline: () => void; onUndo: () => void; onCancel: () => void }) {
  const st = state.status[c.id];
  const time = meetingTime(state, c.id);
  const place = waitlist(state).indexOf(c.id) + 1;
  const full = state.slots.every((x) => x.id);
  return (
    <BriefShell title={c.name} onBack={onBack}>
      <div className="space-y-5 rounded-xl border border-ink/20 p-5">
        <div className="flex items-start gap-3">
          <Avatar name={c.name} lit={st === "booked"} />
          <div className="min-w-0 flex-1">
            <p className="break-words font-display text-lg font-semibold leading-tight">{c.name}</p>
            <p className="break-words text-[15px] leading-snug text-neutral-600">{c.headline}</p>
            <p className="mt-1 text-sm text-neutral-500">Invented candidate</p>
          </div>
          <p className="shrink-0 text-right">
            <span className="font-display text-xl font-semibold tabular-nums">{c.score}</span>
            <span className="text-sm text-neutral-500">/100</span>
          </p>
        </div>
        <div className="space-y-1">
          <Label>Why they fit</Label>
          <ul className="list-disc space-y-1 pl-5 text-[15px] leading-snug">
            {c.why.map((w) => (
              <li key={w}>{w}</li>
            ))}
          </ul>
        </div>
        <div className="space-y-1">
          <Label>Worth checking</Label>
          <p className="text-[15px] leading-snug">{c.check}</p>
        </div>
        <div className="space-y-1">
          <Label>A first question</Label>
          <p className="text-[15px] leading-snug">{c.ask}</p>
        </div>
        {st === "booked" && (
          <div className="border-t border-line pt-4">
            <Label>Meeting</Label>
            <p className="font-display text-xl font-bold tabular-nums">{time}</p>
          </div>
        )}
        {st === "waitlist" && <p className="border-t border-line pt-4 text-[15px]">On the waitlist, number {place}. All slots are taken.</p>}
        <div className="flex flex-wrap items-center gap-3">
          {st === "new" && (
            <>
              <Button onClick={onAccept} className="flex-1 sm:flex-none">
                {full ? "Add to waitlist" : "Accept"}
              </Button>
              <Button variant="secondary" onClick={onDecline} className="flex-1 sm:flex-none">
                Decline
              </Button>
            </>
          )}
          {st === "waitlist" && (
            <Button variant="secondary" onClick={onDecline}>
              Decline
            </Button>
          )}
          {st === "booked" && (
            <Button variant="secondary" onClick={onCancel}>
              Cancel meeting
            </Button>
          )}
          {(st === "declined" || st === "cancelled") && <Button onClick={onUndo}>Undo</Button>}
        </div>
      </div>
    </BriefShell>
  );
}
