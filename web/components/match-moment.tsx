"use client";

import { useId } from "react";
import type { Intro } from "@/lib/api";
import { timeLabel } from "@/lib/meetings";
import { CopyButton } from "@/components/connect-agent";
import { StandPlace } from "@/components/stand-place";
import { TextLink } from "@/components/ui";
import { bookedMeeting } from "@/components/meeting-booked";

/** The double yes, made visible: the two circles of the logo slide together and their meeting point fills with cobalt.
 * Decorative; the words beside it carry the meaning. Stills for people who ask for less motion (globals.css). */
function Meet({ className = "" }: { className?: string }) {
  const id = useId().replace(/:/g, "");
  return (
    <svg viewBox="0 0 37 26" fill="none" aria-hidden className={className}>
      <defs>
        <clipPath id={`${id}c`}>
          <circle cx="13" cy="13" r="10.5" className="mm-a" />
        </clipPath>
      </defs>
      <circle cx="24" cy="13" r="10.5" fill="var(--color-cobalt)" clipPath={`url(#${id}c)`} className="mm-fill" />
      <circle cx="13" cy="13" r="10.5" stroke="currentColor" strokeWidth="2" className="mm-a" />
      <circle cx="24" cy="13" r="10.5" stroke="currentColor" strokeWidth="2" className="mm-b" />
    </svg>
  );
}

/** The meeting to celebrate: a confirmed one first, then the earliest. */
export function heroOf(booked: Intro[]): Intro | undefined {
  const time = (i: Intro) => new Date(bookedMeeting(i)?.at ?? 0).getTime();
  return [...booked].sort((a, b) => {
    const ca = bookedMeeting(a)?.status === "confirmed" ? 0 : 1;
    const cb = bookedMeeting(b)?.status === "confirmed" ? 0 : 1;
    return ca - cb || time(a) - time(b);
  })[0];
}

/** End of a run with at least one meeting booked: the moment the product exists for. Who, when, where, and the
 * question to open with, then the way to Meetings. */
export function MatchMoment({ intro, pid, more }: { intro: Intro; pid: string; more: number }) {
  const m = bookedMeeting(intro);
  if (!m) return null;
  const waiting = m.status === "proposed" && !m.proposed_by_you;
  return (
    <section aria-label="Your match" className="enter overflow-hidden rounded-2xl bg-ink p-6 text-white sm:p-8">
      <div className="flex flex-col gap-6 sm:flex-row sm:items-start sm:gap-8">
        <Meet className="h-14 w-auto shrink-0 self-start text-white sm:h-20" />
        <div className="min-w-0 flex-1 space-y-4">
          <div className="space-y-1">
            <p className="text-sm font-medium uppercase tracking-[0.12em] text-cobalt-soft">It&apos;s a match</p>
            <h2 className="break-words font-display text-[26px] font-semibold leading-tight sm:text-[32px]">
              You&apos;re meeting {intro.other_name}
            </h2>
            <p className="flex flex-wrap items-center gap-x-2 text-[17px] text-white/85">
              <span className="tabular-nums">{timeLabel(m.at)}</span>
              <span aria-hidden>·</span>
              <span className="min-w-0 [&>button]:text-cobalt-soft [&>button]:decoration-cobalt-soft/40">
                <StandPlace place={m.place} />
              </span>
            </p>
            <p className="text-[15px] text-white/70">
              {waiting ? "Both agents said yes. Confirm it in Meetings." : "Both agents said yes. Your time is held."}
            </p>
          </div>
          {intro.first_question && (
            <div className="space-y-3 border-t border-white/15 pt-4">
              <p className="text-sm font-medium text-white/60">Open with</p>
              <p className="break-words text-[17px] leading-snug">&ldquo;{intro.first_question}&rdquo;</p>
              <CopyButton text={intro.first_question} label="Copy question" className="w-full sm:w-auto" />
            </div>
          )}
          <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-[15px] [&_a]:text-white [&_a]:underline">
            <TextLink href={`/meetings/${pid}`}>{waiting ? "Confirm in Meetings" : "See in Meetings"}</TextLink>
            {more > 0 && <span className="text-white/60">+{more} more booked below</span>}
          </div>
        </div>
      </div>
    </section>
  );
}
