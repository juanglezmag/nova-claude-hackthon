"use client";

import { useEffect, useRef, useState } from "react";
import type { Turn } from "@/lib/api";
import { SHOW_CONVERSATIONS } from "@/lib/features";
import {
  SHORT_STATE,
  circularOffset,
  faceNames,
  firstName,
  isFinished,
  isLive,
  narratorCopy,
  nextSpeakerIsMe,
  stageOf,
  statusCopy,
  visibleOffsets,
  wraps,
  type Stage,
  type ThreadLike,
} from "@/lib/run-carousel";
import { buttonClass, initials } from "@/components/ui";
import { AgentFace } from "@/components/company-agent";

export interface CarouselThread {
  id: string;
  name: string;
  headline?: string;
  /** A stand's company agent: its company's logo, shown instead of the initials. */
  logo?: string;
  t: ThreadLike & { candidate: { why?: string } };
}

// Only transform and opacity move (composite-only); size changes apply at once.
const EASE = "duration-300 ease-[cubic-bezier(0.23,1,0.32,1)]";

const LINE: Record<Stage, string> = {
  waiting: "bg-neutral-50",
  talking: "bg-neutral-50",
  judging: "bg-neutral-50",
  match: "bg-wash",
  nomatch: "bg-neutral-50",
  failed: "bg-red-50 text-red-900",
};

const DOT: Record<Stage, string> = {
  waiting: "bg-neutral-300",
  talking: "bg-ink animate-pulse",
  judging: "bg-ink animate-pulse",
  match: "bg-cobalt",
  nomatch: "bg-ink",
  failed: "bg-red-500",
};

/** What is happening in one conversation, in words: who is writing, or how it ended. */
export function StatusLine({
  stage,
  first,
  reason,
  myTurnNext,
  connected = true,
  clamp = false,
  live = false,
}: {
  stage: Stage;
  first: string;
  reason?: string;
  myTurnNext: boolean;
  connected?: boolean;
  clamp?: boolean;
  live?: boolean;
}) {
  const c = statusCopy(stage, { first, reason, myTurnNext, connected });
  const dot = !connected && isLive(stage) ? "bg-neutral-400" : DOT[stage];
  return (
    <p aria-live={live ? "polite" : undefined} className={`flex min-h-10 items-start gap-2.5 border-y border-line px-4 py-2 text-[13.5px] leading-snug ${LINE[stage]}`}>
      <span aria-hidden className={`mt-[5px] h-2 w-2 shrink-0 rounded-full ${dot}`} />
      <span className={`min-w-0 ${clamp ? "line-clamp-3" : ""}`}>
        <strong className="font-semibold">{c.lead}</strong>
        {c.rest}
      </span>
    </p>
  );
}

/** The messages: yours on the right, theirs on the left. The first one of each side says who it speaks for. */
export function Bubbles({
  pid,
  name,
  turns,
  stage,
  myTurnNext,
  connected = true,
}: {
  pid: string;
  name: string;
  turns: Turn[];
  stage: Stage;
  myTurnNext: boolean;
  connected?: boolean;
}) {
  const first = firstName(name);
  const firstMine = turns.findIndex((t) => t.speaker === pid);
  const firstTheirs = turns.findIndex((t) => t.speaker !== pid);
  return (
    <>
      {stage === "waiting" && connected && <li className="text-[14px] text-neutral-500">The conversation will appear here when it starts.</li>}
      {stage === "failed" && turns.length === 0 && (
        <li className="text-[14px] text-neutral-500">Your agent could not reach {first}&apos;s agent this time.</li>
      )}
      {turns.map((turn, i) => {
        const mine = turn.speaker === pid;
        return (
          <li key={i} className={`rise flex min-w-0 flex-col ${mine ? "items-end" : "items-start"}`}>
            <p className="mb-1 text-[12.5px] font-medium text-neutral-500">
              {mine ? "Your agent" : `${first}'s agent`}
              {i === (mine ? firstMine : firstTheirs) && (
                <span className="text-neutral-400"> · speaks for {mine ? "you" : first}</span>
              )}
            </p>
            <p
              className={`max-w-[88%] whitespace-pre-wrap break-words rounded-2xl px-3.5 py-2 text-[14.5px] leading-relaxed ${
                mine ? "rounded-br-md bg-ink text-white" : "rounded-bl-md bg-neutral-100"
              }`}
            >
              {turn.text}
            </p>
          </li>
        );
      })}
      {stage === "talking" && connected && (
        <li aria-label="Typing" className={`flex ${myTurnNext ? "justify-end" : "justify-start"}`}>
          <span className={`typing flex gap-1 rounded-2xl px-3.5 py-3 ${myTurnNext ? "rounded-br-md bg-ink" : "rounded-bl-md bg-neutral-100"}`}>
            {[0, 1, 2].map((k) => (
              <span key={k} className={`h-1.5 w-1.5 rounded-full ${myTurnNext ? "bg-white" : "bg-ink"}`} />
            ))}
          </span>
        </li>
      )}
    </>
  );
}

function useWidth<T extends HTMLElement>() {
  const ref = useRef<T>(null);
  const [width, setWidth] = useState(0);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const ro = new ResizeObserver(([e]) => setWidth(e.contentRect.width));
    ro.observe(el);
    return () => ro.disconnect();
  }, []);
  return [ref, width] as const;
}

type Role = "center" | "side" | "hidden";

function Card({
  pid,
  th,
  role,
  onOpen,
  onFocus,
  connected,
}: {
  pid: string;
  th: CarouselThread;
  role: Role;
  onOpen: (id: string) => void;
  onFocus: (id: string) => void;
  connected: boolean;
}) {
  const stage = stageOf(th.t);
  const first = firstName(th.name);
  const myTurnNext = nextSpeakerIsMe(th.t.turns, pid);
  const reason = th.t.result?.verdict.reasons[0];
  const border =
    stage === "match" ? "border-cobalt" : connected && isLive(stage) && role === "center" ? "border-ink" : role === "center" ? "border-ink/15" : "border-ink/10";
  return (
    <section
      aria-label={`Conversation with ${th.name}`}
      aria-hidden={role === "hidden"}
      inert={role === "hidden"}
      onClick={role === "side" ? () => onFocus(th.id) : undefined}
      className={`flex h-full min-w-0 flex-col overflow-hidden rounded-xl border bg-white ${border} ${
        role === "side" ? "cursor-pointer hover:border-ink/30" : ""
      }`}
    >
      <header className="flex items-center gap-3 px-4 pb-3 pt-3.5">
        <AgentFace name={th.name} logo={th.logo} lit={stage === "match"} />
        <div className="min-w-0 flex-1">
          <p className="truncate font-medium leading-tight">{th.name}</p>
          {th.headline && <p className="truncate text-[13px] text-neutral-500">{th.headline}</p>}
        </div>
      </header>
      <StatusLine stage={stage} first={first} reason={reason} myTurnNext={myTurnNext} connected={connected} clamp />
      <ol
        className={`flex min-h-0 flex-1 flex-col justify-end gap-3 overflow-hidden px-4 py-3.5 [mask-image:linear-gradient(transparent,black_44px)] ${
          role === "side" ? "[&_p]:text-[13.5px]" : ""
        }`}
      >
        <Bubbles pid={pid} name={th.name} turns={th.t.turns} stage={stage} myTurnNext={myTurnNext} connected={connected} />
      </ol>
      <footer className="flex min-h-11 items-center justify-between gap-2 border-t border-line px-4 py-2 text-[13px] text-neutral-500">
        <span className={role === "center" && th.t.turns.length > 0 ? "" : "invisible"}>
          {th.t.turns.length} {th.t.turns.length === 1 ? "message" : "messages"}
        </span>
        {SHOW_CONVERSATIONS && th.t.turns.length > 0 && (
          <button
            type="button"
            data-open={th.id}
            onClick={(e) => {
              e.stopPropagation();
              onOpen(th.id);
            }}
            className="min-h-11 whitespace-nowrap text-[14px] font-medium text-ink underline motion-safe:transition-transform motion-safe:duration-150 active:scale-[0.97] decoration-ink/30 underline-offset-4 hover:decoration-ink"
          >
            Read all →
          </button>
        )}
      </footer>
    </section>
  );
}

const ARROW =
  "h-11 w-11 shrink-0 items-center justify-center rounded-lg border border-ink/15 bg-white motion-safe:transition-[border-color,transform] motion-safe:duration-150 hover:border-ink/40 active:scale-[0.97]";

const FACE_DOT: Record<Stage, string> = {
  waiting: "bg-neutral-300",
  talking: "bg-ink",
  judging: "bg-ink",
  match: "bg-cobalt",
  nomatch: "bg-ink",
  failed: "bg-red-500",
};

/** The conversation in focus in the centre, its neighbours beside it, faces underneath. Circular; nothing moves on its own. */
export function RunCarousel({
  pid,
  threads,
  focusId,
  onFocus,
  showNarrator,
  onOpen,
  keysEnabled,
  connected = true,
}: {
  pid: string;
  threads: CarouselThread[];
  focusId: string | null;
  onFocus: (id: string) => void;
  showNarrator: boolean;
  onOpen: (id: string) => void;
  keysEnabled: boolean;
  connected?: boolean;
}) {
  const [trackRef, W] = useWidth<HTMLDivElement>();
  const faceRow = useRef<HTMLDivElement>(null);
  const swipe = useRef<{ x: number; t: number } | null>(null);
  const dragged = useRef(false);
  const n = threads.length;
  // Focus is kept by id, so it does not jump when more conversations arrive.
  const found = threads.findIndex((x) => x.id === focusId);
  const idx = found < 0 ? 0 : found;
  const go = (i: number) => n && onFocus(threads[((i % n) + n) % n].id);
  const offsets = threads.map((_, i) => circularOffset(i, idx, n));
  // The layout before the last move: a card that moves more than one place jumps instead of sliding across the centre,
  // and when a new conversation arrives everything settles at once.
  const layoutKey = `${idx}:${n}`;
  const [layout, setLayout] = useState({ key: layoutKey, n, offsets, before: new Map<string, number>() });
  if (layout.key !== layoutKey) {
    setLayout({ key: layoutKey, n, offsets, before: new Map(threads.map((x, i) => [x.id, layout.offsets[layout.n === n ? i : -1]])) });
  }
  const arrived = layout.n !== n;

  useEffect(() => {
    if (!keysEnabled) return;
    const onKey = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement | null;
      if (el && (el.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName))) return;
      if (e.defaultPrevented || e.altKey || e.metaKey || e.ctrlKey || e.shiftKey) return;
      if (e.key === "ArrowRight") go(idx + 1);
      if (e.key === "ArrowLeft") go(idx - 1);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  useEffect(() => {
    const row = faceRow.current;
    const el = row?.children[idx] as HTMLElement | undefined;
    if (!row || !el) return;
    // Measured against the row itself, so the arrow and the page margin do not shift it.
    const left = el.getBoundingClientRect().left - row.getBoundingClientRect().left + row.scrollLeft;
    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    row.scrollTo({ left: left - row.clientWidth / 2 + el.clientWidth / 2, behavior: still ? "auto" : "smooth" });
  }, [idx]);

  const phone = W > 0 && W < 640;
  // On a phone the card in focus takes the width and its neighbours show only their edge (PEEK px, padding, no text):
  // a wider sliver showed cut words, and an 80% card left little room for the conversation (iPhone 15, #309).
  const PEEK = 10;
  const gap = phone ? 8 : 14;
  const cw = phone ? Math.max(0, W - 2 * (PEEK + gap)) : Math.min(500, W * 0.46);
  const sw = phone ? cw * 0.9 : Math.max(0, (W - cw - 2 * gap) / 2);
  const ch = 460;
  const sh = 400;
  const names = faceNames(threads.map((x) => x.name));
  const shown = visibleOffsets(n);

  const place = (r: number) => {
    const left = (W - cw) / 2;
    if (r === 0) return { x: left, w: cw, h: ch, y: 0 };
    const x = r < 0 ? left - gap - sw + (r + 1) * (sw + gap) : left + cw + gap + (r - 1) * (sw + gap);
    return { x, w: sw, h: sh, y: (ch - sh) / 2 };
  };

  const focus = threads[idx];
  const stages = threads.map((x) => stageOf(x.t));
  const focusStage = stages[idx];
  const nextLive = threads.findIndex((_, i) => i !== idx && isLive(stages[i]));
  const narr = focus
    ? narratorCopy(focusStage, {
        first: names[idx],
        reason: focus.t.result?.verdict.reasons[0],
        myTurnNext: nextSpeakerIsMe(focus.t.turns, pid),
      })
    : null;

  return (
    <div className="space-y-4">
      {showNarrator && narr && (
        // Room for two lines whatever it says, so the cards under it do not move with every message.
        <div className="flex min-h-[104px] flex-col gap-2 rounded-xl bg-ink px-5 py-4 text-white sm:min-h-[84px] sm:flex-row sm:items-center sm:gap-4">
          <p className="flex shrink-0 items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.08em] text-cobalt-soft">
            <span aria-hidden className="h-1.5 w-1.5 rounded-full bg-cobalt-soft" />
            Right now
          </p>
          <div aria-live="polite" className="min-w-0 flex-1">
            <p className="line-clamp-2 font-display text-[16.5px] font-medium leading-snug">{narr}</p>
          </div>
          {(() => {
            const show = isFinished(focusStage) && nextLive >= 0;
            return (
              <button
                type="button"
                aria-hidden={!show}
                tabIndex={show ? 0 : -1}
                onClick={() => show && go(nextLive)}
                className={buttonClass("primary", `shrink-0 self-start sm:self-center ${show ? "" : "max-sm:hidden sm:invisible"}`)}
              >
                Next: {nextLive >= 0 ? names[nextLive] : ""} is talking →
              </button>
            );
          })()}
        </div>
      )}

      <div
        ref={trackRef}
        className="relative touch-pan-y overflow-hidden"
        style={{ height: ch }}
        onPointerDown={(e) => {
          swipe.current = { x: e.clientX, t: e.timeStamp };
          dragged.current = false;
          // No setPointerCapture here: it retargets the click to this track, so "Read all" and the side cards
          // never got their clicks. Touch is captured implicitly by the browser, and a mouse drag that leaves
          // the track is simply not a swipe.
        }}
        onPointerUp={(e) => {
          const s = swipe.current;
          swipe.current = null;
          if (!s) return;
          const dx = e.clientX - s.x;
          const v = Math.abs(dx) / Math.max(1, e.timeStamp - s.t);
          dragged.current = Math.abs(dx) > 10;
          // A long drag or a quick flick both count.
          if (Math.abs(dx) > 45 || (Math.abs(dx) > 10 && v > 0.11)) go(idx + (dx < 0 ? 1 : -1));
        }}
        onPointerCancel={() => {
          swipe.current = null;
        }}
        onClickCapture={(e) => {
          // A drag that ends on a side card must not also select it.
          if (dragged.current) {
            e.stopPropagation();
            e.preventDefault();
            dragged.current = false;
          }
        }}
      >
        {W > 0 &&
          threads.map((th, i) => {
            const r = offsets[i];
            const jump = arrived || wraps(layout.before.get(th.id), r);
            const visible = r === 0 || shown.includes(r);
            const role: Role = r === 0 ? "center" : visible ? "side" : "hidden";
            // Hidden cards wait just outside the edge they will come in from.
            const p = place(visible ? r : r < 0 ? -2 : 2);
            return (
              <div
                key={th.id}
                className={`absolute left-0 top-0 ${jump ? "" : `motion-safe:transition-[transform,opacity] ${EASE}`} ${visible ? "opacity-100" : "pointer-events-none opacity-0"}`}
                style={{ width: p.w, height: p.h, transform: `translate(${p.x}px, ${p.y}px)` }}
              >
                <Card pid={pid} th={th} role={role} onOpen={onOpen} onFocus={onFocus} connected={connected} />
              </div>
            );
          })}
      </div>

      <div className="flex items-center gap-2.5">
        <button type="button" aria-label="Previous conversation" onClick={() => go(idx - 1)} className={`${n > 1 ? "flex" : "hidden"} ${ARROW}`}>
          ←
        </button>
        {/* Phone: three whole faces at a time and the row snaps to a face, so none is cut at the arrows. */}
        <div
          ref={faceRow}
          className="grid min-w-0 flex-1 snap-x snap-mandatory auto-cols-[calc((100%-0.5rem)/3)] grid-flow-col gap-1 overflow-x-auto overscroll-x-contain [scrollbar-width:none] sm:flex sm:snap-none"
        >
          {threads.map((th, i) => {
            const st = stages[i];
            const cur = i === idx;
            return (
              <button
                key={th.id}
                type="button"
                data-face={th.id}
                aria-current={cur ? "true" : undefined}
                aria-label={`${th.name}: ${SHORT_STATE[st]}`}
                onClick={() => onFocus(th.id)}
                className={`flex min-w-0 snap-center flex-col items-center gap-0.5 rounded-lg px-1 py-1.5 motion-safe:transition-transform motion-safe:duration-150 active:scale-[0.97] ${
                  n > 1 ? "sm:min-w-16 sm:flex-1 sm:shrink" : "sm:w-[84px] sm:shrink-0"
                } ${cur ? "bg-wash" : "hover:bg-neutral-50"}`}
              >
                <span aria-hidden className="relative">
                  {th.logo ? (
                    <AgentFace name={th.name} logo={th.logo} lit={st === "match"} small />
                  ) : (
                    <span
                      className={`inline-flex h-8 w-8 items-center justify-center rounded-full font-display text-[11px] font-bold ${
                        st === "match" ? "bg-cobalt text-white" : "border border-ink/15 bg-white"
                      }`}
                    >
                      {initials(th.name)}
                    </span>
                  )}
                  <span className={`absolute -bottom-0.5 -right-0.5 h-[11px] w-[11px] rounded-full border-2 border-white ${FACE_DOT[st]}`} />
                </span>
                <span className={`max-w-full truncate text-[12.5px] leading-tight ${cur ? "font-bold" : "font-medium"}`}>{names[i]}</span>
                <span className="max-w-full truncate text-[11px] leading-tight text-neutral-500">{SHORT_STATE[st]}</span>
              </button>
            );
          })}
        </div>
        <button type="button" aria-label="Next conversation" onClick={() => go(idx + 1)} className={`${n > 1 ? "flex" : "hidden"} ${ARROW}`}>
          →
        </button>
      </div>
    </div>
  );
}
