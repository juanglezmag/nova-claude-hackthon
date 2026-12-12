"use client";

import { useCallback, useState } from "react";
import { getAttendees, getEvent, type Attendee } from "@/lib/api";
import { useMyProfileId } from "@/lib/my-profile";
import { useLoad } from "@/lib/use-load";
import { Empty, ErrorBox, Loading } from "@/components/states";
import { Avatar, ButtonLink, SectionTitle } from "@/components/ui";

const SOURCE_LABEL: Record<Attendee["source"], string> = {
  dataset: "Attendee",
  nova: "Nova member",
  live: "Joined here",
  simulated: "Attendee",
};

const FIRST = 12; // a phone shows a dozen, then "Show everyone"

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
  {
    title: "Join in two minutes",
    body: "Your CV, what you are looking for and what you can offer. A voice intro if you like.",
  },
  {
    title: "Agents talk, you watch",
    body: "Your agent talks to the people most worth your time. Every conversation streams live.",
  },
  {
    title: "Only a double yes",
    body: "An intro happens only when both of you say yes, and nobody gets more than 4 requests.",
  },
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
              It has the awkward first five minutes with everyone worth meeting,
              and says no for you to the rest. You walk in knowing who to find,
              why, and what to ask.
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

      <section className="space-y-4">
        <SectionTitle
          aside={`${attendees.length} ${attendees.length === 1 ? "person" : "people"}`}
        >
          Who is coming
        </SectionTitle>
        {attendees.length === 0 ? (
          <Empty title="No one yet">Be the first to join.</Empty>
        ) : (
          <AttendeeList attendees={attendees} myId={myId} />
        )}
      </section>
    </div>
  );
}

function AttendeeList({ attendees, myId }: { attendees: Attendee[]; myId: string | null }) {
  const [all, setAll] = useState(false);
  // You first, then everyone else in the order the event lists them.
  const sorted = [...attendees.filter((a) => a.id === myId), ...attendees.filter((a) => a.id !== myId)];
  const shown = all ? sorted : sorted.slice(0, FIRST);
  return (
    <>
          <ul id="attendee-list" className="grid gap-x-8 sm:grid-cols-2">
            {shown.map((a) => (
              <li
                key={a.id}
                className="flex min-w-0 items-center gap-3 border-b border-line py-3.5"
              >
                <Avatar name={a.name} you={a.id === myId} />
                <div className="min-w-0 flex-1">
                  <p className="truncate font-medium">
                    {a.name}
                    {a.id === myId && (
                      <span className="font-normal text-neutral-500">
                        {" "}
                        (you)
                      </span>
                    )}
                  </p>
                  <p className="truncate text-sm text-neutral-500">
                    {[a.headline, a.city].filter(Boolean).join(", ") ||
                      "No headline yet"}
                  </p>
                </div>
                <span className="shrink-0 text-[13px] text-neutral-500">
                  {SOURCE_LABEL[a.source] ?? a.source}
                </span>
              </li>
            ))}
          </ul>
      {sorted.length > FIRST && (
        <button
          onClick={() => setAll((v) => !v)}
          aria-expanded={all}
          aria-controls="attendee-list"
          className="inline-flex min-h-11 items-center text-[15px] font-medium underline decoration-ink/30 underline-offset-4 hover:decoration-ink"
        >
          {all ? "Show fewer" : `Show all ${sorted.length} people`}
        </button>
      )}
    </>
  );
}

/** Two agents meeting: the logo's circles at poster size, with the overlap where a match happens. */
function Meeting() {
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
