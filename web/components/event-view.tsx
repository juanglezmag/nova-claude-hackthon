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
  { title: "Tell it who you are", body: "Upload your CV, or connect Claude, ChatGPT or Instinct." },
  { title: "Your agent talks to every company", body: "Before you arrive, it has a short chat with each stand's agent." },
  { title: "You meet when both want to", body: "If you and the company both say yes, you get a time at their stand and notes on what to talk about." },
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
      {/* Full-bleed colour field. The promise leads; the event is the context. */}
      <section className="-mt-8 mx-[calc(50%-50vw)] bg-mint sm:-mt-10">
        <div className="mx-auto grid max-w-5xl items-center gap-10 px-4 py-12 sm:px-6 sm:py-16 lg:grid-cols-[minmax(0,1fr)_18rem]">
          <div>
            <p className="text-[15px] font-medium">
              {event.name.split(":")[0]}, {event.city},{" "}
              {formatDates(event.starts, event.ends)}
            </p>
            <h1 className="mt-3 max-w-[16ch] font-display text-[40px] font-bold leading-[1.02] tracking-tight text-balance sm:text-[60px]">
              Your agent meets the room before you do.
            </h1>
            <p className="mt-5 max-w-[46ch] text-lg leading-snug">
              It talks to everyone first and says no for you. You walk in
              knowing who to find and what to ask.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-3">
              {myId ? (
                <>
                  <ButtonLink href={`/results/${myId}`}>
                    See who to meet
                  </ButtonLink>
                  <ButtonLink
                    href="/join"
                    variant="secondary"
                    className="border-ink/25 bg-transparent"
                  >
                    Join as someone else
                  </ButtonLink>
                </>
              ) : (
                <ButtonLink href="/join">Join and send your agent</ButtonLink>
              )}
            </div>
          </div>
          <Meeting />
        </div>
      </section>

      <Steps />

      <FairCompanies stands={attendees.filter((a) => a.is_stand)} people={attendees.filter((a) => !a.is_stand).length} />
    </div>
  );
}

/** Two agents meeting: the logo's circles at poster size, with the overlap where a match happens. */
export function Meeting() {
  return (
    <svg
      viewBox="0 0 280 220"
      role="img"
      aria-label="Two agents meeting"
      className="hidden w-full max-w-72 lg:block"
    >
      <defs>
        <clipPath id="meet-left">
          <circle cx="105" cy="110" r="86" />
        </clipPath>
      </defs>
      <circle
        cx="105"
        cy="110"
        r="86"
        fill="#fff"
        stroke="#0a0a0a"
        strokeWidth="3"
      />
      <circle
        cx="175"
        cy="110"
        r="86"
        fill="none"
        stroke="#0a0a0a"
        strokeWidth="3"
      />
      <circle
        cx="175"
        cy="110"
        r="86"
        fill="#0a0a0a"
        clipPath="url(#meet-left)"
      />
      <g fill="#fff">
        <rect x="124" y="92" width="32" height="5" rx="2.5" />
        <rect x="124" y="104" width="24" height="5" rx="2.5" />
        <rect x="132" y="116" width="24" height="5" rx="2.5" />
        <rect x="128" y="128" width="28" height="5" rx="2.5" />
      </g>
      <g fill="#0a0a0a">
        <circle cx="62" cy="110" r="7" />
        <circle cx="218" cy="110" r="7" />
      </g>
    </svg>
  );
}

/** The three steps, short. Shared by the landing and the fair page. */
export function Steps() {
  return (
    <ol className="grid gap-px overflow-hidden rounded-xl border border-ink bg-ink sm:grid-cols-3">
      {STEPS.map((s, i) => (
        <li key={s.title} className="bg-white px-5 py-5">
          <p className="font-display text-sm font-bold tabular-nums text-neutral-500">
            {i + 1}
          </p>
          <p className="mt-1 font-display text-lg font-bold leading-tight">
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
