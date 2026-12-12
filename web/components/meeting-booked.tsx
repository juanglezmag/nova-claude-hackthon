"use client";

import type { Intro } from "@/lib/api";
import { dayLabel, timeLabel } from "@/lib/meetings";
import { standLogo } from "@/lib/partners";
import { AgentFace } from "@/components/company-agent";
import { TextLink } from "@/components/ui";

/** A live meeting on an intro: proposed or confirmed, not cancelled. */
export function bookedMeeting(i: Intro | undefined) {
  const m = i?.status === "accepted" && !i.simulated ? i.meeting : null;
  return m && m.status !== "cancelled" ? m : null;
}

/** Pending and confirmed meetings must be distinguishable on every surface. */
export function MeetingBooked({ intro, pid, name }: { intro: Intro; pid: string; name: string }) {
  const m = bookedMeeting(intro);
  if (!m) return null;
  const waiting = m.status === "proposed";
  return (
    <div className="enter w-full space-y-3">
    <RouteNote intro={intro} />
    <div className="flex w-full flex-wrap items-center justify-between gap-x-5 gap-y-2">
      <div className="min-w-0">
        <p className="flex flex-wrap items-center gap-x-2 font-medium text-cobalt">
          <span aria-hidden className="h-2 w-2 shrink-0 rounded-full bg-cobalt" />
          <span>{waiting ? (m.proposed_by_you ? "Request sent" : "Time proposed") : "Meeting confirmed"}</span>
          <span className="tabular-nums">· {dayLabel(m.at)} · {timeLabel(m.at)} Madrid</span>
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
    </div>
  );
}

/** #214, company route: "Karumi · Hiring sends you to Karumi · Engineering", with the company's logo and why you fit
 * (the judge's short public reason, shown to the candidate only). Nothing for an intro nobody routed. */
export function RouteNote({ intro }: { intro: Intro }) {
  if (!intro.routed_from) return null;
  return (
    <div className="flex min-w-0 items-start gap-3">
      <AgentFace name={intro.other_name} logo={standLogo({ name: intro.other_name, is_stand: true })} small />
      <div className="min-w-0 text-[15px] leading-snug">
        <p className="break-words">
          <span className="font-medium">{intro.routed_from_name || "Their hiring team"}</span> sends you to{" "}
          <span className="font-medium">{intro.other_name}</span>
        </p>
        {intro.route_reason && <p className="break-words text-neutral-600">{intro.route_reason}</p>}
      </div>
    </div>
  );
}
