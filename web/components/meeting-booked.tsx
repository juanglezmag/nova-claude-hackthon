"use client";

import type { Intro } from "@/lib/api";
import { timeLabel } from "@/lib/meetings";
import { TextLink } from "@/components/ui";

/** A live meeting on an intro: proposed or confirmed, not cancelled. */
export function bookedMeeting(i: Intro | undefined) {
  const m = i?.status === "accepted" ? i.meeting : null;
  return m && m.status !== "cancelled" ? m : null;
}

/** C10: the agents booked it. "Meeting booked · 18:30 · Mesa 1", then who still has to confirm, and the link. */
export function MeetingBooked({ intro, pid, name }: { intro: Intro; pid: string; name: string }) {
  const m = bookedMeeting(intro);
  if (!m) return null;
  const waiting = m.status === "proposed";
  return (
    <div className="enter flex w-full flex-wrap items-center justify-between gap-x-5 gap-y-2">
      <div className="min-w-0">
        <p className="flex flex-wrap items-center gap-x-2 font-medium text-cobalt">
          <span aria-hidden className="h-2 w-2 shrink-0 rounded-full bg-cobalt" />
          <span>Meeting booked</span>
          <span className="tabular-nums">· {timeLabel(m.at)}</span>
          <span className="break-words">· {m.place}</span>
        </p>
        {waiting && (
          <p className="text-[15px] text-neutral-600">
            {m.proposed_by_you ? `Waiting for ${name} to confirm.` : "Confirm it or say you can't make it."}
          </p>
        )}
      </div>
      <TextLink href={`/meetings/${pid}`}>{waiting && !m.proposed_by_you ? "Confirm in Meetings" : "See in Meetings"}</TextLink>
    </div>
  );
}
