"use client";

import Link from "next/link";
import { useCallback, useState } from "react";
import {
  getMatches,
  getProfileStatus,
  getRun,
  requestIntro,
  type Intro,
  type MatchResult,
} from "@/lib/api";
import { StandRequest } from "@/components/stand-request";
import { runFacts } from "@/lib/run-carousel";
import { SHOW_CONVERSATIONS } from "@/lib/features";
import { useLoad } from "@/lib/use-load";
import { useIntros } from "@/lib/use-intros";
import { nameOf, useAttendees } from "@/lib/use-attendees";
import { standLogo } from "@/lib/partners";
import { askLabel, bareQuestion, topMatches } from "@/lib/brief";
import { Empty, ErrorBox, Loading } from "@/components/states";
import { MeetingBooked, bookedMeeting } from "@/components/meeting-booked";
import { AgentFace } from "@/components/company-agent";
import {
  Button,
  PageTitle,
  ButtonLink,
  Label,
  SectionTitle,
  TextLink,
} from "@/components/ui";

type ById = ReturnType<typeof useAttendees>["byId"];

/** The brief leads with this many matches, best score first (#288). */
const TOP = 3;

export function ResultsView({ pid }: { pid: string }) {
  const fetchMatches = useCallback(() => getMatches(pid), [pid]);
  const {
    data: matches,
    error,
    retry,
  } = useLoad(fetchMatches, "Could not load your results.");
  const { byId } = useAttendees(pid);
  const loadRun = useCallback(async () => {
    const { runId } = await getProfileStatus(pid);
    return runId ? getRun(runId) : null;
  }, [pid]);
  const { data: run, error: runError, loading: checkingRun } = useLoad(loadRun, "Could not verify the last run.");
  const older = run && (run.status !== "done" || (run.errors > 0 && !run.conversations));
  const { intros, refresh, error: introError } = useIntros(pid);
  const [showAll, setShowAll] = useState(false);

  if (error) return <ErrorBox message={error} onRetry={retry} />;
  if (!matches) return <Loading label="Loading results…" shape="cards" />;
  // Intro actions wait for the intro list, so a match never offers a request that already exists.
  const intro = intros && !older && !checkingRun ? { pid, list: intros, refresh } : undefined;

  // #288: every match stays a match (no cap in the server); the brief leads with the three best, the rest one tap away.
  const { shown, total } = topMatches(matches, TOP, showAll);
  const no = matches.filter((m) => !m.is_match);

  if (matches.length === 0)
    return (
      <div className="space-y-8">
        <PageTitle title="Who to meet" />
        <Empty title={older && run?.status !== "running" ? "The latest run failed" : "No results yet"}>
          If your agent is still meeting people, wait for it to finish.{" "}
          <TextLink href={`/run/${pid}?new=1`}>Start a new run</TextLink>
        </Empty>
      </div>
    );

  return (
    <div className="space-y-12">
      <PageTitle
        title={
          total
            ? `${total} ${total === 1 ? "recommendation" : "recommendations"}`
            : "No one worth meeting this time"
        }
      >
        <p>
          Who to find, why you fit and what to ask first. Meetings need your request and the other side’s confirmation.
        </p>
        {older ? (
          <p role="status" className="mt-3 text-base font-medium text-amber-900">
            {run.status === "running" ? "Another run is in progress." : "The latest run failed."} Showing earlier results.{" "}
            <TextLink href={`/run/${pid}`}>See run</TextLink>
          </p>
        ) : run ? (
          <p className="mt-2 text-sm tabular-nums text-neutral-600">
            {run.errors > 0 && "Partial results · "}{runFacts(run)}
          </p>
        ) : runError || run === null ? (
          <p className="mt-2 text-sm text-neutral-600">Saved results · Run details unavailable</p>
        ) : null}
      </PageTitle>
      {introError && <ErrorBox message={introError} onRetry={refresh} />}

      <section className="space-y-4">
        <SectionTitle aside={total || undefined}>
          Worth meeting
        </SectionTitle>
        {total === 0 ? (
          <Empty>
            None of the completed conversations met your criteria.
          </Empty>
        ) : (
          <ul id="worth-meeting" className="stagger space-y-4">
            {shown.map((m) => (
              <MatchCard
                key={m.conversation_id}
                m={m}
                byId={byId}
                intro={intro}
              />
            ))}
          </ul>
        )}
        {total > TOP && (
          <button
            type="button"
            onClick={() => setShowAll((v) => !v)}
            aria-expanded={showAll}
            aria-controls="worth-meeting"
            className="inline-flex min-h-11 items-center text-[15px] font-medium underline decoration-ink/30 underline-offset-4 hover:decoration-ink"
          >
            {showAll ? "Show fewer" : `See ${total - TOP} more worth meeting`}
          </button>
        )}
      </section>

      {no.length > 0 && (
        <section className="space-y-2">
          <SectionTitle aside={no.length}>
            Your agent said no for you
          </SectionTitle>
          <p className="text-[15px] text-neutral-600">
            These conversations did not meet your criteria. Read the reasons below.
          </p>
          <ul className="divide-y divide-line">
            {no.map((m) => (
              <li
                key={m.conversation_id}
                className="flex items-start gap-3 py-3.5"
              >
                <AgentFace name={nameOf(byId, m.b_id)} logo={standLogo(byId[m.b_id])} />
                <div className="min-w-0 flex-1">
                  <p className="font-medium leading-tight">
                    {nameOf(byId, m.b_id)}
                  </p>
                  <p className="text-base text-neutral-600 sm:text-[15px]">
                    {m.verdict.reasons[0] ?? "No reason given."}
                  </p>
                  {SHOW_CONVERSATIONS && (
                    <Link
                      href={`/conversations/${m.conversation_id}`}
                      className="inline-flex min-h-11 items-center text-sm text-neutral-600 underline decoration-ink/20 underline-offset-4 hover:text-ink"
                    >
                      Read the conversation
                    </Link>
                  )}
                </div>
                <span className="shrink-0 pt-0.5 text-sm tabular-nums text-neutral-500">
                  {m.score}
                  <span className="sr-only"> out of 100</span>
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}


      <p className="text-[15px] text-neutral-600">
        {run && <><TextLink href={`/run/${pid}`}>Run details and Nova suggestions</TextLink>{" · "}</>}
        <TextLink href={`/run/${pid}?new=1`}>Run again</TextLink>
      </p>
    </div>
  );
}


function MatchCard({
  m,
  byId,
  intro,
}: {
  m: MatchResult;
  byId: ById;
  intro?: IntroContext;
}) {
  const name = nameOf(byId, m.b_id);
  const headline = byId[m.b_id]?.headline;
  return (
    <li className="rounded-xl border border-ink/20 bg-white">
      {/* Who, then the brief: the question to ask leads, the reasons follow, the score is a quiet number. */}
      <div className="flex items-start gap-3 px-5 pt-5">
        <AgentFace name={name} logo={standLogo(byId[m.b_id])} you />
        <div className="min-w-0 flex-1">
          {/* Wrap rather than cut: on a phone the name and role are how you find the person in the room. */}
          <p className="break-words font-display text-xl font-semibold leading-tight tracking-tight">
            {name}
          </p>
          {headline && (
            <p className="mt-0.5 line-clamp-2 text-[15px] leading-snug text-neutral-600">
              {headline}
            </p>
          )}
        </div>
        <p className="shrink-0 text-right leading-none">
          <span className="font-display text-2xl font-semibold tabular-nums tracking-tight">{m.score}</span>
          <span className="mt-1 block text-[13px] text-neutral-500" aria-hidden>
            of 100
          </span>
          <span className="sr-only"> out of 100</span>
        </p>
      </div>
      <div className="space-y-5 px-5 pb-5 pt-5">
        {bareQuestion(m.verdict.first_question) && (
          <div className="space-y-1.5 border-l-2 border-ink pl-4">
            <Label>{askLabel(name)}</Label>
            <p className="font-display text-[21px] font-semibold leading-snug tracking-tight text-balance">
              “{bareQuestion(m.verdict.first_question)}”
            </p>
          </div>
        )}

        {m.verdict.reasons.length > 0 && (
          <div className="space-y-1.5">
            <Label>Why you fit</Label>
            <ul className="space-y-1.5 text-[17px] leading-snug sm:text-base">
              {m.verdict.reasons.map((r, i) => (
                <li key={i}>{r}</li>
              ))}
            </ul>
          </div>
        )}

        <div className="flex flex-wrap items-center gap-x-5 gap-y-3 border-t border-line pt-4">
          {intro && byId[m.b_id] && (
            byId[m.b_id].is_stand || byId[m.b_id].source === "live"
              ? <IntroAction match={m} name={name} stand={!!byId[m.b_id].is_stand} ctx={intro} />
              : <p className="text-[15px] text-neutral-600">Demo profile · No meeting requests</p>
          )}
          {SHOW_CONVERSATIONS && (
            <TextLink href={`/conversations/${m.conversation_id}`}>
              Read the conversation
            </TextLink>
          )}
        </div>
      </div>
    </li>
  );
}

interface IntroContext {
  pid: string;
  list: Intro[];
  refresh: () => void;
}

function IntroAction({
  match,
  name,
  ctx,
  stand,
}: {
  stand: boolean;
  match: MatchResult;
  name: string;
  ctx: IntroContext;
}) {
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const existing = ctx.list.find(
    (i) => (!stand || !i.simulated) && (i.match_id === match.conversation_id || i.other_id === match.b_id || i.routed_from === match.b_id),
  );
  const requests = <TextLink href={`/intros/${ctx.pid}`}>Requests</TextLink>;

  async function ask() {
    setBusy(true);
    setError(null);
    try {
      await requestIntro(match.conversation_id, ctx.pid);
      setSent(true); // shown until the refreshed list has it
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not send the request.");
    } finally {
      setBusy(false);
      ctx.refresh();
    }
  }

  if (existing?.simulated) return <p className="text-[15px] text-neutral-600">Demo only · No meeting was confirmed.</p>;
  if (stand && (!existing || existing.meeting?.status === "cancelled"))
    return <StandRequest standId={match.b_id} pid={ctx.pid} refresh={ctx.refresh} expanded />;
  if (existing && bookedMeeting(existing)) return <MeetingBooked intro={existing} pid={ctx.pid} name={name} />;
  if (existing?.status === "accepted")
    return (
      <div className="enter flex w-full flex-wrap items-center justify-between gap-x-5 gap-y-3">
        <p className="flex items-center gap-2 font-medium text-cobalt">
          <span aria-hidden className="h-2 w-2 rounded-full bg-cobalt" />
          Introduction accepted
        </p>
        <ButtonLink href={`/intros/${ctx.pid}`} className="w-full sm:w-auto">
          See the introduction
        </ButtonLink>
      </div>
    );
  if (existing?.status === "declined")
    return <p className="text-[15px] text-neutral-500">Not this time.</p>;
  if (existing?.direction === "sent" || (sent && !existing))
    return (
      <p className="enter text-[15px] text-neutral-600">
        <span className="font-medium text-ink">Request sent.</span> Waiting for {name} to answer.
      </p>
    );
  if (existing?.direction === "received")
    return (
      <p className="text-[15px]">
        <span className="font-medium">{name} asked to meet you.</span> Answer in{" "}
        {requests}.
      </p>
    );

  return (
    <div className="w-full space-y-3 sm:w-auto">
      <Button onClick={ask} disabled={busy} className="w-full sm:w-auto">
        {busy ? "Sending…" : `Ask ${name} for an intro`}
      </Button>
      {error && <ErrorBox message={error} />}
    </div>
  );
}
