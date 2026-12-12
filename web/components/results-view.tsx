"use client";

import Link from "next/link";
import { useCallback, useState } from "react";
import { useLoad } from "@/lib/use-load";
import { useIntros } from "@/lib/use-intros";
import { getMatches, requestIntro, type Intro, type MatchResult } from "@/lib/api";
import { nameOf, useAttendees } from "@/lib/use-attendees";
import { Chip, Empty, ErrorBox, Loading } from "@/components/states";

export function ResultsView({ pid }: { pid: string }) {
  const fetchMatches = useCallback(() => getMatches(pid), [pid]);
  const { data: matches, error, retry } = useLoad(fetchMatches, "Could not load your results.");
  const { byId } = useAttendees();
  const { intros, refresh } = useIntros(pid);

  if (error) return <ErrorBox message={error} onRetry={retry} />;
  if (!matches) return <Loading label="Loading results…" />;
  // Intro actions wait for the intro list, so a match never offers a request that already exists.
  const intro = intros ? { pid, list: intros, refresh } : undefined;

  const yes = matches.filter((m) => m.is_match);
  const no = matches.filter((m) => !m.is_match);

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div className="space-y-1">
        <h1 className="text-2xl font-semibold tracking-tight">Who to meet</h1>
        <p className="text-sm text-zinc-600">
          {matches.length === 0
            ? "No results yet."
            : `${yes.length} ${yes.length === 1 ? "match" : "matches"} from ${matches.length} conversations.`}
        </p>
      </div>

      {matches.length === 0 ? (
        <Empty>
          No results yet. If your agent is still meeting people, wait for it to finish.{" "}
          <Link href={`/run/${pid}`} className="font-medium text-zinc-900 underline underline-offset-2">
            Start a new run
          </Link>
        </Empty>
      ) : (
        <>
          <Group title="Matches" items={yes} byId={byId} intro={intro} emptyText="No matches this time. Your agent said no for you." />
          {no.length > 0 && <Group title="Not a match" items={no} byId={byId} />}
          <Link href={`/run/${pid}`} className="inline-block text-sm font-medium underline underline-offset-2">
            Run again
          </Link>
        </>
      )}
    </div>
  );
}

function Group({
  title,
  items,
  byId,
  intro,
  emptyText,
}: {
  title: string;
  items: MatchResult[];
  byId: ReturnType<typeof useAttendees>["byId"];
  intro?: IntroContext;
  emptyText?: string;
}) {
  return (
    <section className="space-y-3">
      <h2 className="text-sm font-semibold uppercase tracking-wide text-zinc-500">{title}</h2>
      {items.length === 0 && emptyText && <Empty>{emptyText}</Empty>}
      <ul className="space-y-3">
        {items.map((m) => (
          <li key={m.conversation_id} className="space-y-3 rounded-md border border-zinc-200 bg-white p-4">
            <div className="flex items-start justify-between gap-3">
              <div className="min-w-0">
                <p className="font-medium">{nameOf(byId, m.b_id)}</p>
                <p className="text-sm text-zinc-600">{byId[m.b_id]?.headline}</p>
              </div>
              <div className="flex shrink-0 items-center gap-2">
                <Chip tone={m.is_match ? "good" : "bad"}>{m.is_match ? "Match" : "No match"}</Chip>
                <span className="text-sm font-semibold tabular-nums" aria-label={`Score ${m.score} out of 100`}>
                  {m.score}
                </span>
              </div>
            </div>
            {m.verdict.reasons.length > 0 && (
              <div>
                <p className="text-xs font-semibold uppercase tracking-wide text-zinc-500">Why</p>
                <ul className="mt-1 list-disc pl-5 text-sm">
                  {m.verdict.reasons.map((r, i) => (
                    <li key={i}>{r}</li>
                  ))}
                </ul>
              </div>
            )}
            {m.verdict.dealbreaker_hit && <p className="text-sm text-red-700">A dealbreaker came up in the conversation.</p>}
            {m.verdict.first_question && (
              <div>
                <p className="text-xs font-semibold uppercase tracking-wide text-zinc-500">First question to ask</p>
                <p className="mt-1 text-sm">{m.verdict.first_question}</p>
              </div>
            )}
            {intro && m.is_match && <IntroAction match={m} name={nameOf(byId, m.b_id)} ctx={intro} />}
            <Link href={`/conversations/${m.conversation_id}`} className="inline-block text-sm font-medium underline underline-offset-2">
              Read the conversation
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}

interface IntroContext {
  pid: string;
  list: Intro[];
  refresh: () => void;
}

function IntroAction({ match, name, ctx }: { match: MatchResult; name: string; ctx: IntroContext }) {
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const existing = ctx.list.find((i) => i.match_id === match.conversation_id || i.other_id === match.b_id);
  const requestsLink = (
    <Link href={`/intros/${ctx.pid}`} className="font-medium underline underline-offset-2">
      Requests
    </Link>
  );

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
      <p className="text-sm text-emerald-800">
        You both said yes. See the introduction in {requestsLink}.
      </p>
    );
  if (existing?.status === "declined") return <p className="text-sm text-zinc-600">Not this time.</p>;
  if (existing?.direction === "sent" || (sent && !existing)) return <p className="text-sm text-zinc-600">Request sent. Waiting for {name} to answer.</p>;
  if (existing?.direction === "received")
    return (
      <p className="text-sm">
        {name} asked to meet you. Answer in {requestsLink}.
      </p>
    );

  return (
    <div className="space-y-2">
      <button
        onClick={ask}
        disabled={busy}
        className="w-full rounded-md bg-zinc-900 px-4 py-2 text-sm font-medium text-white hover:bg-zinc-700 disabled:opacity-60 sm:w-auto"
      >
        {busy ? "Sending…" : `Ask ${name} for an intro`}
      </button>
      {error && <ErrorBox message={error} />}
    </div>
  );
}
