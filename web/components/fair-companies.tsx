"use client";

import { useCallback } from "react";
import {
  getAttendees,
  getEvent,
  getEventAttendees,
  getEventPublic,
  type Attendee,
} from "@/lib/api";
import { useLoad } from "@/lib/use-load";
import { initials } from "@/components/ui";

/** Monogram colours: sober, from the site palette. Picked by name, so a company keeps its colour everywhere. */
const LOOKS = [
  "bg-mint text-ink",
  "bg-ink text-white",
  "border border-ink/15 bg-white text-ink",
  "bg-neutral-100 text-ink",
];

function lookOf(name: string) {
  let h = 0;
  for (const c of name) h = (h * 31 + c.charCodeAt(0)) >>> 0;
  return LOOKS[h % LOOKS.length];
}

/** First clause of the headline: "Hiring data engineers, Madrid" gives "Hiring data engineers". */
function short(headline: string) {
  return headline.split(/[,.;]/)[0].trim();
}

/** The companies with a stand at this event, as monogram tiles. People are counted, never listed. */
export function FairCompanies({ stands, people }: { stands: Attendee[]; people: number }) {
  return (
    <section className="space-y-4" aria-labelledby="companies-title">
      <div className="flex items-baseline justify-between gap-4">
        <h2 id="companies-title" className="font-display text-xl font-bold">
          Companies at this fair
        </h2>
        <p className="text-[15px] text-neutral-500 tabular-nums">
          {people} {people === 1 ? "candidate" : "candidates"} joined
        </p>
      </div>
      {stands.length === 0 ? (
        <p className="text-[15px] text-neutral-500">Stands are being set up.</p>
      ) : (
        <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3">
          {stands.map((s) => (
            <li key={s.id} className="flex min-w-0 flex-col gap-3 rounded-xl border border-line bg-white p-4">
              <span
                aria-hidden
                className={`inline-flex h-12 w-12 items-center justify-center rounded-lg font-display text-base font-bold ${lookOf(s.name)}`}
              >
                {initials(s.name)}
              </span>
              <div className="min-w-0">
                <p className="truncate font-display font-bold">{s.name}</p>
                {s.headline && <p className="line-clamp-2 text-sm text-neutral-500">{short(s.headline)}</p>}
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

/** Loads one event (or the default one) and its attendees; splits stands from people. */
export function useFair(slug?: string) {
  const fetchAll = useCallback(
    () =>
      slug
        ? Promise.all([getEventPublic(slug), getEventAttendees(slug)])
        : Promise.all([getEvent(), getAttendees()]),
    [slug],
  );
  const state = useLoad(fetchAll, "Could not load the event.");
  const data = state.data
    ? {
        event: state.data[0],
        stands: state.data[1].filter((a) => a.is_stand),
        people: state.data[1].filter((a) => !a.is_stand).length,
      }
    : null;
  return { ...state, data };
}
