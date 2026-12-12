"use client";

import { useCallback, useState } from "react";
import { getCard, type AgentCard } from "@/lib/api";
import { useLoad } from "@/lib/use-load";
import { ErrorBox, Loading } from "@/components/states";
import { Avatar, ButtonLink, TextLink } from "@/components/ui";
import { IntroRecorder } from "@/components/intro-recorder";

/** After sign-up: one job on screen, the interview. The agent so far sits beside it; skipping is a quiet link. */
export function ReadyView({ pid, name }: { pid: string; name: string }) {
  const fetchCard = useCallback(() => getCard(pid), [pid]);
  const { data, error, retry } = useLoad(fetchCard, "Could not load your agent.");
  const [card, setCard] = useState<AgentCard | null>(null);
  const [busy, setBusy] = useState(false);

  if (error) return <ErrorBox message={error} onRetry={retry} />;
  if (!data) return <Loading label="Loading your agent…" />;
  const shown = card ?? data;

  return (
    <div>
      <section className="-mt-8 mx-[calc(50%-50vw)] bg-mint sm:-mt-10">
        <div className="mx-auto grid max-w-5xl items-center gap-10 px-4 py-12 sm:px-6 sm:py-16 lg:grid-cols-[minmax(0,1fr)_22rem]">
          <div>
            <p className="text-[15px] font-medium">Your agent is set up</p>
            <h1 className="mt-3 max-w-[15ch] font-display text-[40px] font-bold leading-[1.02] tracking-tight text-balance sm:text-[56px]">
              Now tell it what your CV can&rsquo;t.
            </h1>
            <p className="mt-5 max-w-[44ch] text-lg leading-snug">
              Two minutes, by voice or text. It learns what you want, what you&rsquo;re best at and what to say no to.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-x-6 gap-y-3">
              <ButtonLink href={`/interview/${pid}`}>Start the interview</ButtonLink>
              {busy ? (
                <span className="text-[15px] text-neutral-700">Finish your intro first</span>
              ) : (
                <TextLink href={`/run/${pid}`}>Skip and send my agent now</TextLink>
              )}
            </div>
          </div>
          <Badge name={name} card={shown} />
        </div>
      </section>

      <details className="group mx-auto mt-10 max-w-2xl rounded-xl border border-ink/15 bg-white">
        <summary className="flex min-h-14 cursor-pointer list-none items-center justify-between gap-4 px-5 font-medium">
          Rather talk freely? Record a one-minute intro
          <span aria-hidden className="text-neutral-500 transition-transform group-open:rotate-45">+</span>
        </summary>
        <div className="border-t border-line px-5 py-5">
          <IntroRecorder pid={pid} onCard={setCard} onBusy={setBusy} />
        </div>
      </details>
    </div>
  );
}

/** The agent so far, shaped like an event badge. */
function Badge({ name, card }: { name: string; card: AgentCard }) {
  return (
    <article className="overflow-hidden rounded-2xl border border-ink bg-white shadow-[6px_6px_0_0_#0a0a0a]">
      <div className="flex items-center justify-between border-b border-ink px-5 py-3">
        <p className="text-sm font-medium">Your agent so far</p>
        <span aria-hidden className="h-2 w-10 rounded-full border border-ink" />
      </div>
      <div className="space-y-4 px-5 py-5">
        <div className="flex items-center gap-3">
          <Avatar name={name || "You"} you />
          <div className="min-w-0">
            <p className="truncate font-display text-lg font-bold leading-tight">{name || "You"}</p>
            <p className="text-sm text-neutral-500">Represented by an agent</p>
          </div>
        </div>
        <Tags title="Looking for" items={card.wants} />
        <Tags title="Offers" items={card.offers} />
      </div>
    </article>
  );
}

function Tags({ title, items }: { title: string; items: string[] }) {
  if (!items.length) return null;
  return (
    <div className="space-y-1.5">
      <p className="text-sm font-medium text-neutral-500">{title}</p>
      <ul className="flex flex-wrap gap-1.5">
        {items.slice(0, 6).map((t) => (
          <li key={t} className="rounded-full border border-ink/20 px-2.5 py-1 text-sm">
            {t}
          </li>
        ))}
      </ul>
    </div>
  );
}
