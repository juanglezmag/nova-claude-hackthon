"use client";

import Link from "next/link";
import { useCallback, useState } from "react";
import { ApiError, getEventAttendees } from "@/lib/api";
import { getAdminStands, listAdminEvents, patchAdminEvent, setAdminToken, useAdminToken, type AdminEvent } from "@/lib/admin-api";
import { useLoad } from "@/lib/use-load";
import { AdminTokenGate } from "@/components/admin-token-gate";
import { RecruiterCodes } from "@/components/recruiter-codes";
import { isPrivateHost, Qr, useJoinUrl } from "@/components/room-view";
import { Chip, ErrorBox, Loading } from "@/components/states";
import { Button, ButtonLink, SectionTitle, TextLink } from "@/components/ui";

const field =
  "min-h-11 w-full max-w-sm rounded-lg border border-ink/20 bg-white px-3.5 py-2.5 text-base outline-hidden focus:border-ink focus:ring-1 focus:ring-ink";

function CopyButton({ text }: { text: string }) {
  const [copied, setCopied] = useState(false);
  return (
    <Button
      variant="secondary"
      onClick={async () => {
        try {
          await navigator.clipboard.writeText(text);
          setCopied(true);
          setTimeout(() => setCopied(false), 1800);
        } catch {
          // clipboard blocked: the address is on screen to copy by hand
        }
      }}
    >
      {copied ? "Copied" : "Copy link"}
    </Button>
  );
}

function Stands({ token, ev, onChanged, onInfo }: { token: string; ev: AdminEvent; onChanged: () => void; onInfo: () => void }) {
  const slug = ev.id;
  const loadStands = useCallback(() => getAdminStands(token, slug), [token, slug]);
  const loadPeople = useCallback(() => getEventAttendees(slug), [slug]);
  const stands = useLoad(loadStands, "Could not load the stands.");
  const people = useLoad(loadPeople, "Could not load the attendees.");
  const [pick, setPick] = useState("");
  const [error, setError] = useState<string | null>(null);

  async function saveInfo(id: string, change: Partial<{ company: string; in_nova: boolean }>) {
    setError(null);
    const info = Object.fromEntries(
      (stands.data ?? []).map((s) => [s.person_id, { company: s.company, in_nova: s.in_nova }]),
    );
    info[id] = { ...info[id], ...change };
    try {
      await patchAdminEvent(token, slug, { stand_info: info });
      stands.retry();
      onInfo(); // the codes are per company: their list follows the names
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save the stand.");
    }
  }

  async function save(ids: string[]) {
    setError(null);
    try {
      await patchAdminEvent(token, slug, { stands: ids });
      setPick("");
      onChanged();
      stands.retry();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save the stands.");
    }
  }

  const current = new Set(ev.stands);
  const options = (people.data ?? []).filter((a) => !current.has(a.id));
  return (
    <section className="space-y-4">
      <SectionTitle aside={ev.stands.length}>Stands</SectionTitle>
      <p className="max-w-[60ch] text-sm text-neutral-600">A stand is a company that recruits. Numbers only: no candidate names.</p>
      {stands.error && <ErrorBox message={stands.error} onRetry={stands.retry} />}
      {stands.data && stands.data.length > 0 && (
        <table className="w-full text-left text-[15px]">
          <thead className="text-sm text-neutral-500">
            <tr>
              <th className="py-2 pr-4 font-medium">Stand</th>
              <th className="py-2 pr-4 font-medium">Company</th>
              <th className="py-2 pr-4 font-medium">Nova network</th>
              <th className="py-2 pr-4 text-right font-medium">Conversations</th>
              <th className="py-2 pr-4 text-right font-medium">Matches</th>
              <th className="py-2 pr-4 text-right font-medium">Double yes</th>
              <th className="py-2" />
            </tr>
          </thead>
          <tbody className="divide-y divide-line tabular-nums">
            {stands.data.map((s) => (
              <tr key={s.person_id}>
                <td className="py-3 pr-4 font-medium">{s.name}</td>
                <td className="py-3 pr-4">
                  <input
                    aria-label={`Company of ${s.name}`}
                    className={`${field} w-40`}
                    defaultValue={s.company}
                    placeholder="Company"
                    maxLength={80}
                    onBlur={(e) => e.target.value.trim() !== s.company && saveInfo(s.person_id, { company: e.target.value.trim() })}
                  />
                </td>
                <td className="py-3 pr-4">
                  <input
                    type="checkbox"
                    aria-label={`${s.name} is in Nova's network`}
                    className="h-4 w-4 accent-[var(--color-cobalt)]"
                    key={`${s.person_id}-${s.in_nova}`}
                    defaultChecked={s.in_nova}
                    onChange={(e) => saveInfo(s.person_id, { in_nova: e.target.checked })}
                  />
                </td>
                <td className="py-3 pr-4 text-right">{s.conversations}</td>
                <td className="py-3 pr-4 text-right">{s.matches}</td>
                <td className="py-3 pr-4 text-right">{s.double_yes}</td>
                <td className="py-3 text-right">
                  <Button variant="secondary" aria-label={`Remove ${s.name} as stand`} onClick={() => save(ev.stands.filter((x) => x !== s.person_id))}>
                    Remove
                  </Button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {stands.data && stands.data.length === 0 && <p className="text-neutral-600">No stands in this event.</p>}
      <div className="flex flex-wrap items-center gap-3">
        <label className="sr-only" htmlFor="stand-pick">
          Attendee to mark as stand
        </label>
        <select id="stand-pick" className={field} value={pick} onChange={(e) => setPick(e.target.value)}>
          <option value="">Choose an attendee…</option>
          {options.map((a) => (
            <option key={a.id} value={a.id}>
              {a.name}
              {a.headline ? ` · ${a.headline}` : ""}
            </option>
          ))}
        </select>
        <Button disabled={!pick} onClick={() => save([...ev.stands, pick])}>
          Mark as stand
        </Button>
      </div>
      {error && (
        <p role="alert" className="text-[15px] text-red-700">
          {error}
        </p>
      )}
    </section>
  );
}

function Detail({ token, slug }: { token: string; slug: string }) {
  const join = useJoinUrl(slug);
  const load = useCallback(() => listAdminEvents(token), [token]);
  const { data, error, retry } = useLoad(load, "Could not load the event.");
  const [busy, setBusy] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);
  const [infoRev, setInfoRev] = useState(0);

  if (error === "invalid admin token") return <AdminTokenGate message="That token was not accepted." />;
  if (error) return <ErrorBox message={error} onRetry={retry} />;
  if (!data) return <Loading />;
  const ev = data.find((e) => e.id === slug);
  if (!ev) return <ErrorBox message="No event with that address." />;

  async function toggle() {
    setBusy(true);
    setActionError(null);
    try {
      await patchAdminEvent(token, slug, { join_open: !ev!.join_open });
      retry();
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) setAdminToken(null);
      else setActionError(err instanceof Error ? err.message : "Could not change the sign-ups.");
    } finally {
      setBusy(false);
    }
  }

  const c = ev.counts;
  return (
    <div className="space-y-12">
      <div className="space-y-2">
        <TextLink href="/admin">All events</TextLink>
        <h1 className="font-display text-[32px] font-semibold leading-[1.05] tracking-tight sm:text-[40px]">{ev.name}</h1>
        <p className="flex flex-wrap items-center gap-2 text-neutral-600">
          <span>{ev.id}</span>
          <Chip tone="muted">{ev.kind}</Chip>
          <Chip tone={ev.join_open ? "neutral" : "muted"}>{ev.join_open ? "sign-ups open" : "sign-ups closed"}</Chip>
        </p>
      </div>

      <section className="grid gap-8 sm:grid-cols-[auto_minmax(0,1fr)]">
        <div>{join ? <Qr value={join} /> : <div className="aspect-square w-[320px] animate-pulse rounded-lg bg-neutral-100" />}</div>
        <div className="space-y-4">
          <SectionTitle>Join link</SectionTitle>
          {join && <p className="break-all font-medium" data-testid="join-link">{join}</p>}
          {join && isPrivateHost(join) && (
            <p role="alert" className="max-w-[60ch] rounded-lg border border-ink/15 bg-neutral-50 p-3 text-sm text-ink">
              This address only works on this network, so phones will not open it. Set NEXT_PUBLIC_SITE_URL to the public address of the site.
            </p>
          )}
          <div className="flex flex-wrap gap-3">
            {join && <CopyButton text={join} />}
            <ButtonLink href={`/e/${ev.id}/screen`} variant="secondary">
              Open screen
            </ButtonLink>
            <Button variant="secondary" onClick={toggle} disabled={busy}>
              {ev.join_open ? "Close sign-ups" : "Open sign-ups"}
            </Button>
          </div>
          {actionError && (
            <p role="alert" className="text-[15px] text-red-700">
              {actionError}
            </p>
          )}
        </div>
      </section>

      <dl className="grid grid-cols-2 gap-px overflow-hidden rounded-xl border border-line bg-line sm:grid-cols-4">
        {(
          [
            ["Attendees", c.attendees],
            ["Conversations", c.conversations],
            ["Matches", c.matches],
            ["Double yes", c.double_yes],
          ] as const
        ).map(([label, value]) => (
          <div key={label} className="bg-white px-4 py-4">
            <dt className="text-sm text-neutral-600">{label}</dt>
            <dd className="font-display text-3xl font-semibold tabular-nums">{value}</dd>
          </div>
        ))}
      </dl>

      <Stands token={token} ev={ev} onChanged={retry} onInfo={() => setInfoRev((n) => n + 1)} />
      <RecruiterCodes key={`${infoRev}-${ev.stands.join()}`} token={token} slug={slug} />
      <p className="text-sm text-neutral-500">
        <Link href="/room" className="underline-offset-4 hover:underline">
          Room QR of the default event
        </Link>
      </p>
    </div>
  );
}

export function AdminEventView({ slug }: { slug: string }) {
  const token = useAdminToken();
  if (token === undefined) return <Loading />;
  return token ? <Detail token={token} slug={slug} /> : <AdminTokenGate />;
}
