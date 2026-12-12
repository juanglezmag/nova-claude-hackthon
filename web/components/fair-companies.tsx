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
  { tile: "bg-[#b8f5d0]", band: "bg-[#b8f5d0]" }, // mint, the site's own
  { tile: "bg-[#cfe3ff]", band: "bg-[#cfe3ff]" }, // sky
  { tile: "bg-[#e3dbff]", band: "bg-[#e3dbff]" }, // lilac
  { tile: "bg-[#ffdcc7]", band: "bg-[#ffdcc7]" }, // peach
  { tile: "bg-[#fff0a8]", band: "bg-[#fff0a8]" }, // lemon
  { tile: "bg-[#ffd3df]", band: "bg-[#ffd3df]" }, // rose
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
    <section className="mx-[calc(50%-50vw)] bg-neutral-50 pb-14 pt-10" aria-labelledby="companies-title">
      <div className="mx-auto max-w-5xl space-y-5 px-4 sm:px-6">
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
        <ul className="grid gap-3 sm:grid-cols-2">
          {stands.map((s, i) => (
            <li key={s.id} className="relative flex min-w-0 flex-col justify-between gap-5 overflow-hidden rounded-xl border border-ink/10 bg-white p-5 pt-6 shadow-[0_1px_2px_rgba(0,0,0,0.04)]">
              <span aria-hidden className={`absolute inset-x-0 top-0 h-1.5 ${lookOf(s.name).band}`} />
              <div className="flex min-w-0 items-start gap-4">
                <span
                  aria-hidden
                  className={`inline-flex h-14 w-14 shrink-0 items-center justify-center rounded-xl font-display text-lg font-bold text-ink ${lookOf(s.name).tile}`}
                >
                  {initials(s.name)}
                </span>
                <div className="min-w-0">
                  <p className="truncate font-display text-lg font-bold leading-tight">{s.name}</p>
                  <p className="mt-1 line-clamp-2 text-[15px] leading-snug text-neutral-600">
                    {s.headline ? short(s.headline) : "Recruiting at this fair"}
                  </p>
                </div>
              </div>
              <div className="flex flex-wrap items-center justify-between gap-3 border-t border-line pt-3 text-sm">
                <span className="font-medium tabular-nums text-neutral-500">Stand {i + 1}</span>
                <span className="inline-flex items-center gap-2 rounded-full bg-mint/60 px-3 py-1 font-medium">
                  <span aria-hidden className="h-2 w-2 rounded-full bg-emerald-600" />
                  Agent ready to talk to yours
                </span>
              </div>
            </li>
          ))}
        </ul>
      )}
      </div>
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
