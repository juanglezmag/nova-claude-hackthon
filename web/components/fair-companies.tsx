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
import { Avatar, initials } from "@/components/ui";

/** First clause of the headline: "Hiring data engineers, Madrid" gives "Hiring data engineers". */
function short(headline: string) {
  return headline.split(/[,.;]/)[0].trim();
}

/** Stands grouped by company, in the order the organiser listed them. A stand with no company is its own. */
function byCompany(stands: Attendee[]): [string, Attendee[]][] {
  const groups = new Map<string, Attendee[]>();
  for (const s of stands) {
    const key = s.company?.trim() || s.name;
    groups.set(key, [...(groups.get(key) ?? []), s]);
  }
  return [...groups.entries()];
}

/** The companies with a stand at this event, as monogram tiles. People are counted, never listed. */
export function FairCompanies({ stands, people }: { stands: Attendee[]; people: number }) {
  return (
    <section className="mx-[calc(50%-50vw)] border-t border-line pb-14 pt-10" aria-labelledby="companies-title">
      <div className="mx-auto max-w-5xl space-y-5 px-4 sm:px-6">
      <div className="flex items-baseline justify-between gap-4">
        <h2 id="companies-title" className="font-display text-xl font-semibold tracking-tight">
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
          {byCompany(stands).map(([company, team], i) => (
            <li key={company} className="flex min-w-0 flex-col gap-4 rounded-xl border border-line bg-white p-5">
              <div className="flex min-w-0 items-center gap-4">
                <span
                  aria-hidden
                  className="inline-flex h-12 w-12 shrink-0 items-center justify-center rounded-lg bg-ink font-display text-base font-semibold text-white"
                >
                  {initials(company)}
                </span>
                <div className="min-w-0">
                  <p className="truncate font-display text-lg font-semibold leading-tight tracking-tight">{company}</p>
                  <p className="mt-0.5 text-sm text-neutral-500 tabular-nums">Stand {i + 1}</p>
                </div>
              </div>
              <ul className="divide-y divide-line border-y border-line">
                {team.map((p) => (
                  <li key={p.id} className="flex min-w-0 items-center gap-3 py-2.5">
                    <Avatar name={p.name} />
                    <div className="min-w-0">
                      <p className="truncate font-medium">{p.name}</p>
                      <p className="truncate text-sm text-neutral-500">{p.headline ? short(p.headline) : "At the stand"}</p>
                    </div>
                  </li>
                ))}
              </ul>
              <p className="inline-flex items-center gap-2 text-sm text-neutral-600">
                <span aria-hidden className="h-2 w-2 rounded-full bg-cobalt" />
                {team.length === 1 ? "1 agent ready to talk to yours" : `${team.length} agents ready to talk to yours`}
              </p>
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
