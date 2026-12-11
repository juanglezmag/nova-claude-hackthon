"use client";

import Link from "next/link";
import { useCallback } from "react";

import { getAttendees, getEvent, type Attendee } from "@/lib/api";
import { useMyProfileId } from "@/lib/my-profile";
import { useLoad } from "@/lib/use-load";
import { Chip, Empty, ErrorBox, Loading } from "@/components/states";

const SOURCE_LABEL: Record<Attendee["source"], string> = {
  dataset: "Attendee",
  nova: "Nova member",
  live: "Joined here",
};

function formatDates(starts: string, ends: string): string {
  const s = new Date(starts);
  const e = new Date(ends);
  if (isNaN(s.getTime()) || isNaN(e.getTime())) return `${starts} to ${ends}`;
  const opts: Intl.DateTimeFormatOptions = { day: "numeric", month: "long", timeZone: "Europe/Madrid" };
  const year = e.toLocaleDateString("en-GB", { year: "numeric", timeZone: "Europe/Madrid" });
  return `${s.toLocaleDateString("en-GB", opts)} to ${e.toLocaleDateString("en-GB", opts)} ${year}`;
}

export function EventView() {
  const fetchAll = useCallback(() => Promise.all([getEvent(), getAttendees()]), []);
  const { data, error, retry } = useLoad(fetchAll, "Could not load the event.");
  const myId = useMyProfileId();

  if (error) return <ErrorBox message={error} onRetry={retry} />;
  if (!data) return <Loading label="Loading event…" />;
  const [event, attendees] = data;

  return (
    <div className="space-y-8">
      <section className="space-y-3">
        <p className="text-sm text-zinc-500">
          {formatDates(event.starts, event.ends)}, {event.city}
        </p>
        <h1 className="text-2xl font-semibold leading-tight tracking-tight sm:text-3xl">{event.name}</h1>
        <p className="text-zinc-700">{event.theme}</p>
        <div className="flex flex-wrap gap-3 pt-2">
          <Link href="/join" className="rounded-md bg-zinc-900 px-4 py-2 text-sm font-medium text-white hover:bg-zinc-700">
            Join and send your agent
          </Link>
          {myId && (
            <Link href={`/results/${myId}`} className="rounded-md border border-zinc-300 bg-white px-4 py-2 text-sm font-medium hover:bg-zinc-50">
              My results
            </Link>
          )}
        </div>
      </section>

      <section className="space-y-3">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-zinc-500">Attendees ({attendees.length})</h2>
        {attendees.length === 0 ? (
          <Empty>No attendees yet. Be the first to join.</Empty>
        ) : (
          <ul className="divide-y divide-zinc-200 rounded-md border border-zinc-200 bg-white">
            {attendees.map((a) => (
              <li key={a.id} className="flex items-start justify-between gap-3 px-4 py-3">
                <div className="min-w-0">
                  <p className="font-medium">{a.name}</p>
                  <p className="text-sm text-zinc-600">{[a.headline, a.city].filter(Boolean).join(", ")}</p>
                </div>
                <Chip>{SOURCE_LABEL[a.source] ?? a.source}</Chip>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
