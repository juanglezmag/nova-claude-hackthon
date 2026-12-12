"use client";

import { useCallback, useState } from "react";
import { getCard, type AgentCard } from "@/lib/api";
import { useLoad } from "@/lib/use-load";
import { ErrorBox, Loading } from "@/components/states";
import { Avatar, ButtonLink, TextLink } from "@/components/ui";
import { IntroRecorder } from "@/components/intro-recorder";

/** After sign-up, preview the public profile and choose whether to add an interview. */
export function ReadyView({ pid, name }: { pid: string; name: string }) {
  const fetchCard = useCallback(() => getCard(pid), [pid]);
  const { data, error, retry } = useLoad(fetchCard, "Could not load your agent.");
  const [card, setCard] = useState<AgentCard | null>(null);
  const [busy, setBusy] = useState(false);

  if (error) return <ErrorBox message={error} onRetry={retry} />;
  if (!data) return <Loading label="Loading your agent…" shape="hero" />;
  const shown = card ?? data;

  return (
    <div>
      <section className="hero -mt-8 mx-[calc(50%-50vw)] sm:-mt-10">
        <div className="mx-auto grid max-w-5xl items-center gap-10 px-4 py-12 sm:px-6 sm:py-16 lg:grid-cols-[minmax(0,1fr)_22rem]">
          <div>
            <p className="text-sm font-medium text-white/70">Your agent is ready</p>
            <h1 className="mt-4 max-w-[15ch] font-display text-[40px] font-semibold leading-none tracking-[-0.04em] text-balance sm:text-[60px]">
              Review your profile.
            </h1>
            <p className="mt-6 max-w-[44ch] text-lg leading-snug text-white/80">
              Send your agent now or add an optional five-minute interview in Spanish or English to set your priorities.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-x-6 gap-y-3">
              {busy ? (
                <span className="text-[15px] text-white/70">Finish your intro first</span>
              ) : (
                <>
                  <ButtonLink href={`/run/${pid}`} className="w-full sm:w-auto">Send my agent now</ButtonLink>
                  <TextLink href={`/interview/${pid}`}>Start the interview</TextLink>
                </>
              )}
            </div>
          </div>
          <Badge name={name} card={shown} />
        </div>
      </section>

      <details className="group mx-auto mt-10 max-w-2xl rounded-xl border border-line bg-white">
        <summary className="flex min-h-14 cursor-pointer list-none items-center justify-between gap-4 rounded-xl px-5 font-medium [&::-webkit-details-marker]:hidden">
          Or record a one-minute intro
          <span aria-hidden className="text-neutral-500 transition-transform group-open:rotate-45">+</span>
        </summary>
        <div className="border-t border-line px-5 py-5">
          <IntroRecorder pid={pid} onCard={setCard} onBusy={setBusy} />
        </div>
      </details>
      <p className="mx-auto mt-5 max-w-2xl text-sm text-neutral-600">
        Your profile is already public. You can <TextLink href="/me">manage or delete it on this device</TextLink>.
      </p>
    </div>
  );
}

/** The agent so far, shaped like an event badge. */
function Badge({ name, card }: { name: string; card: AgentCard }) {
  return (
    <article className="overflow-hidden rounded-xl bg-white text-ink">
      <div className="flex items-center justify-between border-b border-line px-5 py-3">
        <p className="text-sm font-medium">Public profile</p>
        <span aria-hidden className="h-2 w-2 rounded-full bg-cobalt" />
      </div>
      <div className="space-y-4 px-5 py-5">
        <div className="flex items-center gap-3">
          <Avatar name={name || "You"} you />
          <div className="min-w-0">
            <p className="truncate font-display text-lg font-semibold leading-tight tracking-tight">{name || "You"}</p>
            <p className="text-sm text-neutral-500">Represented by an agent</p>
          </div>
        </div>
        {card.summary && <p className="break-words text-[15px] leading-snug">{card.summary}</p>}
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
        {items.map((t) => (
          <li key={t} className="min-w-0 break-words rounded-md border border-line bg-neutral-50 px-2.5 py-1 text-sm">
            {t}
          </li>
        ))}
      </ul>
    </div>
  );
}
