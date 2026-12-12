"use client";

import { useCallback } from "react";
import Link from "next/link";
import { getAttendees, getEvent } from "@/lib/api";
import { useIntros } from "@/lib/use-intros";
import { dayLabel, timeLabel } from "@/lib/meetings";
import { bookedMeeting } from "@/components/meeting-booked";
import { useMyProfileId } from "@/lib/my-profile";
import { useLoad } from "@/lib/use-load";
import { ErrorBox, Loading } from "@/components/states";
import { FairCompanies } from "@/components/fair-companies";
import { ButtonLink } from "@/components/ui";

function formatDates(starts: string, ends: string): string {
  const s = new Date(starts);
  const e = new Date(ends);
  if (isNaN(s.getTime()) || isNaN(e.getTime())) return `${starts} to ${ends}`;
  const tz = "Europe/Madrid";
  const day = (d: Date) =>
    d.toLocaleDateString("en-GB", { day: "numeric", timeZone: tz });
  const month = (d: Date) =>
    d.toLocaleDateString("en-GB", { month: "long", timeZone: tz });
  const year = e.toLocaleDateString("en-GB", { year: "numeric", timeZone: tz });
  return month(s) === month(e)
    ? `${day(s)} to ${day(e)} ${month(e)} ${year}`
    : `${day(s)} ${month(s)} to ${day(e)} ${month(e)} ${year}`;
}

const STEPS = [
  { title: "Create your agent", body: "Use a CV, a short form or your own assistant. Tell it what matters to you." },
  { title: "Check the fit", body: "Your agent talks to shortlisted stands and attendees. Read the questions and answers." },
  { title: "Choose who to meet", body: "See why a role fits and what to ask. Review meeting proposals in your agenda." },
];

export function EventView() {
  const fetchAll = useCallback(
    () => Promise.all([getEvent(), getAttendees()]),
    [],
  );
  const { data, error, retry } = useLoad(fetchAll, "Could not load the event.");
  const myId = useMyProfileId();

  if (error) return <ErrorBox message={error} onRetry={retry} />;
  if (!data) return <Loading label="Loading event…" />;
  const [event, attendees] = data;
  const joined = myId && attendees.some((a) => a.id === myId && !a.is_stand);

  return (
    <div className="space-y-12">
      {/* Full-bleed ink field. The promise leads; the event is the context. */}
      <section className="hero -mt-8 mx-[calc(50%-50vw)] sm:-mt-10">
        <div className="mx-auto grid max-w-5xl items-center gap-7 px-4 py-8 sm:px-6 sm:py-12 lg:grid-cols-[minmax(0,1fr)_21rem] lg:gap-12 lg:py-20">
          <div>
            <p className="text-sm font-medium text-white/70">
              {event.name.split(":")[0]}, {event.city},{" "}
              {formatDates(event.starts, event.ends)}
            </p>
            <h1 className="mt-4 max-w-[14ch] font-display text-[44px] font-semibold leading-none tracking-[-0.04em] text-balance sm:text-[68px]">
              Agents meet before you do.
            </h1>
            <p className="mt-5 max-w-[44ch] text-lg leading-snug text-white/80">
              Before the job fair, your agent asks about roles at selected stands.
              Find out where you fit, what to ask and who to meet.
            </p>
            <div className="mt-6 flex flex-wrap items-center gap-x-5 gap-y-2">
              {myId ? (
                <>
                  <ButtonLink href={`/results/${myId}`}>
                    See who to meet
                  </ButtonLink>
                  <ButtonLink href={`/meetings/${myId}`} variant="onDark">My meetings</ButtonLink>
                </>
              ) : (
                <>
                  <ButtonLink href="/join">Create your agent</ButtonLink>
                  <Link href="/join?as=recruiter" className="inline-flex min-h-11 items-center text-[15px] font-medium text-white underline decoration-white/40 underline-offset-4 hover:decoration-white">I’m recruiting</Link>
                </>
              )}
            </div>
          </div>
          {joined ? <AgendaPreview pid={myId} /> : <Meeting />}
        </div>
      </section>

      {!joined && <Steps />}

      <FairCompanies
        stands={attendees.filter((a) => a.is_stand)}
        candidates={attendees.filter((a) => !a.is_stand)}
      />
    </div>
  );
}

/** Never show an illustrative appointment in place of a returning candidate’s own agenda. */
function AgendaPreview({ pid }: { pid: string }) {
  const { intros, error } = useIntros(pid);
  const meetings = (intros ?? []).filter((i) => bookedMeeting(i)).sort((a, b) => Date.parse(a.meeting!.at) - Date.parse(b.meeting!.at));
  const next = meetings.find((i) => i.meeting?.status === "confirmed") ?? meetings[0];
  const m = bookedMeeting(next);
  return (
    <div className="w-full max-w-md space-y-3 rounded-xl bg-white p-5 text-ink">
      <p className="text-sm font-medium text-cobalt">{m ? (m.status === "confirmed" ? "Confirmed meeting" :
        m.proposed_by_you ? "Request sent · Awaiting confirmation" : "Time proposed · Your reply needed") : "Your meetings"}</p>
      {m ? (
        <>
          <p className="break-words font-display text-xl font-semibold">{next.other_name}</p>
          <p className="text-[15px] tabular-nums">{dayLabel(m.at)} · {timeLabel(m.at)} Madrid<br />{m.place}</p>
          <Link className="inline-flex min-h-11 items-center underline underline-offset-4" href={`/meetings/${pid}`}>See all meetings</Link>
        </>
      ) : <p>{!intros ? error ? "Could not load your agenda." : "Checking your agenda…" : "No meetings scheduled. Choose a stand below to check available times."}</p>}
      <a className="flex min-h-11 items-center border-t border-line pt-2 text-[15px] font-medium" href="#companies-title">Find a stand ↓</a>
    </div>
  );
}

/** A sample proposal, clearly separate from a real booking. */
export function Meeting() {
  return (
    <div
      className="w-full max-w-md rounded-xl bg-white p-4 text-ink sm:p-5"
    >
      <div className="flex items-center justify-between gap-3">
        <span className="inline-flex items-center gap-1.5 rounded-md bg-cobalt px-2 py-0.5 text-[13px] font-medium text-white">
          Proposed meeting
        </span>
        <span className="text-[13px] text-neutral-500">Example brief</span>
      </div>
      <p className="mt-4 font-display text-xl font-semibold leading-tight tracking-tight">
        Lumen Logistics
      </p>
      <p className="mt-1 text-sm tabular-nums text-neutral-600">
        Stand 1 · 11:45 · Awaiting confirmation
      </p>
      <dl className="mt-4 space-y-3 border-t border-line pt-4 text-[15px] leading-snug">
        <div>
          <dt className="text-[13px] font-medium text-neutral-500">Why you fit</dt>
          <dd className="mt-0.5">They need a data engineer with your three years of pipeline experience.</dd>
        </div>
        <div>
          <dt className="text-[13px] font-medium text-neutral-500">Ask them</dt>
          <dd className="mt-0.5 font-medium">“How is the data team split between platform and analytics?”</dd>
        </div>
      </dl>
    </div>
  );
}

/** The three steps, short. Shared by the landing and the fair page. */
export function Steps() {
  return (
    <ol className="grid gap-px overflow-hidden rounded-xl border border-line bg-line sm:grid-cols-3">
      {STEPS.map((s, i) => (
        <li key={s.title} className="bg-white px-5 py-5">
          <p className="text-sm font-medium tabular-nums text-cobalt">
            {String(i + 1).padStart(2, "0")}
          </p>
          <p className="mt-2 font-display text-lg font-semibold leading-tight tracking-tight">
            {s.title}
          </p>
          <p className="mt-1.5 text-[15px] leading-snug text-neutral-600">
            {s.body}
          </p>
        </li>
      ))}
    </ol>
  );
}
