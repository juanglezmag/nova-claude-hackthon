"use client";

import Link from "next/link";
import { useState } from "react";
import { acceptIntro, declineIntro, type Intro } from "@/lib/api";
import { useIntros } from "@/lib/use-intros";
import { Chip, Empty, ErrorBox, Loading } from "@/components/states";

export function IntrosView({ pid }: { pid: string }) {
  const { intros, error, refresh } = useIntros(pid);

  if (!intros && error) return <ErrorBox message={error} onRetry={refresh} />;
  if (!intros) return <Loading label="Loading requests…" />;

  const received = intros.filter((i) => i.direction === "received" && i.status === "requested");
  const accepted = intros.filter((i) => i.status === "accepted");
  const sent = intros.filter((i) => i.direction === "sent" && i.status === "requested");
  const declined = intros.filter((i) => i.status === "declined");

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div className="space-y-1">
        <h1 className="text-2xl font-semibold tracking-tight">Requests</h1>
        <p className="text-sm text-zinc-600">An introduction happens only when both of you say yes.</p>
      </div>
      {error && <ErrorBox message={`Could not refresh: ${error}`} />}

      {intros.length === 0 ? (
        <Empty>
          No requests yet. Ask for an intro from{" "}
          <Link href={`/results/${pid}`} className="font-medium text-zinc-900 underline underline-offset-2">
            your matches
          </Link>
          .
        </Empty>
      ) : (
        <>
          {received.length > 0 && (
            <Section title="Asked to meet you">
              {received.map((i) => (
                <ReceivedCard key={i.id} intro={i} pid={pid} onDone={refresh} />
              ))}
            </Section>
          )}
          {accepted.length > 0 && (
            <Section title="Introductions">
              {accepted.map((i) => (
                <li key={i.id} className="space-y-2 rounded-md border border-emerald-200 bg-white p-4">
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0">
                      <p className="font-medium">{i.other_name}</p>
                      {i.headline && <p className="text-sm text-zinc-600">{i.headline}</p>}
                    </div>
                    <Chip tone="good">You both said yes</Chip>
                  </div>
                  {i.first_question && (
                    <div>
                      <p className="text-xs font-semibold uppercase tracking-wide text-zinc-500">First question to ask</p>
                      <p className="mt-1 text-sm">{i.first_question}</p>
                    </div>
                  )}
                  {i.match_id && (
                    <Link href={`/conversations/${i.match_id}`} className="inline-block text-sm font-medium underline underline-offset-2">
                      Read the conversation
                    </Link>
                  )}
                </li>
              ))}
            </Section>
          )}
          {sent.length > 0 && (
            <Section title="Waiting for an answer">
              {sent.map((i) => (
                <li key={i.id} className="flex items-center justify-between gap-3 rounded-md border border-zinc-200 bg-white px-4 py-3">
                  <p className="font-medium">{i.other_name}</p>
                  <Chip tone="busy">Pending</Chip>
                </li>
              ))}
            </Section>
          )}
          {declined.length > 0 && (
            <Section title="Not this time">
              {declined.map((i) => (
                <li key={i.id} className="flex items-center justify-between gap-3 rounded-md border border-zinc-200 bg-white px-4 py-3">
                  <p className="text-zinc-600">{i.other_name}</p>
                  <Chip tone="bad">{i.direction === "sent" ? "Declined" : "You declined"}</Chip>
                </li>
              ))}
            </Section>
          )}
        </>
      )}
    </div>
  );
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="space-y-3">
      <h2 className="text-sm font-semibold uppercase tracking-wide text-zinc-500">{title}</h2>
      <ul className="space-y-3">{children}</ul>
    </section>
  );
}

function ReceivedCard({ intro, pid, onDone }: { intro: Intro; pid: string; onDone: () => void }) {
  const [busy, setBusy] = useState<"accept" | "decline" | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function answer(kind: "accept" | "decline") {
    setBusy(kind);
    setError(null);
    try {
      await (kind === "accept" ? acceptIntro : declineIntro)(intro.id, pid);
      onDone(); // stays busy: the refreshed list moves this card out
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not answer the request.");
      setBusy(null);
      onDone();
    }
  }

  return (
    <li className="space-y-3 rounded-md border border-zinc-200 bg-white p-4">
      <p>
        <span className="font-medium">{intro.other_name}</span> would like an introduction.
      </p>
      {error && <ErrorBox message={error} />}
      <div className="flex gap-3">
        <button
          onClick={() => answer("accept")}
          disabled={busy !== null}
          className="flex-1 rounded-md bg-zinc-900 px-4 py-2 text-sm font-medium text-white hover:bg-zinc-700 disabled:opacity-60 sm:flex-none"
        >
          {busy === "accept" ? "Accepting…" : "Accept"}
        </button>
        <button
          onClick={() => answer("decline")}
          disabled={busy !== null}
          className="flex-1 rounded-md border border-zinc-300 bg-white px-4 py-2 text-sm font-medium hover:bg-zinc-50 disabled:opacity-60 sm:flex-none"
        >
          {busy === "decline" ? "Declining…" : "Decline"}
        </button>
      </div>
    </li>
  );
}
