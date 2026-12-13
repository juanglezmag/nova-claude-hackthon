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
import { useLoad } from "@/lib/use-load";
import { useIntros } from "@/lib/use-intros";
import { nameOf, useAttendees } from "@/lib/use-attendees";
import { standLogo } from "@/lib/partners";
import { askLabel, bareQuestion, bestFitId, shortName, topMatches, valueDots } from "@/lib/brief";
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
  const { byId } = useAttendees();
  const { intros, refresh } = useIntros(pid);
  const [showAll, setShowAll] = useState(false);

  if (error) return <ErrorBox message={error} onRetry={retry} />;
  if (!matches) return <Loading label="Loading results…" shape="cards" />;
  // Intro actions wait for the intro list, so a match never offers a request that already exists.
  const intro = intros ? { pid, list: intros, refresh } : undefined;

  // #288: every match stays a match (no cap in the server); the brief leads with the three best, the rest one tap away.
  const { shown, total } = topMatches(matches, TOP, showAll);
  const no = matches.filter((m) => !m.is_match);
  const best = bestFitId(shown);

  if (matches.length === 0)
    return (
      <div className="space-y-8">
        <PageTitle title="Who to meet" />
        <Empty title="No results yet">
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
            ? `${total} worth meeting`
            : "No one worth meeting this time"
        }
      >
        <p>
          Your brief from {matches.length} agent{" "}
          {matches.length === 1 ? "conversation" : "conversations"}: who to
          find, why, and the first thing to ask.
        </p>
      </PageTitle>

      <section className="space-y-4">
        <SectionTitle aside={total || undefined}>
          Worth meeting
        </SectionTitle>
        {total === 0 ? (
          <Empty>
            Your agent said no for you this time. That protects your time at the
            event.
          </Empty>
        ) : (
          <ul id="worth-meeting" className="stagger grid gap-4 lg:grid-cols-2 2xl:grid-cols-3">
            {shown.map((m) => (
              <MatchCard
                key={m.conversation_id}
                m={m}
                byId={byId}
                intro={intro}
                best={m.conversation_id === best}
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
            Conversations that would have gone nowhere. You do not have to have
            them.
          </p>
          <ul className="divide-y divide-line lg:grid lg:grid-cols-2 lg:gap-x-10 lg:divide-y-0 lg:[&>li]:border-b lg:[&>li]:border-line">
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
        Want a fresh look? <TextLink href={`/run/${pid}?new=1`}>Run again</TextLink>
      </p>
    </div>
  );
}


/** Five dots for a 0..5 value: cobalt for "yes", the rest quiet. One accessible phrase: "Good for you: 4 out of 5".
 * No number from the judge: no meter, never an empty one that reads as a bad match. */
function ValueMeter({ label, value }: { label: string; value: number }) {
  const n = valueDots(value);
  if (n === null) return null;
  return (
    <div className="flex items-center gap-2">
      <span aria-hidden className="text-[13px] font-medium text-neutral-500">{label}</span>
      <span aria-hidden className="flex gap-1">
        {[0, 1, 2, 3, 4].map((i) => (
          <span key={i} className={`h-2.5 w-2.5 rounded-full ${i < n ? "bg-cobalt" : "bg-ink/35"}`} />
        ))}
      </span>
      <span className="sr-only">{`${label}: ${n} out of 5`}</span>
    </div>
  );
}

function MatchCard({
  m,
  byId,
  intro,
  best = false,
}: {
  m: MatchResult;
  byId: ById;
  intro?: IntroContext;
  best?: boolean;
}) {
  const name = nameOf(byId, m.b_id);
  const headline = byId[m.b_id]?.headline;
  return (
    <li className={`rounded-xl border bg-white ${best ? "border-cobalt ring-1 ring-cobalt" : "border-ink/20"}`}>
      {best && (
        <p className="rounded-t-[11px] bg-cobalt px-5 py-1.5 text-[13px] font-medium tracking-wide text-white">
          Best fit
        </p>
      )}
      {/* Who, then the brief: the question to ask leads, the reasons follow, the score is a quiet number. */}
      <div className="flex items-start gap-3 px-5 pt-5">
        <AgentFace name={name} logo={standLogo(byId[m.b_id])} lit />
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
            <p className="font-display text-[18px] font-semibold leading-snug tracking-tight text-balance sm:text-[21px]">
              “{bareQuestion(m.verdict.first_question)}”
            </p>
          </div>
        )}

        {/* Both sides gain: the judge's value for you and for them, so a match reads as mutual, not one-way. */}
        {(valueDots(m.verdict.value_for_a) !== null || valueDots(m.verdict.value_for_b) !== null) && (
        <div className="flex flex-wrap gap-x-6 gap-y-2">
          <ValueMeter label="Good for you" value={m.verdict.value_for_a} />
          <ValueMeter label={`Good for ${shortName(name)}`} value={m.verdict.value_for_b} />
        </div>
        )}

        {m.verdict.reasons.length > 0 && (
          <div className="space-y-1.5">
            <Label>Why you fit</Label>
            <ul className="space-y-1.5 text-[17px] leading-snug sm:text-base">
              {m.verdict.reasons.map((r, i) => (
                <li key={i} className={i > 0 ? "hidden sm:list-item" : undefined}>{r}</li>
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

  if (existing && bookedMeeting(existing)) return <MeetingBooked intro={existing} pid={ctx.pid} name={name} />;
  if (existing?.status === "accepted")
    return (
      <div className="enter flex w-full flex-wrap items-center justify-between gap-x-5 gap-y-3">
        <p className="flex items-center gap-2 font-medium text-cobalt">
          <span aria-hidden className="h-2 w-2 rounded-full bg-cobalt" />
          You both said yes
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
