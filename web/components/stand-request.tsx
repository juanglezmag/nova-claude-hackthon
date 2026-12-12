"use client";

import { useCallback, useState } from "react";
import { ApiError, bookStandMeeting, getStandProposal, type Intro } from "@/lib/api";
import { dayLabel, timeLabel } from "@/lib/meetings";
import { useLoad } from "@/lib/use-load";
import { MeetingBooked } from "@/components/meeting-booked";
import { ErrorBox } from "@/components/states";
import { Button } from "@/components/ui";

interface RequestProps {
  standId: string;
  pid: string;
  refresh: () => void;
  expanded?: boolean;
}

/** Looking at an available time never reserves it, even on a staffed stand. */
export function StandRequest(props: RequestProps) {
  const [open, setOpen] = useState(props.expanded ?? false);
  return open ? (
    <Proposal {...props} />
  ) : (
    <Button className="w-full sm:w-auto" onClick={() => setOpen(true)}>Check meeting times</Button>
  );
}

function Proposal({ standId, pid, refresh }: RequestProps) {
  const fetchProposal = useCallback(async () => {
    try {
      return await getStandProposal(standId, pid);
    } catch (e) {
      if (e instanceof ApiError && ["not_a_match", "declined", "no_slot", "bad_schedule", "already_requested"].includes(e.code)) {
        return { unavailable: e.message };
      }
      throw e;
    }
  }, [standId, pid]);
  const { data, loading, error, retry } = useLoad(fetchProposal, "Could not check availability.");
  const [problem, setProblem] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState<Intro | null>(null);

  if (sent) return <MeetingBooked intro={sent} pid={pid} name={sent.other_name} />;
  if (loading) return <p role="status" className="text-sm text-neutral-600">Checking availability…</p>;
  if (error || !data) return <ErrorBox message={error || "Could not check availability."} onRetry={retry} />;
  if ("unavailable" in data) return <p className="text-[15px] text-neutral-600">{data.unavailable}</p>;
  const slot = data;

  async function send() {
    setBusy(true);
    setProblem(null);
    try {
      setSent(await bookStandMeeting(standId, pid, slot));
    } catch (e) {
      setProblem(e instanceof Error ? e.message : "Could not send this request.");
      retry();
    } finally {
      setBusy(false);
      refresh();
    }
  }

  return (
    <div className="w-full space-y-3">
      <div className="space-y-1 text-[15px] leading-snug">
        <p className="font-medium break-words">{slot.staffed ? "Suggested time" : "Demo stand · Sample time"} · {slot.team}</p>
        <p className="tabular-nums">{dayLabel(slot.at)} · {timeLabel(slot.at)} Madrid · {slot.place}</p>
        <p className="text-neutral-600">
          {slot.staffed ? "15 minutes. A recruiter must confirm before it goes on your calendar." :
            "This stand has no recruiting team taking requests. Nothing has been booked."}
        </p>
      </div>
      {slot.staffed && <Button onClick={send} disabled={busy} className="w-full sm:w-auto">
        {busy ? "Sending…" : "Send meeting request"}
      </Button>}
      {problem && <p role="alert" className="text-[15px] text-red-700">{problem}</p>}
    </div>
  );
}
