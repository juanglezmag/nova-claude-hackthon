"use client";

import Link from "next/link";
import { useCallback, useState } from "react";
import { ApiError } from "@/lib/api";
import { createAdminEvent, listAdminEvents, setAdminToken, useAdminToken, type NewEvent } from "@/lib/admin-api";
import { useLoad } from "@/lib/use-load";
import { AdminTokenGate } from "@/components/admin-token-gate";
import { Chip, Empty, ErrorBox, Loading } from "@/components/states";
import { Button, ButtonLink, PageTitle, SectionTitle } from "@/components/ui";

const field =
  "w-full rounded-lg border border-ink/20 bg-white px-3.5 py-2.5 text-base outline-hidden transition-colors placeholder:text-neutral-500 focus:border-ink focus:ring-1 focus:ring-ink";

/** A slug from a name: lower case, no accents, a-z 0-9 and dashes, 40 characters at most. */
export function slugify(name: string): string {
  return name
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 40)
    .replace(/-+$/g, "");
}

function localInput(d: Date): string {
  const p = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}`;
}

function NewEventForm({ token, onCreated }: { token: string; onCreated: () => void }) {
  const [name, setName] = useState("");
  const [slug, setSlug] = useState("");
  const [slugEdited, setSlugEdited] = useState(false);
  const [city, setCity] = useState("Madrid");
  const [starts, setStarts] = useState(() => localInput(new Date(Date.now() + 86400000)));
  const [ends, setEnds] = useState(() => localInput(new Date(Date.now() + 2 * 86400000)));
  const [theme, setTheme] = useState("");
  const [kind, setKind] = useState<"test" | "demo">("demo");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (!name.trim()) return setError("Add a name.");
    if (!/^[a-z0-9][a-z0-9-]{1,38}[a-z0-9]$/.test(slug)) return setError("The address needs 3 to 40 characters: a-z, 0-9 and dashes, not at the ends.");
    const body: NewEvent = {
      slug,
      name: name.trim(),
      city: city.trim(),
      starts: new Date(starts).toISOString(),
      ends: new Date(ends).toISOString(),
      theme: theme.trim(),
      kind,
    };
    setBusy(true);
    try {
      await createAdminEvent(token, body);
      setName("");
      setSlug("");
      setSlugEdited(false);
      setTheme("");
      onCreated();
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) setAdminToken(null);
      else setError(err instanceof ApiError && err.status === 409 ? "An event with that address already exists." : err instanceof Error ? err.message : "Could not create the event.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="grid max-w-2xl gap-5 sm:grid-cols-2" noValidate aria-label="New event">
      <label className="block space-y-1.5 sm:col-span-2">
        <span className="text-[15px] font-medium">Name</span>
        <input
          id="ev-name"
          className={field}
          value={name}
          onChange={(e) => {
            setName(e.target.value);
            if (!slugEdited) setSlug(slugify(e.target.value));
          }}
        />
      </label>
      <label className="block space-y-1.5">
        <span className="text-[15px] font-medium">Address (slug)</span>
        <input
          id="ev-slug"
          className={field}
          value={slug}
          onChange={(e) => {
            setSlug(e.target.value.toLowerCase());
            setSlugEdited(true);
          }}
        />
      </label>
      <label className="block space-y-1.5">
        <span className="text-[15px] font-medium">Kind</span>
        <select id="ev-kind" className={field} value={kind} onChange={(e) => setKind(e.target.value as "test" | "demo")}>
          <option value="demo">Demo (with the fictional attendees)</option>
          <option value="test">Test (only real people)</option>
        </select>
      </label>
      <label className="block space-y-1.5">
        <span className="text-[15px] font-medium">City</span>
        <input id="ev-city" className={field} value={city} onChange={(e) => setCity(e.target.value)} />
      </label>
      <label className="block space-y-1.5">
        <span className="text-[15px] font-medium">Theme</span>
        <input id="ev-theme" className={field} value={theme} onChange={(e) => setTheme(e.target.value)} />
      </label>
      <label className="block space-y-1.5">
        <span className="text-[15px] font-medium">Starts</span>
        <input id="ev-starts" type="datetime-local" className={field} value={starts} onChange={(e) => setStarts(e.target.value)} />
      </label>
      <label className="block space-y-1.5">
        <span className="text-[15px] font-medium">Ends</span>
        <input id="ev-ends" type="datetime-local" className={field} value={ends} onChange={(e) => setEnds(e.target.value)} />
      </label>
      {error && (
        <p role="alert" className="text-[15px] text-red-700 sm:col-span-2">
          {error}
        </p>
      )}
      <div className="sm:col-span-2">
        <Button type="submit" disabled={busy}>
          {busy ? "Creating…" : "Create event"}
        </Button>
      </div>
    </form>
  );
}

function Events({ token }: { token: string }) {
  const load = useCallback(() => listAdminEvents(token), [token]);
  const { data, error, retry } = useLoad(load, "Could not load the events.");
  // A wrong or expired token: ask again.
  const unauthorised = error === "invalid admin token";

  if (unauthorised) return <AdminTokenGate message="That token was not accepted." />;
  return (
    <div className="space-y-12">
      {error && <ErrorBox message={error} onRetry={retry} />}
      {!data && !error && <Loading label="Loading events…" />}
      {data && (
        <section className="space-y-2">
          <SectionTitle aside={data.length}>Events</SectionTitle>
          {data.length === 0 ? (
            <Empty title="No events">Create one below.</Empty>
          ) : (
            <ul className="divide-y divide-line">
              {data.map((ev) => (
                <li key={ev.id}>
                  <Link href={`/admin/${ev.id}`} className="flex flex-wrap items-center gap-x-6 gap-y-1 py-4 hover:bg-neutral-50">
                    <div className="min-w-0 flex-1">
                      <p className="truncate font-medium">{ev.name}</p>
                      <p className="truncate text-sm text-neutral-600">{ev.id}</p>
                    </div>
                    <Chip tone="muted">{ev.kind}</Chip>
                    <Chip tone="muted">{ev.join_open ? "open" : "closed"}</Chip>
                    <p className="text-sm tabular-nums text-neutral-600">
                      {ev.counts.attendees} attendees · {ev.counts.conversations} conversations · {ev.counts.matches} matches · {ev.counts.double_yes} double yes
                    </p>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>
      )}
      <section className="space-y-5">
        <SectionTitle>New event</SectionTitle>
        <NewEventForm token={token} onCreated={retry} />
      </section>
    </div>
  );
}

export function AdminView() {
  const token = useAdminToken();
  return (
    <div className="space-y-10">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <PageTitle title="Organiser view">
          <p>Create events, share their link and see the numbers. Matches stay private to each attendee.</p>
        </PageTitle>
        <div className="flex flex-wrap gap-3">
          <ButtonLink href="/room" variant="secondary">
            Room QR
          </ButtonLink>
          {token && (
            <Button variant="secondary" onClick={() => setAdminToken(null)}>
              Sign out
            </Button>
          )}
        </div>
      </div>
      {token === undefined ? <Loading /> : token ? <Events token={token} /> : <AdminTokenGate />}
    </div>
  );
}
