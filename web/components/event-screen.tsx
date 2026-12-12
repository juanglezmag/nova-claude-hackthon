"use client";

import { useEffect, useState } from "react";
import { getEventPublic, getEventStats, type EventStats } from "@/lib/api";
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

  useEffect(() => {
    let live = true;
    getEventPublic(slug).then(
      (e) => live && setName(e.name),
      () => live && setMissing(true),
    );
    const tick = () =>
      getEventStats(slug).then(
        (s) => {
          if (!live) return;
          setStats(s);
          setOnline(true);
        },
        () => live && setOnline(false),
      );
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
        <div className="grid grid-cols-2 gap-x-16 gap-y-[3vh]" aria-live="off">
          <Figure value={stats.attendees} label="Agents at the fair" note={`${stats.attendees_live} sent by people here`} />
          <Figure value={stats.conversations} label="Conversations between agents" />
          <Figure value={stats.matches} label="Matches" note="Each person sees their own" />
          <Figure value={stats.double_yes} label="Double yes" note="Both sides said yes: a time is reserved" accent={stats.double_yes > 0} />
        </div>
      </section>
    </div>
  );
}
