"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { answerCheers, barLine, firstName, getBeer, orderHighlights, sendCheers, type BeerCard } from "@/lib/beer";
import { SHOW_CONVERSATIONS } from "@/lib/features";
import { BeerIcon, HIGHLIGHT_LABEL, HighlightIcon } from "@/components/beer-icons";
import { Chip, Empty, ErrorBox, Loading } from "@/components/states";
import { Avatar, Button, PageTitle, TextLink, buttonClass } from "@/components/ui";

const POLL_MS = 5000; // the other side's Cheers back shows up without a reload, like requests

function useBeer(pid: string) {
  const [cards, setCards] = useState<BeerCard[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const live = useRef(true);

  const load = useCallback(
    () =>
      getBeer(pid).then(
        (list) => {
          if (!live.current) return;
          setCards(list);
          setError(null);
        },
        (e) => {
          if (live.current) setError(e instanceof Error ? e.message : "Could not load your beers.");
        },
      ),
    [pid],
  );

  useEffect(() => {
    live.current = true;
    load();
    const id = setInterval(load, POLL_MS);
    return () => {
      live.current = false;
      clearInterval(id);
    };
  }, [load]);

  return { cards, error, refresh: load };
}

export function BeerView({ pid }: { pid: string }) {
  const { cards, error, refresh } = useBeer(pid);

  if (error && !cards) return <ErrorBox message={error} onRetry={refresh} />;
  if (!cards) return <Loading label="Loading your beers…" shape="cards" />;

  return (
    <div className="space-y-10">
      <PageTitle title="Beer">
        <p>The fun side of what your agent talked about with people, match or not. Say Cheers to meet for a beer at the bar after the event.</p>
      </PageTitle>
      {error && <ErrorBox message={error} onRetry={refresh} />}

      {cards.length === 0 ? (
        <Empty title="No conversations with people yet">
          When your agent talks to other people at the event, the best bits show up here. Start from <TextLink href={`/results/${pid}`}>your results</TextLink>.
        </Empty>
      ) : (
        // One entrance for the list: the cards rise one after another (globals.css `.stagger`, first six only).
        <ul className="stagger space-y-4" aria-label="Conversations with people">
          {cards.map((c) => (
            <BeerCardView key={c.conversation_id} card={c} pid={pid} onChange={refresh} />
          ))}
        </ul>
      )}
    </div>
  );
}

function BeerCardView({ card, pid, onChange }: { card: BeerCard; pid: string; onChange: () => Promise<void> }) {
  const highlights = orderHighlights(card.highlights);
  return (
    <li className="min-w-0 space-y-4 rounded-xl border border-line p-4 sm:p-5">
      <div className="flex min-w-0 items-start gap-3">
        <Avatar name={card.display_name} lit={card.matched} />
        <div className="min-w-0 flex-1">
          <p className="line-clamp-2 break-words font-medium leading-tight">{card.display_name}</p>
          {card.headline && <p className="mt-0.5 line-clamp-2 break-words text-sm text-neutral-500">{card.headline}</p>}
        </div>
        {card.matched && <Chip tone="good">Match</Chip>}
      </div>

      {highlights.length > 0 ? (
        <ul className="space-y-2.5">
          {highlights.map((h, n) => (
            <li key={n} className="flex min-w-0 items-start gap-2.5 text-[15px] leading-snug">
              <span className="mt-0.5 text-neutral-500" title={HIGHLIGHT_LABEL[h.kind]}>
                <HighlightIcon kind={h.kind} />
              </span>
              <span className="sr-only">{HIGHLIGHT_LABEL[h.kind]}: </span>
              <span className="min-w-0 break-words">{h.text}</span>
            </li>
          ))}
        </ul>
      ) : (
        <p className="text-[15px] text-neutral-500">The highlights of this conversation are on their way.</p>
      )}

      <div className="flex flex-wrap items-center gap-x-5 gap-y-3 border-t border-line pt-4">
        <CheersArea card={card} pid={pid} onChange={onChange} />
        {SHOW_CONVERSATIONS && (
          <Link
            href={`/conversations/${card.conversation_id}`}
            className="inline-flex min-h-11 items-center text-[15px] text-neutral-600 underline decoration-ink/20 underline-offset-4 hover:text-ink hover:decoration-ink"
          >
            Read the conversation
          </Link>
        )}
      </div>
    </li>
  );
}

function CheersArea({ card, pid, onChange }: { card: BeerCard; pid: string; onChange: () => Promise<void> }) {
  const [busy, setBusy] = useState<"cheers" | "no" | null>(null);
  const [error, setError] = useState<string | null>(null);
  // The bar line eases in only when it arrives while you look (the other side said yes); on load it is just there.
  const [seenUnaccepted] = useState(card.cheers !== "accepted");
  const first = firstName(card.display_name);

  async function act(kind: "cheers" | "no", run: () => Promise<unknown>) {
    if (busy) return;
    setBusy(kind);
    setError(null);
    try {
      await run();
      await onChange();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not send it. Try again.");
    } finally {
      setBusy(null);
    }
  }

  let body: React.ReactNode;
  if (card.cheers === "accepted") {
    body = card.meeting ? (
      <div className={`flex min-w-0 flex-wrap items-center gap-x-4 gap-y-1 ${seenUnaccepted ? "rise" : ""}`}>
        <p className="flex min-w-0 items-center gap-2 font-medium">
          <BeerIcon className="h-5 w-5" />
          <span className="break-words">{barLine(card.meeting)}</span>
        </p>
        <TextLink href={`/meetings/${pid}`}>In your meetings</TextLink>
      </div>
    ) : (
      <p className="text-[15px] text-neutral-600">You both said Cheers. Finding a time at the bar…</p>
    );
  } else if (card.cheers === "declined") {
    body = <p className="text-[15px] text-neutral-500">Not this time.</p>;
  } else if (card.cheers === "received") {
    body = (
      <div className="w-full space-y-3">
        <p className="text-[15px] font-medium">{first} said Cheers 🍻</p>
        <div className="flex flex-wrap gap-3">
          <CheersButton label={busy === "cheers" ? "Sending…" : "Cheers back"} disabled={!!busy} onPress={() => act("cheers", () => answerCheers(card, pid, true))} />
          <Button variant="secondary" disabled={!!busy} onClick={() => act("no", () => answerCheers(card, pid, false))}>
            {busy === "no" ? "Sending…" : "Not this time"}
          </Button>
        </div>
      </div>
    );
  } else {
    const sent = card.cheers === "sent";
    body = (
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
        <CheersButton
          label={sent ? "Cheers sent" : busy ? "Sending…" : "Cheers"}
          sent={sent}
          disabled={!!busy}
          onPress={() => act("cheers", () => sendCheers(card.conversation_id, pid))}
        />
        {sent && <p className="enter text-[15px] text-neutral-600">Waiting for {first}</p>}
      </div>
    );
  }

  return (
    <>
      {body}
      {error && (
        <div className="w-full">
          <ErrorBox message={error} />
        </div>
      )}
    </>
  );
}

const CLINK_MS = 260;
const EASE = "cubic-bezier(0.23, 1, 0.32, 1)"; // --ease-out in globals.css

/**
 * The Cheers button: two mugs that clink when pressed. One <button> for "Cheers" and "Cheers sent", so the clink keeps
 * playing while the label changes. WAAPI, so a second press cancels the first clink and starts again from rest.
 */
function CheersButton({ label, sent = false, disabled, onPress }: { label: string; sent?: boolean; disabled: boolean; onPress: () => void }) {
  const left = useRef<HTMLSpanElement>(null);
  const right = useRef<HTMLSpanElement>(null);

  function clink() {
    if (typeof window === "undefined" || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const run = (el: HTMLSpanElement | null, deg: number, dx: number) => {
      if (!el?.animate) return;
      el.getAnimations().forEach((a) => a.cancel());
      el.animate(
        [{ transform: "none" }, { transform: `translateX(${dx}px) rotate(${deg}deg)`, offset: 0.4 }, { transform: "none" }],
        { duration: CLINK_MS, easing: EASE },
      );
    };
    run(left.current, 18, 2);
    run(right.current, -18, -2);
  }

  return (
    <button
      type="button"
      aria-disabled={sent || disabled || undefined}
      onClick={() => {
        if (sent || disabled) return;
        clink();
        onPress();
      }}
      className={buttonClass(sent ? "secondary" : "primary", sent ? "cursor-default active:scale-100" : disabled ? "cursor-wait" : "")}
    >
      <span aria-hidden className="inline-flex items-end">
        <span ref={left} className="inline-flex origin-bottom">
          <BeerIcon className="h-[18px] w-[18px] -scale-x-100" />
        </span>
        <span ref={right} className="-ml-0.5 inline-flex origin-bottom">
          <BeerIcon className="h-[18px] w-[18px]" />
        </span>
      </span>
      {label}
    </button>
  );
}
