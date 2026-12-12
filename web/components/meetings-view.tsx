"use client";

import { useState } from "react";
import { confirmMeeting, proposeMeeting, type Intro } from "@/lib/api";
import { useIntros } from "@/lib/use-intros";
import { Chip, Empty, ErrorBox, Loading } from "@/components/states";
import { Avatar, Button, PageTitle, SectionTitle, TextLink } from "@/components/ui";

const TZ = "Europe/Madrid"; // the event's city: everyone in the room reads the same clock
const CLASH_MS = 30 * 60 * 1000; // two meetings closer than this cannot both happen
const MEETING_MIN = 20; // length used for the calendar file

type Scheduled = Intro & { meeting: NonNullable<Intro["meeting"]> };

function dayLabel(iso: string) {
  return new Date(iso).toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long", timeZone: TZ });
}

function timeLabel(iso: string) {
  return new Date(iso).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", timeZone: TZ });
}

/** Value for <input type="datetime-local">: the next half hour, in this device's clock. */
function nextHalfHour(): string {
  const d = new Date(Date.now() + 30 * 60 * 1000);
  d.setMinutes(d.getMinutes() < 30 ? 30 : 60, 0, 0);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

/** A calendar file for one meeting, so it lands in the phone's own calendar. */
function downloadIcs(i: Scheduled) {
  const stamp = (d: Date) => d.toISOString().replace(/[-:]/g, "").replace(/\.\d{3}/, "");
  const esc = (s: string) => s.replace(/[\\,;]/g, (c) => `\\${c}`).replace(/\n/g, " ");
  const start = new Date(i.meeting.at);
  const end = new Date(start.getTime() + MEETING_MIN * 60 * 1000);
  const ics = [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//Agent networking//EN",
    "BEGIN:VEVENT",
    `UID:${i.id}@agent-networking`,
    `DTSTAMP:${stamp(new Date())}`,
    `DTSTART:${stamp(start)}`,
    `DTEND:${stamp(end)}`,
    `SUMMARY:${esc(`Meet ${i.other_name}`)}`,
    `LOCATION:${esc(i.meeting.place)}`,
    i.first_question ? `DESCRIPTION:${esc(`Ask first: ${i.first_question}`)}` : "",
    "END:VEVENT",
    "END:VCALENDAR",
  ]
    .filter(Boolean)
    .join("\r\n");
  const url = URL.createObjectURL(new Blob([ics], { type: "text/calendar" }));
  const a = document.createElement("a");
  a.href = url;
  a.download = `meet-${i.other_name.toLowerCase().replace(/[^a-z0-9]+/g, "-")}.ics`;
  a.click();
  URL.revokeObjectURL(url);
}

export function MeetingsView({ pid }: { pid: string }) {
  const { intros, error, refresh } = useIntros(pid);

  if (error && !intros) return <ErrorBox message={error} onRetry={refresh} />;
  if (!intros) return <Loading label="Loading your meetings…" />;

  const accepted = intros.filter((i) => i.status === "accepted");
  const scheduled = accepted
    .filter((i): i is Scheduled => !!i.meeting)
    .sort((a, b) => a.meeting.at.localeCompare(b.meeting.at));
  const unscheduled = accepted.filter((i) => !i.meeting);
  const clashes = new Set<string>();
  scheduled.forEach((a, n) => {
    const b = scheduled[n + 1];
    if (b && new Date(b.meeting.at).getTime() - new Date(a.meeting.at).getTime() < CLASH_MS) {
      clashes.add(a.id);
      clashes.add(b.id);
    }
  });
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
                <ProposeForm intro={i} pid={pid} onDone={refresh} />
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
      await confirmMeeting(i.id, pid);
      onDone();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not confirm.");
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
          {i.first_question && <p className="mt-1 break-words text-[15px]">Ask first: “{i.first_question}”</p>}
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
          {editing ? "Keep this time" : mustConfirm ? "Suggest another time" : "Change"}
        </button>
        {m.status === "confirmed" && (
          <button
            onClick={() => downloadIcs(i)}
            className="inline-flex min-h-11 items-center text-[15px] underline decoration-ink/30 underline-offset-4 hover:decoration-ink"
          >
            Add to calendar
          </button>
        )}
      </div>
      {editing && (
        <ProposeForm
          intro={i}
          pid={pid}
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

function ProposeForm({ intro, pid, onDone }: { intro: Intro; pid: string; onDone: () => void }) {
  const [at, setAt] = useState(nextHalfHour);
  const [place, setPlace] = useState(intro.meeting?.place ?? "");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const id = `meet-${intro.id}`;

  async function send(e: React.FormEvent) {
    e.preventDefault();
    if (busy) return;
    const when = new Date(at);
    if (!at || isNaN(when.getTime())) return setError("Pick a day and a time.");
    if (!place.trim()) return setError("Say where: a stand, a table, the coffee bar.");
    setBusy(true);
    setError(null);
    try {
      await proposeMeeting(intro.id, pid, when.toISOString(), place.trim());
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
        When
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
        {busy ? "Sending…" : intro.meeting ? "Send new time" : "Propose"}
      </Button>
      {error && (
        <div className="sm:col-span-3">
          <ErrorBox message={error} />
        </div>
      )}
    </form>
  );
}
