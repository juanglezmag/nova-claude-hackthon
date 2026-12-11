"use client";

import Link from "next/link";
import { useCallback } from "react";
import { useLoad } from "@/lib/use-load";
import { getMatches, type MatchResult } from "@/lib/api";
import { nameOf, useAttendees } from "@/lib/use-attendees";
import { Chip, Empty, ErrorBox, Loading } from "@/components/states";

export function ResultsView({ pid }: { pid: string }) {
  const fetchMatches = useCallback(() => getMatches(pid), [pid]);
  const { data: matches, error, retry } = useLoad(fetchMatches, "Could not load your results.");
  const { byId } = useAttendees();

  if (error) return <ErrorBox message={error} onRetry={retry} />;
  if (!matches) return <Loading label="Loading results…" />;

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
          Your agent has not met anyone yet.{" "}
          <Link href={`/run/${pid}`} className="font-medium text-zinc-900 underline underline-offset-2">
            Start a run
          </Link>
        </Empty>
      ) : (
        <>
          <Group title="Matches" items={yes} byId={byId} emptyText="No matches this time. Your agent said no for you." />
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
  emptyText,
}: {
  title: string;
  items: MatchResult[];
  byId: ReturnType<typeof useAttendees>["byId"];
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
            <Link href={`/conversations/${m.conversation_id}`} className="inline-block text-sm font-medium underline underline-offset-2">
              Read the conversation
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
