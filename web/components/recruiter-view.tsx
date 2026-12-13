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
  recruiterSignIn,
  recruiterSignOut,
  useRecruiterSession,
  type RecruiterInbox,
  type FreedSlot,
  type RecruiterRequest,
  type RecruiterSession,
} from "@/lib/recruiter";
import { dayLabel, timeLabel } from "@/lib/meetings";
import { CancelMeeting, CancelledNote, ProposeForm } from "@/components/meetings-view";
import { EmailBanner, RecruiterLogin } from "@/components/recruiter-login";
import { DemoStand } from "@/components/recruiter-demo-view";
import { Announce, BriefShell, CandidateRow, StatRow, TabBar, useBrief, type TabId } from "@/components/stand-board";
import { Chip, Empty, ErrorBox, Loading } from "@/components/states";
import { Avatar, Button, PageTitle } from "@/components/ui";
import { GOOD_FIT } from "@/lib/recruiter-demo";
import { setDemo, useDemo } from "@/lib/recruiter-demo-store";
import { parseRecruiterLink } from "@/lib/recruiter-link";

const POLL_MS = 5000;

/** Opened from a sign-in link (lib/recruiter-link.ts): signs in with its code, in place of any earlier sign-in here. */
function useSignInLink() {
  const [opening, setOpening] = useState(false);
  const [failed, setFailed] = useState<string | null>(null);
  useEffect(() => {
    const open = async () => {
      const link = parseRecruiterLink(window.location.hash);
      if (!link) return;
      history.replaceState(null, "", window.location.pathname + window.location.search); // the code must not stay in the address bar
      setOpening(true);
      setFailed(null);
      try {
        await recruiterSignIn(link.code, link.name);
        setDemo(null); // a demo stand left open in this tab must not cover the real one
      } catch (e) {
        setFailed(e instanceof Error ? e.message : "Could not sign in with this link.");
      } finally {
        setOpening(false);
      }
    };
    open();
    window.addEventListener("hashchange", open); // the link pasted in a tab that is already here
    return () => window.removeEventListener("hashchange", open);
  }, []);
  return { opening, failed };
}

export function RecruiterView() {
  const session = useRecruiterSession();
  const demo = useDemo(); // a typed-name demo stand: local only, never the real session
  const [ended, setEnded] = useState(false);
  const link = useSignInLink();
  if (link.opening) return <Loading label="Opening your stand…" shape="cards" />;
  if (demo) return <DemoStand state={demo} />;
  if (session === undefined || demo === undefined) return <Loading label="Loading your stand…" shape="cards" />;
  if (!session)
    return (
      <div className="space-y-8">
        <PageTitle title="Your stand">
          <p>See the candidates who asked to meet your company, and answer them.</p>
        </PageTitle>
        {link.failed && <ErrorBox message={`This link did not work: ${link.failed}`} />}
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
  const [tab, setTab] = useState<TabId>("shortlist");
  const [now, setNow] = useState(() => Date.now());
  const [note, setNote] = useState("");
  const brief = useBrief();
  const refresh = useCallback(() => setTick((n) => n + 1), []);

  useEffect(() => {
    let live = true;
    const load = () =>
      getRecruiterInbox(token).then(
        (d) => {
          if (!live) return;
          setData(d);
          setNow(Date.now());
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
  const standOf = (r: RecruiterRequest) => (several ? team(r.stand_name) : "");

  // Only what the inbox returns. The shortlist is everyone not declined, best first; the waitlist is the ones
  // still waiting for an answer (the server's own waitlist offers are not visible to the company).
  const shortlist = list.filter((r) => r.status !== "declined").sort((a, b) => b.score - a.score);
  const scheduled = [...toConfirm, ...accepted].filter((r) => r.meeting && r.meeting.status !== "cancelled").sort((a, b) => Date.parse(a.meeting!.at) - Date.parse(b.meeting!.at));
  const nextId = scheduled.find((r) => r.meeting!.status === "confirmed" && Date.parse(r.meeting!.at) >= now)?.id;
  const freed = (data.freed_slots ?? []).filter((f) => !shown || f.stand_id === shown).sort((a, b) => Date.parse(a.at) - Date.parse(b.at));
  const open = brief.openId ? list.find((r) => r.id === brief.openId) : undefined;

  const openBrief: typeof brief.open = (...args) => {
    setNote(""); // the last answer was about someone else
    brief.open(...args);
  };

  const chip = (r: RecruiterRequest) =>
    r.can_answer ? <Chip>Needs your answer</Chip> : unconfirmed(r) ? <Chip>To confirm</Chip> : r.meeting?.status === "cancelled" ? <Chip tone="muted">Cancelled</Chip> : r.status === "accepted" ? <Chip tone="good">Accepted</Chip> : r.status === "declined" ? <Chip tone="muted">Declined</Chip> : <Chip tone="muted">Requested</Chip>;
  const row = (r: RecruiterRequest, extra?: React.ReactNode) => (
    <CandidateRow key={r.id} id={r.id} name={r.name} headline={r.headline} score={r.score} sub={standOf(r) ? `For ${standOf(r)}` : undefined} right={extra ?? chip(r)} lit={r.status === "accepted" && r.meeting?.status !== "cancelled"} onOpen={openBrief} />
  );

  return (
    <div className="space-y-8">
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

      {data.stands.length > 0 && (
        <StatRow
          items={[
            { label: "Candidates talked to", value: data.candidates_talked },
            { label: `Good fits (${GOOD_FIT}+)`, value: list.filter((r) => r.score >= GOOD_FIT).length },
            { label: "Meetings", value: scheduled.length },
            { label: "Waiting for you", value: waiting.length },
          ]}
        />
      )}
      <Announce text={note} />

      {list.length === 0 && data.stands.length > 0 && (
        <Empty title="Nobody yet">This page updates by itself. Candidates appear here when they match or ask to meet you.</Empty>
      )}

      {list.length > 0 && open && (
        <BriefShell title={open.name} onBack={brief.close}>
          {open.can_answer ? (
            <ul>
              <WaitingCard r={open} token={token} stand={standOf(open)} onDone={refresh} onAnswered={(k) => setNote(k === "accept" ? `${open.name} accepted.` : `${open.name} moved to Not this time.`)} />
            </ul>
          ) : open.status === "accepted" ? (
            <ul>
              <AcceptedCard r={open} token={token} stand={standOf(open)} onDone={refresh} />
            </ul>
          ) : (
            <div className="space-y-4 rounded-xl border border-ink/20 p-5">
              <Head r={open} stand={standOf(open)} />
              <Why r={open} />
              <p className="text-sm text-neutral-600">{open.answered_by ? `Declined by ${open.answered_by}` : open.status === "declined" ? "Declined" : "Waiting for an answer from your company."}</p>
            </div>
          )}
        </BriefShell>
      )}

      {list.length > 0 && !open && (
        <div className="space-y-5">
          <TabBar
            value={tab}
            onChange={setTab}
            tabs={[
              { id: "shortlist", label: "Shortlist", count: shortlist.length },
              { id: "waitlist", label: "Waitlist", count: waiting.length },
              { id: "schedule", label: "Schedule", count: scheduled.length },
              { id: "declined", label: "Not this time", count: declined.length },
            ]}
          />
          {tab === "shortlist" && (
            <section aria-label="Shortlist" className="space-y-3">
              <p className="text-[15px] text-neutral-600">Everyone who matched or asked to meet you, best fit first.</p>
              {shortlist.length === 0 ? <Empty>Nobody on the shortlist.</Empty> : <ul className="grid gap-2 lg:grid-cols-2 lg:gap-3 2xl:grid-cols-3">{shortlist.map((r) => row(r))}</ul>}
            </section>
          )}
          {tab === "waitlist" && (
            <section aria-label="Waitlist" className="space-y-3">
              <p className="text-[15px] text-neutral-600">Candidates still waiting for your answer, best fit first.</p>
              {waiting.length === 0 ? <Empty>Nobody is waiting for an answer.</Empty> : <ul className="grid gap-2 lg:grid-cols-2 lg:gap-3 2xl:grid-cols-3">{waiting.map((r) => row(r))}</ul>}
              {freed.length > 0 && (
                <div className="space-y-2 pt-4">
                  <h3 className="font-semibold">Freed slots</h3>
                  <p className="text-[15px] text-neutral-600">When a candidate cancels, the slot is offered to the next one who fits.</p>
                  <ul className="divide-y divide-line">
                    {freed.map((f) => (
                      <li key={`${f.stand_id}-${f.at}-${f.place}`} className="flex flex-wrap items-center gap-x-4 gap-y-1 py-3 text-[15px]">
                        <span className="font-semibold tabular-nums">{timeLabel(f.at)}</span>
                        <span className="min-w-0 flex-1 break-words text-neutral-600">{f.place}</span>
                        <Chip tone={f.status === "taken" ? "good" : "muted"}>{FREED[f.status] ?? f.status}</Chip>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </section>
          )}
          {tab === "schedule" && (
            <section aria-label="Schedule" className="space-y-3">
              {scheduled.length === 0 ? (
                <Empty>No meetings yet. Accept someone and agree a time.</Empty>
              ) : (
                <ul className="grid gap-2 lg:grid-cols-2 lg:gap-3 2xl:grid-cols-3">
                  {scheduled.map((r) =>
                    row(
                      r,
                      <span className="flex flex-col items-end gap-1">
                        <span className="font-display text-lg font-bold tabular-nums">{timeLabel(r.meeting!.at)}</span>
                        {r.id === nextId ? <Chip tone="good">Next</Chip> : unconfirmed(r) ? <Chip>To confirm</Chip> : r.meeting!.status === "proposed" ? <Chip tone="muted">Not confirmed yet</Chip> : null}
                      </span>,
                    ),
                  )}
                </ul>
              )}
              {accepted.some((r) => !r.meeting) && <p className="text-sm text-neutral-600">Accepted with no time yet: open them in the Shortlist to propose one.</p>}
            </section>
          )}
          {tab === "declined" && (
            <section aria-label="Not this time" className="space-y-3">
              {declined.length === 0 ? (
                <Empty>Nobody declined.</Empty>
              ) : (
                <ul className="grid gap-2 lg:grid-cols-2 lg:gap-3 2xl:grid-cols-3">
                  {declined.map((r) =>
                    row(r, <span className="text-sm text-neutral-500">{r.answered_by ? `Declined by ${r.answered_by}` : "Declined"}</span>),
                  )}
                </ul>
              )}
            </section>
          )}
        </div>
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

/** The question the agents suggested to open the meeting, and who would ask it. */
function FirstQuestion({ r }: { r: RecruiterRequest }) {
  if (!r.first_question) return null;
  return (
    <div className="space-y-1">
      <p className="text-sm font-medium text-neutral-500">{r.first_question_by === "you" ? "A first question to ask" : "They may ask you"}</p>
      <p className="break-words text-[15px] font-medium leading-snug">{r.first_question}</p>
    </div>
  );
}

const FREED: Record<FreedSlot["status"], string> = { waiting: "Offered", taken: "Taken", expired: "Nobody took it" };

function WaitingCard({ r, token, stand, onDone, onAnswered }: { r: RecruiterRequest; token: string; stand: string; onDone: () => void; onAnswered?: (k: "accept" | "decline") => void }) {
  const [busy, setBusy] = useState<"accept" | "decline" | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function answer(kind: "accept" | "decline") {
    setBusy(kind);
    setError(null);
    try {
      await answerRequest(token, r.id, kind); // stays busy: the refreshed list moves this card
      onAnswered?.(kind);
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
      <FirstQuestion r={r} />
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
      {r.meeting?.status !== "cancelled" && <FirstQuestion r={r} />}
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
