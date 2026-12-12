"use client";

import Link from "next/link";
import { useCallback, useState } from "react";
import {
  getMatches,
  requestIntro,
  type Intro,
  type MatchResult,
} from "@/lib/api";
import { SHOW_CONVERSATIONS } from "@/lib/features";
import { forgetRun } from "@/lib/last-run";
import { useLoad } from "@/lib/use-load";
import { useIntros } from "@/lib/use-intros";
import { nameOf, useAttendees } from "@/lib/use-attendees";
import { Chip, Empty, ErrorBox, Loading } from "@/components/states";
import {
  Avatar,
  Button,
  PageTitle,
  SectionTitle,
  TextLink,
} from "@/components/ui";

type ById = ReturnType<typeof useAttendees>["byId"];

export function ResultsView({ pid }: { pid: string }) {
  const fetchMatches = useCallback(() => getMatches(pid), [pid]);
  const {
    data: matches,
    error,
    retry,
  } = useLoad(fetchMatches, "Could not load your results.");
  const { byId } = useAttendees();
  const { intros, refresh } = useIntros(pid);

  if (error) return <ErrorBox message={error} onRetry={retry} />;
  if (!matches) return <Loading label="Loading results…" />;
  // Intro actions wait for the intro list, so a match never offers a request that already exists.
  const intro = intros ? { pid, list: intros, refresh } : undefined;

  const yes = matches.filter((m) => m.is_match);
  const no = matches.filter((m) => !m.is_match);

  if (matches.length === 0)
    return (
      <div className="space-y-8">
        <PageTitle title="Who to meet" />
        <Empty title="No results yet">
          If your agent is still meeting people, wait for it to finish.{" "}
          <TextLink href={`/run/${pid}`}>Start a new run</TextLink>
        </Empty>
      </div>
    );

  return (
    <div className="space-y-12">
      <PageTitle
        title={
          yes.length
            ? `${yes.length} ${yes.length === 1 ? "person" : "people"} worth meeting`
            : "No one worth meeting this time"
        }
      >
        <p>
          {yes.length
            ? `Your brief from ${matches.length} agent ${matches.length === 1 ? "conversation" : "conversations"}: who to find, why, and the first thing to ask.`
            : "Here's who your agent talked to and why it wasn't a fit."}
        </p>
      </PageTitle>

      <section className="space-y-4">
        <SectionTitle aside={yes.length || undefined}>
          Worth meeting
        </SectionTitle>
        {yes.length === 0 ? (
          <Empty>
            Your agent said no for you this time. That protects your time at the
            event.
          </Empty>
        ) : (
          <ul className="space-y-4">
            {yes.map((m) => (
              <MatchCard
                key={m.conversation_id}
                m={m}
                byId={byId}
                intro={intro}
              />
            ))}
          </ul>
        )}
      </section>

      {no.length > 0 && (
        <section className="space-y-2">
          <SectionTitle aside={no.length}>
            Your agent said no for you
          </SectionTitle>
          <p className="text-[15px] text-neutral-600">
            Conversations that would have gone nowhere. You do not have to have
            them.
          </p>
          <ul className="divide-y divide-line">
            {no.map((m) => (
              <li
                key={m.conversation_id}
                className="flex items-start gap-3 py-3.5"
              >
                <Avatar name={nameOf(byId, m.b_id)} />
                <div className="min-w-0 flex-1">
                  <p className="font-medium leading-tight">
                    {nameOf(byId, m.b_id)}
                  </p>
                  <p className="text-base text-neutral-600 sm:text-[15px]">
                    {m.verdict.reasons[0] ?? "The agents found no clear fit in this conversation."}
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

      <EmailBrief />

      <p className="text-[15px] text-neutral-600">
        Want a fresh look?{" "}
        <Link
          href={`/run/${pid}`}
          onClick={() => forgetRun(pid)}
          className="font-medium underline decoration-ink/30 underline-offset-4 hover:decoration-ink"
        >
          Run again
        </Link>
      </p>
    </div>
  );
}

/** Placeholder: emailing the brief needs the backend from issue #55. */
function EmailBrief() {
  return (
    <section
      aria-labelledby="email-brief"
      className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-dashed border-ink/25 px-5 py-4"
    >
      <div className="min-w-0">
        <p id="email-brief" className="font-medium">
          Get this brief by email
        </p>
        <p className="text-[15px] text-neutral-600">
          Your matches and first questions, ready to open at the event.
        </p>
      </div>
      <div className="flex items-center gap-3">
        <Chip tone="muted">Coming soon</Chip>
        <Button variant="secondary" disabled aria-describedby="email-brief">
          Email me this brief
        </Button>
      </div>
    </section>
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
    <li className="overflow-hidden rounded-xl border border-line">
      {/* The person sits in the colour field; the score is a detail, the reason and the question are the brief. */}
      <div className="flex items-center gap-3 border-b border-line bg-wash px-5 py-4">
        <Avatar name={name} you />
        <div className="min-w-0 flex-1">
          {/* Wrap rather than cut: on a phone the name and role are how you find the person in the room. */}
          <p className="break-words font-display text-xl font-semibold leading-tight">
            {name}
          </p>
          {headline && (
            <p className="line-clamp-2 text-[15px] leading-snug text-ink/70 sm:text-sm">
              {headline}
            </p>
          )}
        </div>
        <span className="shrink-0 self-start pt-1 text-sm tabular-nums text-ink/70">
          {m.score}
          <span className="text-ink/60" aria-hidden>
            /100
          </span>
          <span className="sr-only"> out of 100</span>
        </span>
      </div>
      <div className="space-y-5 px-5 py-5">
        {m.verdict.first_question && (
          <div className="space-y-1">
            <p className="text-sm font-medium text-neutral-500">Ask first</p>
            <p className="font-display text-[22px] font-semibold leading-snug text-balance">
              “{m.verdict.first_question}”
            </p>
          </div>
        )}

        {m.verdict.reasons.length > 0 && (
          <div className="space-y-1">
            <p className="text-sm font-medium text-neutral-500">Why</p>
            <ul className="list-disc space-y-1.5 pl-5 text-[17px] leading-snug marker:text-ink/40 sm:text-[15px]">
              {m.verdict.reasons.map((r, i) => (
                <li key={i}>{r}</li>
              ))}
            </ul>
          </div>
        )}


        <div className="flex flex-wrap items-center gap-x-5 gap-y-3 border-t border-line pt-4">
          {intro && <IntroAction match={m} name={name} ctx={intro} />}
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
}: {
  match: MatchResult;
  name: string;
  ctx: IntroContext;
}) {
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const existing = ctx.list.find(
    (i) => i.match_id === match.conversation_id || i.other_id === match.b_id,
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

  if (existing?.status === "accepted")
    return (
      <p className="text-[15px]">
        <span className="font-medium">You both said yes.</span> See the
        introduction in {requests}.
      </p>
    );
  if (existing?.status === "declined")
    return <p className="text-[15px] text-neutral-500">Not this time.</p>;
  if (existing?.direction === "sent" || (sent && !existing))
    return (
      <p className="text-[15px] text-neutral-600">
        Request sent. Waiting for {name} to answer.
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
