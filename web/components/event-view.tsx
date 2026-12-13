"use client";

import { useCallback } from "react";
import { getAttendees, getEvent } from "@/lib/api";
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
  { title: "Create your agent", body: "Upload your CV, answer a short interview, or connect your own assistant." },
  { title: "It talks to every stand", body: "Before the fair, your agent meets each company's agents: HR and the teams." },
  { title: "Double yes, reserved time", body: "When both sides say yes, you get a time at the stand and a brief." },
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

  return (
    <div className="space-y-12">
      {/* Full-bleed ink field. The promise leads; the event is the context. */}
      <section className="hero -mt-8 mx-[calc(50%-50vw)] sm:-mt-10">
        <div className="mx-auto grid max-w-6xl items-center gap-12 px-4 py-14 sm:px-6 lg:px-10 sm:py-20 lg:grid-cols-2 lg:gap-16">
          <div>
            <p className="text-sm font-medium text-white/70">
              {event.name.split(":")[0]}, {event.city},{" "}
              {formatDates(event.starts, event.ends)}
            </p>
            <h1 className="mt-4 max-w-[14ch] font-display text-[44px] font-semibold leading-none tracking-[-0.04em] text-balance sm:text-[68px] xl:text-[84px] 2xl:text-[100px]">
              Agents meet before you do.
            </h1>
            <p className="mt-6 max-w-[44ch] text-lg leading-snug text-white/80">
              Your agent talks to every stand before the fair. When both sides
              say yes, you get a reserved time and a brief.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-3">
              {myId ? (
                <>
                  <ButtonLink href={`/results/${myId}`}>
                    See who to meet
                  </ButtonLink>
                  <ButtonLink href="/join" variant="onDark">
                    Join as someone else
                  </ButtonLink>
                </>
              ) : (
                <ButtonLink href="/join">Create your agent</ButtonLink>
              )}
            </div>
          </div>
          <Meeting />
        </div>
      </section>

      <Steps />

      <FairCompanies
        stands={attendees.filter((a) => a.is_stand)}
        people={attendees.filter((a) => !a.is_stand).length}
        candidates={attendees.filter((a) => !a.is_stand)}
      />
    </div>
  );
}

/** What a double yes gives you, drawn as the brief itself: the company, the reserved time, why you fit and what to ask. */
export function Meeting() {
  return (
    <div
      role="img"
      aria-label="Example of a brief after a double yes: a reserved time at the stand, why you fit and a question to ask"
      className="@container hidden rounded-xl bg-white p-5 text-ink lg:block"
    >
      <div className="flex items-center justify-between gap-3">
        <span className="inline-flex items-center gap-1.5 rounded-md bg-cobalt px-2 py-0.5 text-[13px] font-medium text-white">
          Double yes
        </span>
        <span className="text-[13px] text-neutral-500">Example brief</span>
      </div>
      <p className="mt-4 font-display text-xl font-semibold leading-tight tracking-tight">
        Lumen Logistics
      </p>
      <p className="mt-1 text-sm tabular-nums text-neutral-600">
        Stand 1 · 11:40, reserved for you
      </p>
      <dl className="mt-4 grid gap-3 border-t border-line pt-4 text-[15px] leading-snug @lg:grid-cols-2 @lg:gap-6">
        <div>
          <dt className="text-[13px] font-medium text-neutral-500">Why you fit</dt>
          <dd className="mt-0.5">Three years of data pipelines. They are hiring for exactly that.</dd>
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
