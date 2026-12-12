"use client";

import { useEffect, useRef, useState } from "react";
import { streamLive, type LiveStats, type LiveTick } from "@/lib/api";
import { Logo } from "@/components/logo";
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
export function Count({ value }: { value: number }) {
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

/** Type scales with the screen height (vh), so it fits any projector. */
export function Figure({ value, label, note, accent }: { value: number; label: string; note?: string; accent?: boolean }) {
  return (
    <div className="flex min-h-0 flex-col justify-between border-t border-ink/20 pt-[2vh]">
      <div className="flex items-baseline gap-4">
        <span className={`font-display text-[13vh] font-semibold leading-[0.9] tracking-[-0.05em] tabular-nums ${accent ? "text-cobalt" : ""}`}>
          <Count value={value} />
        </span>
      </div>
      <div className="mt-[1vh]">
        <p className="font-display text-[3.2vh] font-semibold leading-tight tracking-tight">{label}</p>
        <p className="min-h-[3vh] text-[2.4vh] leading-tight text-neutral-500">{note}</p>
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
    <div className="fixed inset-0 z-50 grid h-screen grid-cols-[minmax(0,34fr)_minmax(0,66fr)] overflow-hidden bg-white text-ink">
      <aside className="hero flex min-h-0 flex-col justify-between gap-[2vh] overflow-hidden px-[3vw] py-[4vh]">
        <div className="min-h-0">
          <p className="flex items-center gap-[1.2vh] font-display text-[3vh] font-semibold tracking-tight">
            <Logo className="h-[3.6vh] w-auto" accent="var(--color-cobalt-soft)" />
            Beforehand
          </p>
          <h1 className="mt-[3vh] font-display text-[6vh] font-semibold leading-none tracking-[-0.04em] text-balance">
            Agents meet before you do.
          </h1>
          <p className="mt-[1.5vh] max-w-[24ch] text-[2.8vh] leading-snug text-white/75">
            Scan, say who you want to meet, and your agent goes for you.
          </p>
        </div>
        <div className="shrink-0 space-y-[1.5vh]">
          <div style={{ width: "min(36vh, 22vw)", aspectRatio: "1" }}>
            {url ? <Qr value={url} className="block h-full w-full" /> : <div className="h-full w-full animate-pulse rounded-lg bg-white/10" />}
          </div>
          {url && (
            <p className="break-all text-[2.3vh] font-medium leading-tight">{url.replace(/^https?:\/\//, "")}</p>
          )}
          {url && isPrivateHost(url) && (
            <p role="alert" className="max-w-[44ch] rounded-lg border border-white/20 bg-white/10 p-3 text-base text-white">
              Phones in the room cannot open this address. Set NEXT_PUBLIC_SITE_URL to the public address of the site.
            </p>
          )}
        </div>
      </aside>

      <section className="flex min-h-0 min-w-0 flex-col gap-[3vh] overflow-hidden px-[3.5vw] py-[4vh]">
        <header className="flex items-center justify-between">
          <p className="flex items-center gap-4 font-display text-[3.2vh] font-semibold tracking-tight">
            <span aria-hidden className={`inline-block h-4 w-4 rounded-full ${online && nowTalking > 0 ? "animate-pulse bg-cobalt" : online ? "bg-neutral-400" : "bg-red-500"}`} />
            {!online
              ? "Reconnecting"
              : nowTalking > 0
                ? `${nowTalking} ${nowTalking === 1 ? "conversation" : "conversations"} happening now`
                : "Agents are waiting for the next person"}
          </p>
        </header>

        <div className="grid grid-cols-2 gap-x-[4vw] gap-y-[3vh]" aria-live="off">
          <Figure value={stats.people_live} label="People who sent their agent" note={`${stats.people} agents in the room in total`} />
          <Figure value={conversations} label="Conversations between agents" note={nowTalking > 0 ? `${nowTalking} in progress` : undefined} />
          <Figure value={stats.said_no} label="No's said for you" note="Your agent filters, so you do not have to" />
          <Figure value={stats.double_yes} label="Double yes" note="Both sides agreed to meet" accent={stats.double_yes > 0} />
        </div>

        <div className="min-h-0 flex-1 space-y-[1.2vh] overflow-hidden border-t border-line pt-[2vh]" role="log" aria-label="Activity">
          {lines.length === 0 && <p className="text-[2.8vh] text-neutral-500">Waiting for the first agent.</p>}
          {lines.map((l, i) => (
            <p key={l.id} style={{ opacity: Math.max(0.3, 1 - i * 0.14) }} className="tick-in flex items-center gap-4 text-[2.8vh] leading-tight">
              <span aria-hidden className={`inline-block h-3 w-3 shrink-0 rounded-full ${l.kind === "double_yes" ? "bg-cobalt" : l.kind === "no" ? "bg-ink" : "bg-neutral-300"}`} />
              {l.text}
            </p>
          ))}
        </div>
      </section>
    </div>
  );
}
