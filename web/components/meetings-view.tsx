"use client";

import { useState } from "react";
import { askLabel, bareQuestion } from "@/lib/brief";
import { cancelMeeting, confirmMeeting, proposeMeeting, type Intro, type Meeting } from "@/lib/api";
import { buildIcs, clashes as findClashes, dayLabel, isoToMadridWall, madridWallToIso, nextHalfHourWall, timeLabel } from "@/lib/meetings";
import { useIntros } from "@/lib/use-intros";
import { Chip, Empty, ErrorBox, Loading } from "@/components/states";
import { RouteNote } from "@/components/meeting-booked";
import { AgentFace } from "@/components/company-agent";
import { StandPlace } from "@/components/stand-place";
import { standLogo } from "@/lib/partners";
import { standNumber } from "@/lib/stands";
import { BAR_PLACE, byTime, splitBeers } from "@/lib/beer-shape";
import { BeerIcon } from "@/components/beer-icons";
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

/** "Cancel meeting", then a confirm step. `cancel` does the call and may throw; the caller reloads afterwards. */
export function CancelMeeting({ name, cancel, busy }: { name: string; cancel: () => Promise<void>; busy: boolean }) {
  const [asking, setAsking] = useState(false);
  if (!asking)
    return (
      <Button variant="secondary" onClick={() => setAsking(true)} disabled={busy}>
        Cancel meeting
      </Button>
    );
  return (
    <div role="group" aria-label="Cancel this meeting" className="w-full space-y-3 rounded-lg border border-ink/20 p-4">
      <p className="text-[15px] font-medium">Cancel this meeting? {name} gets an email.</p>
      <div className="flex flex-wrap gap-3">
        <Button
          onClick={async () => {
            await cancel();
            setAsking(false);
          }}
          disabled={busy}
        >
          {busy ? "Cancelling…" : "Yes, cancel it"}
        </Button>
        <Button variant="secondary" onClick={() => setAsking(false)} disabled={busy}>
          Keep it
        </Button>
      </div>
    </div>
  );
}

/** Who cancelled and the old time. Cancelling is final (#309): no link to propose a new time. */
export function CancelledNote({ name, meeting }: { name: string; meeting: Meeting }) {
  return (
    <p className="text-[15px] text-neutral-600">
      {meeting.cancelled_by_you ? "You cancelled" : `${name} cancelled`} the meeting at {timeLabel(meeting.at)}, {dayLabel(meeting.at)}.
    </p>
  );
}

export function MeetingsView({ pid }: { pid: string }) {
  const { intros, error, refresh } = useIntros(pid, true);

  if (error && !intros) return <ErrorBox message={error} onRetry={refresh} />;
  if (!intros) return <Loading label="Loading your meetings…" />;

  const all = intros.filter((i) => i.status === "accepted");
  // Captain's rule (#337): beers are after the professional day and never part of the agenda. They get their own
  // section, "After the event", and stay out of the agenda's clash check and its "Set a time" (the agents book the bar).
  const { work: accepted, beers } = splitBeers(all);
  const scheduled = accepted
    .filter((i): i is Scheduled => !!i.meeting && i.meeting.status !== "cancelled")
    .sort((a, b) => new Date(a.meeting.at).getTime() - new Date(b.meeting.at).getTime());
  // Cancelling is final (#309): a cancelled meeting is shown as cancelled, never sent back to "Set a time".
  const unscheduled = accepted.filter((i) => !i.meeting);
  const cancelled = accepted.filter((i): i is Scheduled => i.meeting?.status === "cancelled");
  const clashes = findClashes(scheduled.map((i) => ({ id: i.id, at: i.meeting.at })));
  const days = new Map<string, Scheduled[]>();
  for (const i of scheduled) days.set(dayLabel(i.meeting.at), [...(days.get(dayLabel(i.meeting.at)) ?? []), i]);

  return (
    <div className="space-y-12">
      <PageTitle title="Meetings">
        <p>When and where you meet the people who said yes. Times are Madrid time.</p>
      </PageTitle>
      {error && <ErrorBox message={error} onRetry={refresh} />}

      {all.length === 0 && (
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
              <ol className="divide-y divide-line rounded-xl border border-ink lg:grid lg:grid-cols-2 lg:gap-4 2xl:grid-cols-3 lg:divide-y-0 lg:border-0 lg:[&>li]:rounded-xl lg:[&>li]:border lg:[&>li]:border-ink">
                {list.map((i) => (
                  <AgendaRow key={i.id} i={i} pid={pid} clash={clashes.has(i.id)} onDone={refresh} />
                ))}
              </ol>
            </div>
          ))}
        </section>
      )}

      {unscheduled.length > 0 && (
        <section className="space-y-2">
          <SectionTitle aside={unscheduled.length}>Set a time</SectionTitle>
          <ul className="divide-y divide-line lg:grid lg:grid-cols-2 lg:gap-x-10 lg:divide-y-0 lg:[&>li]:border-b lg:[&>li]:border-line">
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

      {beers.length > 0 && (
        <section className="space-y-2" aria-label="After the event">
          <SectionTitle aside={beers.length}>
            <span className="inline-flex items-center gap-2">
              <BeerIcon className="h-5 w-5" />
              After the event
            </span>
          </SectionTitle>
          <p className="text-[15px] text-neutral-600">Afterwork: a beer at the bar once the fair is over. Not part of your agenda.</p>
          <ul className="divide-y divide-line lg:grid lg:grid-cols-2 lg:gap-x-10 lg:divide-y-0 lg:[&>li]:border-b lg:[&>li]:border-line">
            {byTime(beers).map((i) => (
              <BeerRow key={i.id} i={i} pid={pid} onDone={refresh} />
            ))}
          </ul>
        </section>
      )}

      {cancelled.length > 0 && (
        <section className="space-y-2" aria-label="Cancelled">
          <SectionTitle aside={cancelled.length}>Cancelled</SectionTitle>
          <ul className="divide-y divide-line lg:grid lg:grid-cols-2 lg:gap-x-10 lg:divide-y-0 lg:[&>li]:border-b lg:[&>li]:border-line">
            {cancelled.map((i) => (
              <li key={i.id} className="flex min-w-0 items-start gap-4 py-4 text-neutral-500">
                <p className="w-14 shrink-0 font-display text-xl font-bold tabular-nums leading-tight line-through">{timeLabel(i.meeting.at)}</p>
                <div className="min-w-0 flex-1">
                  <p className="truncate font-medium leading-tight">{i.other_name}</p>
                  <p className="break-words text-[15px]">{i.meeting.place}</p>
                  <CancelledNote name={i.other_name} meeting={i.meeting} />
                </div>
                <Chip tone="muted">Cancelled</Chip>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}

/** A beer at the bar (#337): marked as a beer, with no stand, prep or route. Either side may still cancel it. */
function BeerRow({ i, pid, onDone }: { i: Intro; pid: string; onDone: () => void }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const m = i.meeting;
  const off = m?.status === "cancelled";

  async function cancel() {
    setBusy(true);
    setError(null);
    try {
      await cancelMeeting(i.id, pid);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not cancel.");
    } finally {
      setBusy(false);
      onDone();
    }
  }

  return (
    <li className={`min-w-0 space-y-3 py-4 ${off ? "text-neutral-500" : ""}`}>
      <div className="flex min-w-0 items-start gap-4">
        <p className={`w-14 shrink-0 font-display text-xl font-bold tabular-nums leading-tight ${off ? "line-through" : ""}`}>{m ? timeLabel(m.at) : "—"}</p>
        <div className="min-w-0 flex-1">
          <p className="truncate font-medium leading-tight">{i.other_name}</p>
          <p className="break-words text-[15px] text-neutral-600">{m?.place || BAR_PLACE}</p>
        </div>
        <Chip tone="muted">
          <BeerIcon className="h-3.5 w-3.5" />
          {off ? "Cancelled" : "Afterwork"}
        </Chip>
      </div>
      {!m && <p className="text-[15px] text-neutral-600">Finding a time at the bar…</p>}
      {m && off && <CancelledNote name={i.other_name} meeting={m} />}
      {m && !off && <CancelMeeting name={i.other_name} cancel={cancel} busy={busy} />}
      {error && <ErrorBox message={error} />}
    </li>
  );
}

function AgendaRow({ i, pid, clash, onDone }: { i: Scheduled; pid: string; clash: boolean; onDone: () => void }) {
  const [editing, setEditing] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const m = i.meeting;
  const mustConfirm = m.status === "proposed" && !m.proposed_by_you;

  async function cancel() {
    setBusy(true);
    setError(null);
    try {
      await cancelMeeting(i.id, pid);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not cancel.");
    } finally {
      setBusy(false);
      onDone();
    }
  }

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
          <p className="flex min-w-0 items-center gap-2 font-medium leading-tight">
            {/* a company: its logo by the agent's name (a routed one shows it in the route note below) */}
            {standNumber(m.place) !== null && !i.routed_from && <AgentFace name={i.other_name} logo={standLogo({ name: i.other_name, is_stand: true })} small />}
            <span className="truncate">{i.other_name}</span>
          </p>
          <p className="text-[15px] text-neutral-600">
            <StandPlace place={m.place} />
          </p>
        </div>
        <Chip tone={m.status === "confirmed" ? "good" : "muted"}>
          {m.status === "confirmed" ? "Confirmed" : m.proposed_by_you ? "Waiting" : "Proposed"}
        </Chip>
      </div>
      {/* full width: on a phone the column between the time and the chip left 3 words a line (iPhone 15 check) */}
      {bareQuestion(i.first_question) && <p className="break-words text-[15px]">{askLabel(i.other_name)}: “{bareQuestion(i.first_question)}”</p>}
      <RouteNote intro={i} />
      {m.by_agents && <p className="text-sm text-neutral-500">Booked by your agents.</p>}
      {clash && <p className="text-[15px] text-red-800">Less than 30 minutes from another meeting. Move one of them.</p>}
      {m.status === "proposed" && m.proposed_by_you && <p className="text-[15px] text-neutral-600">Waiting for {i.other_name} to confirm.</p>}
      <div className="flex flex-wrap items-center gap-x-5 gap-y-2">
        {mustConfirm && (
          <Button onClick={confirm} disabled={busy}>
            {busy ? "Confirming…" : "Confirm"}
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
        <CancelMeeting name={i.other_name} cancel={cancel} busy={busy} />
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
          placeholder="Stand 2, coffee bar…"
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
