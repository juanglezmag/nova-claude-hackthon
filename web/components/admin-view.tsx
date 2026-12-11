"use client";

import { useState } from "react";
import { getAttendees, getConversation, getMatches, type Attendee, type Conversation, type MatchResult } from "@/lib/api";
import { useLoad } from "@/lib/use-load";
import { Chip, Empty, ErrorBox, Loading } from "@/components/states";
import { Avatar, Button, PageTitle, SectionTitle } from "@/components/ui";

interface Overview {
  people: Record<string, Attendee>;
  results: MatchResult[];
  ran: number;
  failed: number; // profiles whose results could not be loaded
}

const PARALLEL = 6;

/** Runs `fn` over `items` with at most `n` calls in flight; a failure becomes null. */
async function mapLimited<T, R>(items: T[], n: number, fn: (t: T) => Promise<R>): Promise<(R | null)[]> {
  const out: (R | null)[] = new Array(items.length).fill(null);
  let next = 0;
  const worker = async () => {
    while (next < items.length) {
      const i = next++;
      out[i] = await fn(items[i]).catch(() => null);
    }
  };
  await Promise.all(Array.from({ length: Math.min(n, items.length) }, worker));
  return out;
}

/**
 * Every finished agent conversation, built from the attendee list and each person's latest results.
 * A run that failed before its decision does not appear here.
 */
async function loadOverview(): Promise<Overview> {
  const list = await getAttendees();
  const perPerson = await mapLimited(list, PARALLEL, (a) => getMatches(a.id));
  const results = perPerson.flatMap((r) => r ?? []);
  results.sort((x, y) => Number(y.is_match) - Number(x.is_match) || y.score - x.score);
  return {
    people: Object.fromEntries(list.map((a) => [a.id, a])),
    results,
    ran: perPerson.filter((r) => r && r.length > 0).length,
    failed: perPerson.filter((r) => r === null).length,
  };
}

export function AdminView() {
  // loadOverview is module-level, so it is already stable for useLoad.
  const { data, error, loading, retry } = useLoad(loadOverview, "Could not load the event overview.");

  return (
    <div className="space-y-10">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <PageTitle title="Organiser view">
          <p>Every finished agent conversation at the event, with its transcript and the decision.</p>
        </PageTitle>
        <Button variant="secondary" onClick={retry} disabled={loading}>
          {loading ? "Refreshing…" : "Refresh"}
        </Button>
      </div>
      <p className="rounded-lg border border-ink/15 px-4 py-3 text-[15px] text-neutral-600">
        Organiser sign-in is not built yet: for now anyone with this link can open this page. Do not share it outside the organising team.
      </p>

      {error && <ErrorBox message={error} onRetry={retry} />}
      {data && data.failed > 0 && (
        <ErrorBox message={`Could not load the results of ${data.failed} of ${Object.keys(data.people).length} people. The figures below leave them out.`} onRetry={retry} />
      )}
      {!data && !error && <Loading label="Loading conversations…" />}
      {data && <Body data={data} />}
    </div>
  );
}

function Body({ data }: { data: Overview }) {
  const name = (id: string) => data.people[id]?.name || id;
  const matches = data.results.filter((r) => r.is_match).length;
  const figures = [
    { label: "Attendees", value: Object.keys(data.people).length },
    { label: "Ran their agent", value: data.ran },
    { label: "Conversations", value: data.results.length },
    { label: "Matches", value: matches },
  ];
  return (
    <>
      <dl className="grid grid-cols-2 gap-px overflow-hidden rounded-xl border border-ink bg-ink sm:grid-cols-4">
        {figures.map((f, i) => (
          <div key={f.label} className={`px-4 py-4 ${i === figures.length - 1 ? "bg-mint" : "bg-white"}`}>
            <dt className="text-sm text-neutral-600">{f.label}</dt>
            <dd className="font-display text-3xl font-bold tabular-nums">{f.value}</dd>
          </div>
        ))}
      </dl>

      <section className="space-y-2">
        <SectionTitle aside={data.results.length}>Conversations</SectionTitle>
        {data.results.length === 0 ? (
          <Empty title="No conversations yet">They appear here as soon as an attendee sends their agent.</Empty>
        ) : (
          <ul className="divide-y divide-line">
            {data.results.map((r) => (
              <Row key={r.conversation_id} r={r} a={name(r.a_id)} b={name(r.b_id)} />
            ))}
          </ul>
        )}
      </section>
    </>
  );
}

function Row({ r, a, b }: { r: MatchResult; a: string; b: string }) {
  const [open, setOpen] = useState(false);
  const [conv, setConv] = useState<Conversation | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function toggle() {
    const next = !open;
    setOpen(next);
    if (next && !conv) {
      setError(null);
      try {
        setConv(await getConversation(r.conversation_id));
      } catch (e) {
        setError(e instanceof Error ? e.message : "Could not load the transcript.");
      }
    }
  }

  return (
    <li className="min-w-0 py-4">
      <div className="flex min-w-0 flex-wrap items-center gap-x-4 gap-y-2">
        <div className="flex shrink-0 -space-x-2">
          <Avatar name={a} />
          <Avatar name={b} lit={r.is_match} />
        </div>
        <div className="min-w-0 flex-1">
          <p className="truncate font-medium">
            {a} and {b}
          </p>
          <p className="truncate text-sm text-neutral-600">{r.verdict.reasons[0] ?? "No reason given."}</p>
        </div>
        <Chip tone={r.is_match ? "good" : "muted"}>{r.is_match ? "Match" : "No match"}</Chip>
        <span className="w-8 text-right font-display text-xl font-bold tabular-nums">
          {r.score}
          <span className="sr-only"> out of 100</span>
        </span>
      </div>
      <button
        onClick={toggle}
        aria-expanded={open}
        className="mt-1 inline-flex min-h-11 items-center text-sm font-medium underline decoration-ink/30 underline-offset-4 hover:decoration-ink"
      >
        {open ? "Hide transcript" : "Show transcript"}
      </button>
      {open && (
        <div className="mt-2 rounded-lg bg-neutral-50 px-4 py-3">
          {error && <ErrorBox message={error} />}
          {!conv && !error && <p className="text-[15px] text-neutral-500">Loading…</p>}
          {conv && (
            <ol className="space-y-3 text-[15px] leading-relaxed">
              {conv.turns.map((t, i) => (
                <li key={i}>
                  <p className="text-[13px] font-medium text-neutral-600">{t.speaker === conv.a_id ? `${a}'s agent` : `${b}'s agent`}</p>
                  <p className="whitespace-pre-wrap break-words">{t.text}</p>
                </li>
              ))}
              {conv.turns.length === 0 && <li className="text-neutral-500">No messages.</li>}
            </ol>
          )}
        </div>
      )}
    </li>
  );
}
