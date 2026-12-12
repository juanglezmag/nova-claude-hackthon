"use client";

import { useCallback, useEffect, useState } from "react";
import {
  answerRequest,
  cancelRecruiterMeeting,
  confirmRecruiterMeeting,
  forgetRecruiter,
  getRecruiterInbox,
  isSignedOut,
  proposeRecruiterMeeting,
  recruiterSignOut,
  useRecruiterSession,
  type RecruiterInbox,
  type RecruiterRequest,
  type RecruiterSession,
} from "@/lib/recruiter";
import { dayLabel, timeLabel } from "@/lib/meetings";
import { CancelMeeting, CancelledNote, ProposeForm } from "@/components/meetings-view";
import { EmailBanner, RecruiterLogin } from "@/components/recruiter-login";
import { Chip, Empty, ErrorBox, Loading } from "@/components/states";
import { Avatar, Button, PageTitle, SectionTitle } from "@/components/ui";

const POLL_MS = 5000;

export function RecruiterView() {
  const session = useRecruiterSession();
  const [ended, setEnded] = useState(false);
  if (session === undefined) return <Loading label="Loading your stand…" shape="cards" />;
  if (!session)
    return (
      <div className="space-y-8">
        <PageTitle title="Your stand">
          <p>See the candidates who asked to meet your company, and answer them.</p>
        </PageTitle>
        <RecruiterLogin message={ended ? "Your sign-in ended. The code may have changed: ask the organiser for the current one." : undefined} />
      </div>
    );
  return <Inbox key={session.token} session={session} onLeave={setEnded} />;
}

/** "Karumi · Hiring" reads as "Hiring" where the company is already in the title. */
function team(name: string): string {
  return name.split(" · ").slice(1).join(" · ") || name;
}

/** The agents booked it and nobody at the company has said yes yet. */
function unconfirmed(r: RecruiterRequest): boolean {
  const m = r.meeting;
  return r.status === "accepted" && !!m && !!m.by_agents && m.status === "proposed" && !m.proposed_by_you;
}

/** `onLeave(true)`: the server ended the sign-in; `onLeave(false)`: the person signed out. */
function Inbox({ session, onLeave }: { session: RecruiterSession; onLeave: (ended: boolean) => void }) {
  const { token } = session;
  const [data, setData] = useState<RecruiterInbox | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tick, setTick] = useState(0);
  const [stand, setStand] = useState<string | null>(null);
  const refresh = useCallback(() => setTick((n) => n + 1), []);

  useEffect(() => {
    let live = true;
    const load = () =>
      getRecruiterInbox(token).then(
        (d) => {
          if (!live) return;
          setData(d);
          setError(null);
        },
        (e) => {
          if (!live) return;
          if (isSignedOut(e)) {
            onLeave(true);
            forgetRecruiter(token);
          } else setError(e instanceof Error ? e.message : "Could not load the requests.");
        },
      );
    load();
    const id = setInterval(load, POLL_MS);
    return () => {
      live = false;
      clearInterval(id);
    };
  }, [token, tick, onLeave]);

  if (!data && error) return <ErrorBox message={error} onRetry={refresh} />;
  if (!data) return <Loading label="Loading your stand…" shape="cards" />;

  const shown = stand && data.stands.some((s) => s.id === stand) ? stand : null;
  const list = data.requests.filter((r) => !shown || r.stand_id === shown);
  const waiting = list.filter((r) => r.can_answer).sort((a, b) => b.score - a.score);
  const accepted = list
    .filter((r) => r.status === "accepted" && !unconfirmed(r))
    .sort((a, b) => (a.meeting ? Date.parse(a.meeting.at) : Infinity) - (b.meeting ? Date.parse(b.meeting.at) : Infinity) || 0);
  const toConfirm = list.filter(unconfirmed).sort((a, b) => Date.parse(a.meeting!.at) - Date.parse(b.meeting!.at));
  const declined = list.filter((r) => r.status === "declined");
  const several = data.stands.length > 1;

  return (
    <div className="mx-auto max-w-2xl space-y-10">
      <div className="space-y-4">
        <PageTitle title={data.company}>
          <p>
            Your agents talked to {data.candidates_talked} {data.candidates_talked === 1 ? "candidate" : "candidates"} at {data.event.name}. These are the ones
            who matched or asked to meet you.
          </p>
        </PageTitle>
        <p className="flex flex-wrap items-center gap-x-4 text-[15px] text-neutral-600">
          <span>Signed in as {data.name}</span>
          <button
            onClick={() => {
              onLeave(false);
              recruiterSignOut(token);
            }}
            className="inline-flex min-h-11 items-center underline decoration-ink/30 underline-offset-4 hover:decoration-ink"
          >
            Sign out
          </button>
        </p>
        {several && (
          <div role="group" aria-label="Stand" className="flex flex-wrap gap-2">
            {[{ id: null, name: "All" }, ...data.stands].map((s) => (
              <button
                key={s.id ?? "all"}
                aria-pressed={shown === s.id}
                onClick={() => setStand(s.id)}
                className={`min-h-11 rounded-lg border px-3.5 text-[15px] font-medium transition-colors duration-150 ${shown === s.id ? "border-ink bg-ink text-white" : "border-ink/20 bg-white text-ink hover:border-ink/50"}`}
              >
                {s.id ? team(s.name) : s.name}
              </button>
            ))}
          </div>
        )}
      </div>
      {error && <ErrorBox message={`Could not refresh: ${error}`} />}
      {data.email_status === "pending" && <EmailBanner token={token} onDone={refresh} />}
      {data.stands.length === 0 && <ErrorBox message="Your company has no stand at this event any more. Ask the organiser." />}

      {list.length === 0 && data.stands.length > 0 && (
        <Empty title="Nobody yet">This page updates by itself. Candidates appear here when they match or ask to meet you.</Empty>
      )}

      {waiting.length > 0 && (
        <section className="space-y-4">
          <SectionTitle aside={waiting.length}>Asked to meet you</SectionTitle>
          <ul className="space-y-3">
            {waiting.map((r) => (
              <WaitingCard key={r.id} r={r} token={token} stand={several ? team(r.stand_name) : ""} onDone={refresh} />
            ))}
          </ul>
        </section>
      )}

      {toConfirm.length > 0 && (
        <section className="space-y-4">
          <SectionTitle aside={toConfirm.length}>To confirm</SectionTitle>
          <ul className="space-y-3">
            {toConfirm.map((r) => (
              <AcceptedCard key={r.id} r={r} token={token} stand={several ? team(r.stand_name) : ""} onDone={refresh} />
            ))}
          </ul>
        </section>
      )}

      {accepted.length > 0 && (
        <section className="space-y-4">
          <SectionTitle aside={accepted.length}>Your meetings</SectionTitle>
          <ul className="space-y-3">
            {accepted.map((r) => (
              <AcceptedCard key={r.id} r={r} token={token} stand={several ? team(r.stand_name) : ""} onDone={refresh} />
            ))}
          </ul>
        </section>
      )}

      {declined.length > 0 && (
        <section className="space-y-2">
          <SectionTitle aside={declined.length}>Not this time</SectionTitle>
          <ul className="divide-y divide-line">
            {declined.map((r) => (
              <li key={r.id} className="flex items-center gap-3 py-3 text-neutral-500">
                <Avatar name={r.name} />
                <p className="min-w-0 flex-1 truncate">{r.name}</p>
                <span className="shrink-0 text-sm">{r.answered_by ? `Declined by ${r.answered_by}` : "Declined"}</span>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}

function Head({ r, stand, lit = false }: { r: RecruiterRequest; stand: string; lit?: boolean }) {
  return (
    <div className="flex items-start gap-3">
      <Avatar name={r.name} lit={lit} />
      <div className="min-w-0 flex-1">
        <p className="break-words font-display text-lg font-semibold leading-tight">{r.name}</p>
        {r.headline && <p className="break-words text-[15px] leading-snug text-neutral-600">{r.headline}</p>}
        {stand && <p className="mt-1 text-sm text-neutral-500">For {stand}</p>}
      </div>
      {r.score > 0 && ( // 0: they asked for a meeting without a match
        <p className="shrink-0 text-right">
          <span className="font-display text-xl font-semibold tabular-nums">{r.score}</span>
          <span className="text-sm text-neutral-500">/100</span>
        </p>
      )}
    </div>
  );
}

function Why({ r }: { r: RecruiterRequest }) {
  if (r.why.length === 0) return null;
  return (
    <div className="space-y-1">
      <p className="text-sm font-medium text-neutral-500">Why you should meet</p>
      <ul className="list-disc space-y-1 pl-5 text-[15px] leading-snug">
        {r.why.map((w, n) => (
          <li key={n}>{w}</li>
        ))}
      </ul>
    </div>
  );
}

function WaitingCard({ r, token, stand, onDone }: { r: RecruiterRequest; token: string; stand: string; onDone: () => void }) {
  const [busy, setBusy] = useState<"accept" | "decline" | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function answer(kind: "accept" | "decline") {
    setBusy(kind);
    setError(null);
    try {
      await answerRequest(token, r.id, kind); // stays busy: the refreshed list moves this card
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not answer the request.");
      setBusy(null);
    }
    onDone(); // also after an error: a teammate may have answered first
  }

  return (
    <li className="space-y-4 rounded-xl border border-ink/20 p-5">
      <Head r={r} stand={stand} />
      <Why r={r} />
      {error && <ErrorBox message={error} />}
      <div className="flex gap-3">
        <Button onClick={() => answer("accept")} disabled={busy !== null} className="flex-1 sm:flex-none">
          {busy === "accept" ? "Accepting…" : "Accept"}
        </Button>
        <Button variant="secondary" onClick={() => answer("decline")} disabled={busy !== null} className="flex-1 sm:flex-none">
          {busy === "decline" ? "Declining…" : "Decline"}
        </Button>
      </div>
    </li>
  );
}

function AcceptedCard({ r, token, stand, onDone }: { r: RecruiterRequest; token: string; stand: string; onDone: () => void }) {
  const [editing, setEditing] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const m = r.meeting;
  const mustConfirm = !!m && m.status === "proposed" && !m.proposed_by_you;

  const cancelled = m?.status === "cancelled";

  async function act(call: () => Promise<unknown>) {
    setBusy(true);
    setError(null);
    try {
      await call();
    } catch (e) {
      setError(e instanceof Error ? e.message : "That did not work. Try again.");
    } finally {
      setBusy(false);
      onDone();
    }
  }

  return (
    <li className="space-y-4 rounded-xl border border-cobalt p-5">
      <Head r={r} stand={stand} lit />
      {r.answered_by && <p className="text-sm text-neutral-600">Accepted by {r.answered_by}</p>}
      {unconfirmed(r) && <Why r={r} />}
      {(r.shared?.length ?? 0) > 0 && (
        <div className="space-y-1">
          <p className="text-sm font-medium text-neutral-500">They shared with you</p>
          <ul className="space-y-1 text-[15px] leading-snug">
            {r.shared!.map((s) => (
              <li key={s.id}>{s.text}</li>
            ))}
          </ul>
        </div>
      )}
      {m && (
        <div className="flex items-start gap-4 border-t border-line pt-4">
          <p className="shrink-0 font-display text-xl font-bold leading-tight tabular-nums">{timeLabel(m.at)}</p>
          <div className="min-w-0 flex-1">
            <p className="break-words font-medium leading-tight">{m.place}</p>
            <p className="text-sm text-neutral-600">{dayLabel(m.at)}</p>
          </div>
          {cancelled ? <Chip tone="muted">Cancelled</Chip> : <Chip tone={m.status === "confirmed" ? "good" : "muted"}>{m.status === "confirmed" ? "Confirmed" : m.proposed_by_you ? "Waiting" : "Proposed"}</Chip>}
        </div>
      )}
      {m && (
        <div className="flex flex-wrap items-center gap-x-5 gap-y-2">
          {mustConfirm && (
            <Button onClick={() => act(() => confirmRecruiterMeeting(token, r.id, m.at))} disabled={busy}>
              {busy ? "Confirming…" : "Confirm this time"}
            </Button>
          )}
          {!cancelled && (
            <button
              onClick={() => setEditing((v) => !v)}
              aria-expanded={editing}
              className="inline-flex min-h-11 items-center text-[15px] underline decoration-ink/30 underline-offset-4 hover:decoration-ink"
            >
              {editing ? "Close" : mustConfirm ? "Suggest another time" : "Change"}
            </button>
          )}
          {!cancelled && (
            <CancelMeeting
              name={r.name}
              cancel={() => {
                setEditing(false);
                return act(() => cancelRecruiterMeeting(token, r.id));
              }}
              busy={busy}
            />
          )}
        </div>
      )}
      {m && cancelled && <CancelledNote name={r.name} meeting={m} />}
      {(!m || (editing && !cancelled)) && (
        <ProposeForm
          id={r.id}
          meeting={m}
          propose={(at, place) => proposeRecruiterMeeting(token, r.id, at, place)}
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
