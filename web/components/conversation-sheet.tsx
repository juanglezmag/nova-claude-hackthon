"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { firstName, nextSpeakerIsMe, stageOf } from "@/lib/run-carousel";
import { Bubbles, StatusLine, type CarouselThread } from "@/components/run-carousel";
import { AgentFace } from "@/components/company-agent";

// Opens on the drawer curve, closes faster; the scrim moves with it as one piece.
const OPEN = "duration-[400ms] ease-[cubic-bezier(0.32,0.72,0,1)]";
const CLOSE = "duration-200 ease-[cubic-bezier(0.23,1,0.32,1)]";

/** One conversation in full, live, over the run screen. ← → go to the previous or next one without closing it. */
export function ConversationSheet({
  pid,
  threads,
  openId,
  onClose,
  onMove,
  connected = true,
  onRetry,
  pageLinks = true,
}: {
  pid: string;
  threads: CarouselThread[];
  openId: string | null;
  onClose: () => void;
  onMove: (id: string) => void;
  connected?: boolean;
  onRetry?: () => void;
  pageLinks?: boolean; // false in the sample run: its conversations are not the visitor's
}) {
  const open = openId !== null;
  // Keep showing the last conversation while the sheet slides out.
  const [shownId, setShownId] = useState(openId);
  if (openId && openId !== shownId) setShownId(openId);
  const i = threads.findIndex((x) => x.id === shownId);
  const th = i >= 0 ? threads[i] : null;
  const n = threads.length;

  const body = useRef<HTMLDivElement>(null);
  const atBottom = useRef(false);
  const closeBtn = useRef<HTMLButtonElement>(null);
  const panel = useRef<HTMLElement>(null);
  const wasOpen = useRef(false);

  const move = (d: number) => n && onMove(threads[(((i + d) % n) + n) % n].id);

  // Focus goes into the sheet on open. On close it goes back to the conversation last shown, which may not be
  // the one that opened it: its "Read all" if that card is in view, otherwise its face under the carousel.
  useEffect(() => {
    if (open) {
      wasOpen.current = true;
      requestAnimationFrame(() => closeBtn.current?.focus()); // after the sheet turns visible, or focus() is a no-op
    } else if (wasOpen.current) {
      wasOpen.current = false;
      const visible = (el: Element | null) => (el && !el.closest("[inert]") ? (el as HTMLElement) : null);
      const back =
        visible(document.querySelector(`[data-open="${CSS.escape(shownId ?? "")}"]`)) ??
        visible(document.querySelector(`[data-face="${CSS.escape(shownId ?? "")}"]`));
      back?.focus();
    }
  }, [open, shownId]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") return onClose();
      // aria-modal: Tab stays inside the sheet instead of reaching the page under the scrim.
      if (e.key === "Tab" && panel.current) {
        const items = [...panel.current.querySelectorAll<HTMLElement>("button, a[href], [tabindex]:not([tabindex='-1'])")];
        if (!items.length) return;
        const first = items[0];
        const last = items[items.length - 1];
        const inside = panel.current.contains(document.activeElement);
        if (e.shiftKey && (document.activeElement === first || !inside)) {
          e.preventDefault();
          last.focus();
        } else if (!e.shiftKey && (document.activeElement === last || !inside)) {
          e.preventDefault();
          first.focus();
        }
        return;
      }
      if (e.altKey || e.metaKey || e.ctrlKey || e.shiftKey) return;
      if (e.key === "ArrowRight") move(1);
      if (e.key === "ArrowLeft") move(-1);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  // A new conversation starts at the top; new messages keep it at the bottom only if it already was there.
  useEffect(() => {
    if (body.current) body.current.scrollTop = 0;
    atBottom.current = false;
  }, [th?.id]);
  const turns = th?.t.turns.length ?? 0;
  useEffect(() => {
    const el = body.current;
    if (el && atBottom.current) el.scrollTop = el.scrollHeight;
  }, [turns]);

  const stage = th ? stageOf(th.t) : "waiting";
  const result = th?.t.result ?? null;

  return (
    <>
      <div
        aria-hidden
        onClick={onClose}
        className={`fixed inset-0 z-40 bg-ink/35 transition-opacity ${open ? `opacity-100 ${OPEN}` : `pointer-events-none opacity-0 ${CLOSE}`}`}
      />
      <section
        ref={panel}
        role="dialog"
        aria-modal="true"
        aria-label={th ? `Conversation with ${th.name}` : "Conversation"}
        inert={!open}
        className={`fixed inset-x-0 bottom-0 z-50 flex h-[88dvh] flex-col rounded-t-xl border-t border-line bg-white motion-safe:transition-[transform,visibility] motion-reduce:transition-opacity ${open ? `visible ${OPEN}` : `invisible ${CLOSE} motion-reduce:opacity-0`} sm:inset-y-0 sm:left-auto sm:right-0 sm:h-full sm:w-[min(560px,100%)] sm:rounded-none sm:border-l sm:border-t-0 ${
          open ? "translate-x-0 translate-y-0" : "translate-y-full sm:translate-x-full sm:translate-y-0"
        }`}
      >
        {th && (
          <>
            <header className="flex items-center gap-3 px-4 py-3">
              <AgentFace name={th.name} logo={th.logo} lit={stage === "match"} />
              <div className="min-w-0 flex-1">
                <p className="truncate font-medium leading-tight">{th.name}</p>
                {th.headline && <p className="truncate text-[13px] text-neutral-500">{th.headline}</p>}
              </div>
              <div className="flex shrink-0 items-center gap-1.5 text-[13px] tabular-nums text-neutral-500">
                <button type="button" aria-label="Previous conversation" onClick={() => move(-1)} className="flex h-10 w-10 items-center justify-center rounded-lg border border-ink/15 transition-colors hover:border-ink/40">
                  ←
                </button>
                {i + 1}/{n}
                <button type="button" aria-label="Next conversation" onClick={() => move(1)} className="flex h-10 w-10 items-center justify-center rounded-lg border border-ink/15 transition-colors hover:border-ink/40">
                  →
                </button>
                <button ref={closeBtn} type="button" aria-label="Close" onClick={onClose} className="ml-1 flex h-10 w-10 items-center justify-center rounded-lg border border-ink/15 transition-colors hover:border-ink/40">
                  ✕
                </button>
              </div>
            </header>
            <StatusLine
              stage={stage}
              first={firstName(th.name)}
              reason={result?.verdict.reasons[0]}
              myTurnNext={nextSpeakerIsMe(th.t.turns, pid)}
              connected={connected}
              live
            />
            {!connected && onRetry && (
              <div role="alert" className="flex flex-wrap items-center justify-between gap-x-4 border-b border-red-300 bg-red-50 px-4 py-2 text-[14px] text-red-900">
                <p>The live connection dropped before the run finished.</p>
                <button type="button" onClick={onRetry} className="min-h-11 font-medium underline underline-offset-4">
                  Try again
                </button>
              </div>
            )}
            <div
              ref={body}
              onScroll={(e) => {
                const el = e.currentTarget;
                atBottom.current = el.scrollHeight - el.scrollTop - el.clientHeight < 40;
              }}
              className="min-h-0 flex-1 overflow-y-auto overscroll-contain px-5 pb-8 pt-4"
            >
              <ol className="flex flex-col gap-3.5">
                <Bubbles pid={pid} name={th.name} turns={th.t.turns} stage={stage} myTurnNext={nextSpeakerIsMe(th.t.turns, pid)} connected={connected} />
              </ol>
              {result && (
                <div className={`mt-5 rounded-xl p-4 ${result.is_match ? "bg-wash" : "bg-neutral-50"}`}>
                  <p className="font-display text-lg font-bold">
                    {result.is_match ? "Worth meeting" : "Your agent said no"} · {result.score}/100
                  </p>
                  {result.verdict.reasons.length > 0 && (
                    <ul className="mt-2 list-disc space-y-1 pl-5 text-[15px]">
                      {result.verdict.reasons.map((r, k) => (
                        <li key={k}>{r}</li>
                      ))}
                    </ul>
                  )}
                  {pageLinks && <Link
                    href={`/conversations/${result.conversation_id}`}
                    className="mt-3 inline-flex min-h-11 items-center text-[14px] font-medium underline decoration-ink/30 underline-offset-4 hover:decoration-ink"
                  >
                    Open as a page →
                  </Link>}
                </div>
              )}
            </div>
          </>
        )}
      </section>
    </>
  );
}
