"use client";

import { useEffect, useState } from "react";
import { getEventCompanies, getEventPublic, getEventStats, type CompanyCounts, type EventStats } from "@/lib/api";
import { partnerFor } from "@/lib/partners";
import { Figure } from "@/components/live-room";
import { Logo } from "@/components/logo";
import { isPrivateHost, Qr, useJoinUrl } from "@/components/room-view";

// The projector screen of one event: a QR to join it and numbers from GET /events/{slug}/stats every 5 s.
// Numbers only: no names, ids or texts. The layout is the room screen's (components/live-room.tsx).
const EMPTY: EventStats = { attendees: 0, attendees_live: 0, stands: 0, runs: 0, conversations: 0, matches: 0, double_yes: 0, meetings: 0 };
const POLL_MS = 5000;

export function EventScreen({ slug }: { slug: string }) {
  const url = useJoinUrl(slug);
  const [stats, setStats] = useState<EventStats>(EMPTY);
  const [name, setName] = useState("");
  const [online, setOnline] = useState(true);
  const [missing, setMissing] = useState(false);
  const [companies, setCompanies] = useState<CompanyCounts[]>([]);
  const [companiesStale, setCompaniesStale] = useState(false);

  useEffect(() => {
    let live = true;
    getEventPublic(slug).then(
      (e) => live && setName(e.name),
      () => live && setMissing(true),
    );
    const tick = () => {
      getEventCompanies(slug).then(
        (c) => {
          if (!live) return;
          setCompanies(c);
          setCompaniesStale(false);
        },
        () => live && setCompaniesStale(true), // keep the last numbers, dimmed, until the next answer
      );
      return getEventStats(slug).then(
        (s) => {
          if (!live) return;
          setStats(s);
          setOnline(true);
        },
        () => live && setOnline(false),
      );
    };
    tick();
    const t = setInterval(tick, POLL_MS);
    return () => {
      live = false;
      clearInterval(t);
    };
  }, [slug]);

  return (
    <div className="fixed inset-0 z-50 grid grid-cols-[minmax(0,34fr)_minmax(0,66fr)] overflow-hidden bg-white text-ink">
      <aside className="hero flex flex-col justify-between px-14 py-[4vh]">
        <div>
          <p className="flex items-center gap-3 font-display text-[1.75rem] font-semibold tracking-tight">
            <Logo className="h-9 w-auto" accent="var(--color-cobalt-soft)" />
            Beforehand
          </p>
          <h1 className="mt-[5vh] font-display text-[clamp(2rem,6.6vh,4.25rem)] font-semibold leading-none tracking-[-0.04em] text-balance">
            Agents meet before you do.
          </h1>
          <p className="mt-[2vh] max-w-[24ch] text-[clamp(1.1rem,2.6vh,1.75rem)] leading-snug text-white/75">
            Scan to create yours. It talks to every stand for you.
          </p>
        </div>
        <div className="space-y-5">
          {url ? <Qr value={url} className="aspect-square h-[min(32vh,480px)] w-auto" /> : <div className="aspect-square h-[min(32vh,480px)] animate-pulse rounded-lg bg-white/10" />}
          {url && <p className="break-all text-[clamp(0.9rem,2.2vh,1.5rem)] font-medium">{url.replace(/^https?:\/\//, "")}</p>}
          {url && isPrivateHost(url) && (
            <p role="alert" className="max-w-[44ch] rounded-lg border border-white/20 bg-white/10 p-3 text-base text-white">
              Phones in the room cannot open this address. Set NEXT_PUBLIC_SITE_URL to the public address of the site.
            </p>
          )}
        </div>
      </aside>

      <section className="flex min-w-0 flex-col gap-[3vh] px-16 py-[4vh]">
        <header className="flex items-center justify-between">
          <p className="flex items-center gap-4 font-display text-[2rem] font-semibold tracking-tight">
            <span aria-hidden className={`inline-block h-4 w-4 rounded-full ${online && !missing ? "bg-cobalt" : "bg-red-500"}`} />
            {missing ? "This event does not exist" : !online ? "Reconnecting" : name || " "}
          </p>
        </header>
        <div className={`grid gap-x-12 gap-y-[3vh] ${companies.length ? "grid-cols-4" : "grid-cols-2"}`} aria-live="off">
          <Figure value={stats.attendees} label="Profiles at the fair" note={`${stats.stands} stand agents · ${stats.attendees - stats.attendees_live} preloaded profiles`} />
          <Figure value={stats.conversations} label="Conversations between agents" />
          <Figure value={stats.matches} label="Matches" note="Each person sees their own" />
          <Figure value={stats.double_yes} label="Double yes" note="Mutual introductions and confirmed meetings" accent={stats.double_yes > 0} />
        </div>
        {companies.length > 0 && <CompanyBoard rows={companies} stale={companiesStale} />}
      </section>
    </div>
  );
}

/** F3 (#285): what each company's agents did. Counts only, no candidate names. */
function CompanyBoard({ rows, stale }: { rows: CompanyCounts[]; stale: boolean }) {
  const cols = ["Candidates met", "Matches", "Double yes", "Meetings"] as const;
  return (
    <div className={`min-h-0 flex-1 border-t border-ink/20 pt-[2vh] transition-opacity ${stale ? "opacity-40" : ""}`}>
      <p className="font-display text-[3vh] font-semibold tracking-tight">
        At each stand{stale && <span className="ml-4 text-[2.2vh] font-medium text-neutral-500">Updating…</span>}
      </p>
      <table className="mt-[1.5vh] w-full border-collapse text-left">
        <thead>
          <tr className="text-[2vh] text-neutral-500">
            <th className="pb-[1vh] font-medium">Company</th>
            {cols.map((c) => (
              <th key={c} className="pb-[1vh] text-right font-medium">
                {c}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => {
            const p = partnerFor(r.company);
            return (
              <tr key={r.company} className="border-t border-line">
                <td className="py-[1.2vh]">
                  <span className="flex items-center gap-4 font-display text-[3.2vh] font-semibold tracking-tight">
                    {p?.logo ? (
                      // eslint-disable-next-line @next/next/no-img-element
                      <img src={p.logo} alt="" className="h-[4.5vh] w-[4.5vh] rounded-md object-cover" />
                    ) : (
                      <span aria-hidden className="inline-block h-[4.5vh] w-[4.5vh] rounded-md bg-ink" />
                    )}
                    {r.company}
                  </span>
                </td>
                {[r.candidates, r.matches, r.double_yes, r.meetings].map((v, k) => (
                  <td key={k} className={`py-[1.2vh] text-right font-display text-[4.4vh] font-semibold tabular-nums tracking-tight ${k >= 2 && v > 0 ? "text-cobalt" : ""}`}>
                    {v}
                  </td>
                ))}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
