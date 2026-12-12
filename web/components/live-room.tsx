"use client";

import { useEffect, useRef, useState } from "react";
import { streamLive, type LiveStats, type LiveTick } from "@/lib/api";
import { isPrivateHost, Qr, useJoinUrl } from "@/components/room-view";

// The projector screen. It only ever receives anonymous totals and fixed sentences (see GET /event/live):
// no names, no matches, no conversations. A dropped connection is retried for as long as the screen is open.
const EMPTY: LiveStats = { people: 0, people_live: 0, runs_active: 0, talking: 0, conversations_done: 0, said_no: 0, double_yes: 0 };
const SHOWN = 6;
const RETRY_MS = [1500, 3000, 5000];

interface Line extends LiveTick {
  id: number;
}

/** A number that eases to its new value instead of jumping. */
function Count({ value }: { value: number }) {
  const [shown, setShown] = useState(value);
  const from = useRef(value);
  useEffect(() => {
    const start = from.current;
    if (start === value) return;
    const ms = window.matchMedia("(prefers-reduced-motion: reduce)").matches ? 1 : 900;
    const t0 = performance.now();
    let raf = 0;
    const step = (now: number) => {
      const p = Math.min(1, (now - t0) / ms);
      const eased = 1 - Math.pow(1 - p, 3);
      const v = Math.round(start + (value - start) * eased);
      from.current = v;
      setShown(v);
      if (p < 1) raf = requestAnimationFrame(step);
    };
    raf = requestAnimationFrame(step);
    return () => cancelAnimationFrame(raf);
  }, [value]);
  return <>{shown}</>;
}

function Figure({ value, label, note, accent }: { value: number; label: string; note?: string; accent?: boolean }) {
  return (
    <div className="flex flex-col justify-between border-t-2 border-ink pt-5">
      <div className="flex items-baseline gap-4">
        <span className={`font-display text-[9.5rem] font-bold leading-[0.9] tracking-tight tabular-nums ${accent ? "rounded-2xl bg-mint px-5 -mx-5" : ""}`}>
          <Count value={value} />
        </span>
      </div>
      <div className="mt-3">
        <p className="font-display text-[2rem] font-bold leading-tight">{label}</p>
        <p className="min-h-[2.25rem] text-[1.5rem] text-neutral-500">{note}</p>
      </div>
    </div>
  );
}

export function LiveRoom() {
  const url = useJoinUrl();
  const [stats, setStats] = useState<LiveStats>(EMPTY);
  const [lines, setLines] = useState<Line[]>([]);
  const [online, setOnline] = useState(false);
  const seq = useRef(0);

  useEffect(() => {
    let live = true;
    let close = () => {};
    let timer: ReturnType<typeof setTimeout> | undefined;
    let tries = 0;

    const add = (items: LiveTick[]) => items.map((t) => ({ ...t, id: ++seq.current }));

    const connect = () => {
      close = streamLive({
        onStats: (s, ticker) => {
          if (!live) return;
          tries = 0; // the connection works: the next drop starts counting again
          setOnline(true);
          setStats(s);
          if (ticker) setLines(add(ticker).reverse().slice(0, SHOWN)); // every (re)connection starts from the server's picture
        },
        onTick: (t) => live && setLines((old) => [...add([t]), ...old].slice(0, SHOWN)),
        onConnectionError: () => {
          if (!live) return;
          setOnline(false);
          timer = setTimeout(connect, RETRY_MS[Math.min(tries++, RETRY_MS.length - 1)]);
        },
      });
    };
    connect();
    return () => {
      live = false;
      clearTimeout(timer);
      close();
    };
  }, []);

  const conversations = stats.conversations_done + stats.talking;
  const nowTalking = stats.talking;

  return (
    <div className="fixed inset-0 z-50 grid grid-cols-[minmax(0,34fr)_minmax(0,66fr)] overflow-hidden bg-white text-ink">
      <aside className="flex flex-col justify-between border-r border-line px-14 py-12">
        <div>
          <p className="font-display text-[1.75rem] font-bold tracking-tight">Agent networking</p>
          <h1 className="mt-10 font-display text-[4rem] font-bold leading-[1.02] tracking-tight text-balance">
            Send your agent to meet the room.
          </h1>
          <p className="mt-5 max-w-[24ch] text-[1.75rem] leading-snug text-neutral-600">
            Scan, say who you want to meet, and it goes for you.
          </p>
        </div>
        <div className="space-y-5">
          {url ? <Qr value={url} className="h-auto w-full max-w-[480px]" /> : <div className="aspect-square w-full max-w-[480px] animate-pulse rounded-lg bg-neutral-100" />}
          {url && (
            <p className="break-all text-[1.5rem] font-medium">{url.replace(/^https?:\/\//, "")}</p>
          )}
          {url && isPrivateHost(url) && (
            <p role="alert" className="max-w-[44ch] rounded-lg border border-amber-300 bg-amber-50 p-3 text-base text-amber-900">
              Phones in the room cannot open this address. Set NEXT_PUBLIC_SITE_URL to the public address of the site.
            </p>
          )}
        </div>
      </aside>

      <section className="flex min-w-0 flex-col gap-10 px-16 py-12">
        <header className="flex items-center justify-between">
          <p className="flex items-center gap-4 font-display text-[2rem] font-bold">
            <span aria-hidden className={`inline-block h-4 w-4 rounded-full ${online && nowTalking > 0 ? "animate-pulse bg-ink" : online ? "bg-neutral-400" : "bg-red-400"}`} />
            {!online
              ? "Reconnecting"
              : nowTalking > 0
                ? `${nowTalking} ${nowTalking === 1 ? "conversation" : "conversations"} happening now`
                : "Agents are waiting for the next person"}
          </p>
        </header>

        <div className="grid grid-cols-2 gap-x-16 gap-y-10" aria-live="off">
          <Figure value={stats.people} label="People in the room" note={stats.people_live > 0 ? `${stats.people_live} joined from their phone` : undefined} />
          <Figure value={conversations} label="Conversations between agents" note={nowTalking > 0 ? `${nowTalking} in progress` : undefined} />
          <Figure value={stats.said_no} label="No's said for you" note="Your agent filters, so you do not have to" />
          <Figure value={stats.double_yes} label="Double yes" note="Both sides agreed to meet" accent={stats.double_yes > 0} />
        </div>

        <div className="min-h-0 flex-1 space-y-3 overflow-hidden border-t border-line pt-6" role="log" aria-label="Activity">
          {lines.length === 0 && <p className="text-[1.75rem] text-neutral-400">Waiting for the first agent.</p>}
          {lines.map((l, i) => (
            <p key={l.id} style={{ opacity: Math.max(0.3, 1 - i * 0.14) }} className="tick-in flex items-center gap-4 text-[1.75rem] leading-tight">
              <span aria-hidden className={`inline-block h-3 w-3 shrink-0 rounded-full ${l.kind === "double_yes" ? "bg-mint ring-2 ring-ink" : l.kind === "no" ? "bg-ink" : "bg-neutral-300"}`} />
              {l.text}
            </p>
          ))}
        </div>
      </section>
    </div>
  );
}
