"use client";

import Link from "next/link";
import { getAttendees } from "@/lib/api";
import { useLoad } from "@/lib/use-load";
import { Chip, Empty, ErrorBox, Loading } from "@/components/states";
import { Avatar, Button, PageTitle, SectionTitle } from "@/components/ui";

// The organiser reads no private data: who is in the room is public, what each agent found for
// each person is not. So this page lists attendees only and never calls the matches endpoints.
export function AdminView() {
  const { data, error, loading, retry } = useLoad(getAttendees, "Could not load the attendees.");

  return (
    <div className="space-y-10">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <PageTitle title="Organiser view">
          <p>Who is in the room. Matches are private to each attendee.</p>
        </PageTitle>
        <div className="flex flex-wrap gap-3">
          <Link href="/room" className="rounded-lg border border-ink px-4 py-2 text-[15px] font-medium hover:bg-ink hover:text-white">
            Room QR
          </Link>
          <Button variant="secondary" onClick={retry} disabled={loading}>
            {loading ? "Refreshing…" : "Refresh"}
          </Button>
        </div>
      </div>
      <p className="rounded-lg border border-ink/15 px-4 py-3 text-[15px] text-neutral-600">
        Organiser sign-in is not built yet: for now anyone with this link can open this page. Do not share it outside the organising team.
      </p>

      {error && <ErrorBox message={error} onRetry={retry} />}
      {!data && !error && <Loading label="Loading attendees…" />}
      {data && (
        <>
          <dl className="grid grid-cols-1 gap-px overflow-hidden rounded-xl border border-ink bg-ink">
            <div className="bg-mint px-4 py-4">
              <dt className="text-sm text-neutral-600">Attendees</dt>
              <dd className="font-display text-3xl font-bold tabular-nums">{data.length}</dd>
            </div>
          </dl>
          <section className="space-y-2">
            <SectionTitle aside={data.length}>Attendees</SectionTitle>
            {data.length === 0 ? (
              <Empty title="Nobody yet">Attendees appear here as soon as they create their agent.</Empty>
            ) : (
              <ul className="divide-y divide-line">
                {data.map((a) => (
                  <li key={a.id} className="flex min-w-0 items-center gap-3 py-3.5">
                    <Avatar name={a.name} />
                    <div className="min-w-0 flex-1">
                      <p className="truncate font-medium">{a.name}</p>
                      <p className="truncate text-sm text-neutral-600">{a.headline}</p>
                    </div>
                    <Chip tone="muted">{a.source}</Chip>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </>
      )}
    </div>
  );
}
