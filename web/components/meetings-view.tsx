"use client";

import { useState } from "react";
import { askLabel, bareQuestion } from "@/lib/brief";
import { cancelMeeting, confirmMeeting, proposeMeeting, type Intro, type Meeting } from "@/lib/api";
import { buildIcs, clashes as findClashes, dayLabel, isoToMadridWall, madridWallToIso, nextHalfHourWall, timeLabel } from "@/lib/meetings";
import { useIntros } from "@/lib/use-intros";
import { Chip, Empty, ErrorBox, Loading } from "@/components/states";
import { Avatar, Button, PageTitle, SectionTitle, TextLink } from "@/components/ui";

type Scheduled = Intro & { meeting: NonNullable<Intro["meeting"]> };

function downloadIcs(i: Scheduled) {
  const ics = buildIcs({ id: i.id, at: i.meeting.at, name: i.other_name, place: i.meeting.place, question: i.first_question ? bareQuestion(i.first_question) : undefined });
  const url = URL.createObjectURL(new Blob([ics], { type: "text/calendar" }));
  const a = document.createElement("a");
  a.href = url;
  a.download = `meet-${i.other_name.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") || "someone"}.ics`;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 10_000); // Safari cancels the download if it is revoked at once
}

export function MeetingsView({ pid }: { pid: string }) {
  const { intros, error, refresh } = useIntros(pid);

  if (error && !intros) return <ErrorBox message={error} onRetry={refresh} />;
  if (!intros) return <Loading label="Loading your meetings…" />;

  const accepted = intros.filter((i) => i.status === "accepted");
  const withTime = accepted.filter((i): i is Scheduled => !!i.meeting);
  const cancelled = withTime.filter((i) => i.meeting.status === "cancelled");
  const scheduled = withTime
    .filter((i) => i.meeting.status !== "cancelled")
    .sort((a, b) => new Date(a.meeting.at).getTime() - new Date(b.meeting.at).getTime());
  const unscheduled = accepted.filter((i) => !i.meeting);
  const cancelledAfter = (i: Scheduled) => (i.meeting.cancelled_by_you ? "You cancelled this meeting." : `${i.other_name} cancelled this meeting.`);
  const clashes = findClashes(scheduled.map((i) => ({ id: i.id, at: i.meeting.at })));
  const days = new Map<string, Scheduled[]>();
  for (const i of scheduled) days.set(dayLabel(i.meeting.at), [...(days.get(dayLabel(i.meeting.at)) ?? []), i]);

  return (
    <div className="space-y-12">
      <PageTitle title="Meetings">
        <p>When and where you meet the people who said yes. Times are Madrid time.</p>
      </PageTitle>
      {error && <ErrorBox message={error} onRetry={refresh} />}

      {accepted.length === 0 && (
        <Empty title="No meetings yet">
          When you and someone both say yes, set a time here. Start from <TextLink href={`/results/${pid}`}>who to meet</TextLink>.
        </Empty>
      )}

      {scheduled.length > 0 && (
        <section className="space-y-6">
          <SectionTitle aside={scheduled.length}>Your agenda</SectionTitle>
          {[...days].map(([day, list]) => (
            <div key={day} className="space-y-2">
              <h3 className="text-sm font-medium text-neutral-600">{day}</h3>
              <ol className="divide-y divide-line rounded-xl border border-ink">
                {list.map((i) => (
                  <AgendaRow key={i.id} i={i} pid={pid} clash={clashes.has(i.id)} onDone={refresh} />
                ))}
              </ol>
            </div>
          ))}
        </section>
      )}

      {cancelled.length > 0 && (
        <section className="space-y-2">
          <SectionTitle aside={cancelled.length}>Cancelled</SectionTitle>
          <ul className="divide-y divide-line">
            {cancelled.map((i) => (
              <li key={i.id} className="space-y-3 py-4">
                <div className="flex min-w-0 items-center gap-3">
                  <Avatar name={i.other_name} />
                  <div className="min-w-0 flex-1">
                    <p className="truncate font-medium">{i.other_name}</p>
                    <p className="text-sm text-neutral-500">
                      {cancelledAfter(i)} Was {dayLabel(i.meeting.at)}, {timeLabel(i.meeting.at)}.
                    </p>
                  </div>
                  <Chip tone="muted">Cancelled</Chip>
                </div>
                <ProposeForm id={i.id} meeting={null} propose={(at, place) => proposeMeeting(i.id, pid, at, place)} onDone={refresh} />
              </li>
            ))}
          </ul>
        </section>
      )}

      {unscheduled.length > 0 && (
        <section className="space-y-2">
          <SectionTitle aside={unscheduled.length}>Set a time</SectionTitle>
          <ul className="divide-y divide-line">
            {unscheduled.map((i) => (
              <li key={i.id} className="space-y-3 py-4">
                <div className="flex min-w-0 items-center gap-3">
                  <Avatar name={i.other_name} lit />
                  <div className="min-w-0">
                    <p className="truncate font-medium">{i.other_name}</p>
                    {i.headline && <p className="truncate text-sm text-neutral-500">{i.headline}</p>}
                  </div>
                </div>
                <ProposeForm id={i.id} meeting={i.meeting} propose={(at, place) => proposeMeeting(i.id, pid, at, place)} onDone={refresh} />
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}

function AgendaRow({ i, pid, clash, onDone }: { i: Scheduled; pid: string; clash: boolean; onDone: () => void }) {
  const [editing, setEditing] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const m = i.meeting;
  const mustConfirm = m.status === "proposed" && !m.proposed_by_you;

  async function confirm() {
    setBusy(true);
    setError(null);
    try {
      await confirmMeeting(i.id, pid, m.at); // the time on screen: a change made meanwhile answers 409
      onDone();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not confirm.");
      onDone(); // reload, so a changed time shows
    } finally {
      setBusy(false);
    }
  }

  return (
    <li className={`min-w-0 space-y-3 px-4 py-4 ${mustConfirm ? "bg-mint/40" : ""}`}>
      <div className="flex min-w-0 items-start gap-4">
        <p className="w-14 shrink-0 font-display text-xl font-bold tabular-nums leading-tight">{timeLabel(m.at)}</p>
        <div className="min-w-0 flex-1">
          <p className="truncate font-medium leading-tight">{i.other_name}</p>
          <p className="break-words text-[15px] text-neutral-600">{m.place}</p>
          {bareQuestion(i.first_question) && <p className="mt-1 break-words text-[15px]">{askLabel(i.other_name)}: “{bareQuestion(i.first_question)}”</p>}
        </div>
        <Chip tone={m.status === "confirmed" ? "good" : "muted"}>
          {m.status === "confirmed" ? "Confirmed" : m.proposed_by_you ? "Waiting" : "Proposed"}
        </Chip>
      </div>
      {clash && <p className="text-[15px] text-red-800">Less than 30 minutes from another meeting. Move one of them.</p>}
      {m.status === "proposed" && m.proposed_by_you && <p className="text-[15px] text-neutral-600">Waiting for {i.other_name} to confirm.</p>}
      <div className="flex flex-wrap items-center gap-x-5 gap-y-2">
        {mustConfirm && (
          <Button onClick={confirm} disabled={busy}>
            {busy ? "Confirming…" : "Confirm this time"}
          </Button>
        )}
        <button
          onClick={() => setEditing((v) => !v)}
          aria-expanded={editing}
          className="inline-flex min-h-11 items-center text-[15px] underline decoration-ink/30 underline-offset-4 hover:decoration-ink"
        >
          {editing ? "Close" : mustConfirm ? "Suggest another time" : "Change"}
        </button>
        {m.status === "confirmed" && (
          <button
            onClick={() => downloadIcs(i)}
            className="inline-flex min-h-11 items-center text-[15px] underline decoration-ink/30 underline-offset-4 hover:decoration-ink"
          >
            Add to calendar
          </button>
        )}
        <CancelMeeting cancel={() => cancelMeeting(i.id, pid)} onDone={onDone} />
      </div>
      {editing && (
        <ProposeForm
          id={i.id}
          meeting={m}
          propose={(at, place) => proposeMeeting(i.id, pid, at, place)}
          onDone={() => {
            setEditing(false);
            onDone();
          }}
        />
      )}
      {error && <ErrorBox message={error} />}
    </li>
  );
}

/** "Cancel meeting", then a confirm step: the other side gets an email. `cancel` differs for attendee and recruiter. */
export function CancelMeeting({ cancel, onDone }: { cancel: () => Promise<unknown>; onDone: () => void }) {
  const [asking, setAsking] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function run() {
    setBusy(true);
    setError(null);
    try {
      await cancel();
      setAsking(false);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not cancel the meeting.");
    } finally {
      setBusy(false);
      onDone(); // reload: the other side may have cancelled first
    }
  }

  if (!asking)
    return (
      <button
        onClick={() => setAsking(true)}
        className="inline-flex min-h-11 items-center text-[15px] text-red-800 underline decoration-red-800/30 underline-offset-4 hover:decoration-red-800"
      >
        Cancel meeting
      </button>
    );
  return (
    <div role="group" aria-label="Cancel this meeting" className="w-full space-y-3 rounded-lg border border-ink/20 p-3">
      <p className="text-[15px]">Cancel this meeting? The other side gets an email.</p>
      <div className="flex flex-wrap gap-3">
        <Button onClick={run} disabled={busy}>
          {busy ? "Cancelling…" : "Yes, cancel it"}
        </Button>
        <Button variant="secondary" onClick={() => setAsking(false)} disabled={busy}>
          Keep it
        </Button>
      </div>
      {error && <ErrorBox message={error} />}
    </div>
  );
}

/** Pick when and where. `propose` sends it: an attendee and a recruiter call different routes. */
export function ProposeForm({
  id: introId,
  meeting,
  propose,
  onDone,
}: {
  id: string;
  meeting?: Meeting | null;
  propose: (at: string, place: string) => Promise<unknown>;
  onDone: () => void;
}) {
  const [at, setAt] = useState(() => (meeting ? isoToMadridWall(meeting.at) : nextHalfHourWall()));
  const [place, setPlace] = useState(meeting?.place ?? "");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const id = `meet-${introId}`;

  async function send(e: React.FormEvent) {
    e.preventDefault();
    if (busy) return;
    const when = madridWallToIso(at);
    if (!when) return setError("Pick a day and a time.");
    if (!place.trim()) return setError("Say where: a stand, a table, the coffee bar.");
    setBusy(true);
    setError(null);
    try {
      await propose(when, place.trim());
      onDone();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not send the time.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={send} className="grid gap-3 sm:grid-cols-[auto_minmax(0,1fr)_auto] sm:items-end">
      <label className="grid gap-1 text-sm font-medium text-neutral-600" htmlFor={`${id}-at`}>
        When (Madrid time)
        <input
          id={`${id}-at`}
          type="datetime-local"
          value={at}
          onChange={(e) => setAt(e.target.value)}
          className="min-h-11 rounded-lg border border-ink/25 px-3 text-[16px] text-ink"
        />
      </label>
      <label className="grid min-w-0 gap-1 text-sm font-medium text-neutral-600" htmlFor={`${id}-place`}>
        Where
        <input
          id={`${id}-place`}
          value={place}
          maxLength={120}
          onChange={(e) => setPlace(e.target.value)}
          placeholder="Stand 12, coffee bar…"
          className="min-h-11 min-w-0 rounded-lg border border-ink/25 px-3 text-[16px] text-ink"
        />
      </label>
      <Button type="submit" disabled={busy}>
        {busy ? "Sending…" : meeting ? "Send new time" : "Propose"}
      </Button>
      {error && (
        <div className="sm:col-span-3">
          <ErrorBox message={error} />
        </div>
      )}
    </form>
  );
}
