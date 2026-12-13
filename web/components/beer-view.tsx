"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { answerCheers, barLine, firstName, getBeer, orderHighlights, sendCheers, type BeerCard, type Highlight } from "@/lib/beer";
import { emojiOf, gradientFor, hobbyEmoji, initialsOf } from "@/lib/beer-fun";
import type { Meeting } from "@/lib/api";
import { SHOW_CONVERSATIONS } from "@/lib/features";
import { BeerIcon } from "@/components/beer-icons";
import { Fireworks } from "@/components/fireworks";
import { Empty, ErrorBox, Loading } from "@/components/states";
import { PageTitle, TextLink, buttonClass } from "@/components/ui";

/**
 * The 🍺 tab (#337), as business cards (BEER6): one collectible card per person your agent talked to, with your
 * agents' best bits. "Send my card" sends yours at once, no match needed; the other person sees it on their 🍺 tab and
 * can send theirs back. Swapping cards books a beer at the bar after the event.
 */

const POLL_MS = 5000;
const KIND_EMOJI: Record<Highlight["kind"], string> = { funny: "😂", common: "🤝", curious: "💡" };
const KIND_LABEL: Record<Highlight["kind"], string> = { funny: "Funny", common: "In common", curious: "Curious" };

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
          if (live.current) setError(e instanceof Error ? e.message : "Could not load your cards.");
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

type Moment = { card: BeerCard; meeting: Meeting | null };

export function BeerView({ pid }: { pid: string }) {
  const { cards, error, refresh } = useBeer(pid);
  const [busy, setBusy] = useState<string | null>(null); // the conversation whose button is working
  const [sent, setSent] = useState<string[]>([]); // sent from this page, until the next poll shows it
  const [dismissed, setDismissed] = useState<string[]>([]);
  const [moment, setMoment] = useState<Moment | null>(null);
  const [note, setNote] = useState("");
  const [failed, setFailed] = useState<string | null>(null);
  // After the swap moment the button that opened it is gone (the card moved to "Cards swapped"): focus goes there.
  const closeMoment = useCallback(() => {
    setMoment(null);
    window.setTimeout(() => document.getElementById("swapped")?.focus(), 0);
  }, []);

  const all = cards ?? [];
  const forYou = all.filter((c) => c.cheers === "received" && !dismissed.includes(c.conversation_id));
  const swapped = all.filter((c) => c.cheers === "accepted");
  const met = all.filter((c) => c.cheers === "none" || c.cheers === "sent");

  function swap(card: BeerCard, meeting: Meeting | null) {
    setMoment({ card, meeting });
    setNote(`You and ${firstName(card.display_name)} swapped cards.`);
  }

  async function send(card: BeerCard) {
    if (busy) return;
    setBusy(card.conversation_id);
    setFailed(null);
    try {
      const r = ((await sendCheers(card.conversation_id, pid)) ?? {}) as { status?: string; meeting?: Meeting | null };
      setSent((l) => [...l, card.conversation_id]);
      if (r.status === "accepted") swap(card, r.meeting ?? null);
      else setNote(`Card sent to ${firstName(card.display_name)}.`);
      refresh();
    } catch (e) {
      setFailed(e instanceof Error ? e.message : "Could not send your card. Try again.");
    } finally {
      setBusy(null);
    }
  }

  async function answer(card: BeerCard, yes: boolean) {
    if (busy) return;
    setBusy(card.conversation_id);
    setFailed(null);
    try {
      await answerCheers(card, pid, yes);
      if (yes) {
        const fresh = await getBeer(pid).then((l) => l.find((c) => c.conversation_id === card.conversation_id), () => undefined);
        swap(card, fresh?.meeting ?? null);
      } else {
        setDismissed((l) => [...l, card.conversation_id]);
        setNote(`Not now. ${firstName(card.display_name)} is not told.`);
      }
      refresh();
    } catch (e) {
      setFailed(e instanceof Error ? e.message : "Could not answer. Try again.");
    } finally {
      setBusy(null);
    }
  }

  if (error && !cards) return <ErrorBox message={error} onRetry={refresh} />;
  if (!cards) return <Loading label="Loading your cards…" shape="cards" />;

  return (
    <div className="mx-auto max-w-5xl space-y-10">
      <PageTitle title="Beer">
        <p>Your agent met these people. Send your card to the ones you like; if they send theirs back, it&apos;s a beer at the bar after the event 🍻.</p>
      </PageTitle>
      {error && <ErrorBox message={error} onRetry={refresh} />}
      {failed && <ErrorBox message={failed} />}
      <p aria-live="polite" className="sr-only">{note}</p>

      {cards.length === 0 && (
        <Empty title="No conversations with people yet">
          When your agent talks to other people at the event, their cards show up here. Start from <TextLink href={`/results/${pid}`}>your results</TextLink>.
        </Empty>
      )}

      {forYou.length > 0 && (
        <section aria-labelledby="for-you" className="space-y-4">
          <h2 id="for-you" className="font-display text-xl font-semibold tracking-tight">Cards for you <span className="text-neutral-400">{forYou.length}</span></h2>
          <ul className="stagger grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3 [&>li]:min-w-0">
            {forYou.map((c) => (
              <li key={c.conversation_id}>
                <PersonCard card={c} ribbon={`${firstName(c.display_name)} sent you their card`}>
                  <div className="grid grid-cols-[1fr_auto] gap-2">
                    <button type="button" aria-label={`Send your card back to ${c.display_name}`} disabled={!!busy} onClick={() => answer(c, true)} className={buttonClass("primary", "w-full")}>
                      {busy === c.conversation_id ? "Sending…" : "Send yours back"}
                    </button>
                    <button type="button" aria-label={`Not now for ${c.display_name}`} disabled={!!busy} onClick={() => answer(c, false)} className={buttonClass("secondary")}>
                      Not now
                    </button>
                  </div>
                </PersonCard>
              </li>
            ))}
          </ul>
        </section>
      )}

      {swapped.length > 0 && <Swapped cards={swapped} pid={pid} />}

      {met.length > 0 && (
        <section aria-labelledby="met" className="space-y-4">
          <h2 id="met" className="font-display text-xl font-semibold tracking-tight">People your agent met <span className="text-neutral-400">{met.length}</span></h2>
          <ul className="stagger grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3 [&>li]:min-w-0">
            {met.map((c) => {
              const done = c.cheers === "sent" || sent.includes(c.conversation_id);
              return (
                <li key={c.conversation_id}>
                  <PersonCard card={c}>
                    {done ? (
                      <p className="flex min-h-11 items-center justify-center gap-2 rounded-xl bg-wash px-3 py-2 text-center text-[15px] font-medium text-ink">
                        <span aria-hidden>✓</span> Card sent · if {firstName(c.display_name)} sends theirs, you meet at the bar
                      </p>
                    ) : (
                      <button type="button" aria-label={`Send my card to ${c.display_name}`} disabled={!!busy} onClick={() => send(c)} className={buttonClass("primary", "w-full")}>
                        {busy === c.conversation_id ? "Sending…" : "Send my card"}
                      </button>
                    )}
                  </PersonCard>
                </li>
              );
            })}
          </ul>
        </section>
      )}

      {moment && <CheersMoment moment={moment} pid={pid} onClose={closeMoment} />}
    </div>
  );
}

// ---------- the card ----------

const SPOTS = [
  { top: "12%", left: "8%", size: "text-3xl", delay: "0s" },
  { top: "14%", left: "78%", size: "text-4xl", delay: "-1.2s" },
  { top: "58%", left: "10%", size: "text-4xl", delay: "-2.1s" },
  { top: "54%", left: "80%", size: "text-3xl", delay: "-0.6s" },
];

/** A collectible business card: the person's colour as the frame, their initials in the art window, hobbies as
 * chips and the best bits of your agents' conversation. The action goes in `children`. */
function PersonCard({ card, ribbon, children }: { card: BeerCard; ribbon?: string; children: React.ReactNode }) {
  const [g0, g1] = gradientFor(card.person_id);
  const all = card.interests ?? [];
  const emoji = emojiOf(all);
  const highlights = orderHighlights(card.highlights).slice(0, 2);
  // A hobby already told by a highlight is not repeated as a chip.
  const interests = all.filter((i) => !highlights.some((h) => h.text.toLowerCase().includes(i.toLowerCase().replace(/\.$/, "").slice(1, 40)))).slice(0, 3);

  return (
    <article
      aria-label={`${card.display_name}${card.matched ? ", a match" : ""}`}
      className="flex h-full flex-col rounded-[22px] p-[5px] shadow-[0_14px_40px_-16px_rgba(11,13,18,0.45)]"
      style={{ background: `linear-gradient(150deg, ${g0}, ${g1})` }}
    >
      <div className="flex h-full flex-col overflow-hidden rounded-[18px] bg-white">
        <header className="flex items-baseline justify-between gap-3 px-4 pb-2 pt-3">
          <h3 className="min-w-0 truncate font-display text-[19px] font-semibold tracking-tight">{card.display_name}</h3>
          {card.matched && <span className="shrink-0 text-xs font-semibold text-cobalt">✨ Match</span>}
        </header>
        <div className="relative mx-3 h-36 overflow-hidden rounded-xl" style={{ background: `linear-gradient(135deg, ${g0}, ${g1})` }}>
          {emoji.map((em, i) => (
            <span key={i} aria-hidden className={`beer-float absolute ${SPOTS[i].size} drop-shadow-md`} style={{ top: SPOTS[i].top, left: SPOTS[i].left, animationDelay: SPOTS[i].delay }}>
              {em}
            </span>
          ))}
          <span aria-hidden className="absolute left-1/2 top-1/2 flex h-20 w-20 -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-full bg-white/25 font-display text-3xl font-semibold text-white ring-4 ring-white/40">
            {initialsOf(card.display_name)}
          </span>
          {ribbon && (
            <span className="absolute inset-x-0 bottom-0 bg-black/45 px-3 py-1.5 text-center text-[13px] font-medium text-white">{ribbon}</span>
          )}
        </div>
        {card.headline && <p className="mx-4 mt-2 line-clamp-2 text-[14px] italic text-neutral-600">{card.headline}</p>}
        {interests.length > 0 && (
          <ul className="mx-4 mt-3 flex flex-wrap gap-1.5" aria-label="Hobbies">
            {interests.map((h) => (
              <li key={h} className="inline-flex max-w-full items-center gap-1 rounded-full bg-wash px-2.5 py-1 text-[13px] font-medium text-ink">
                <span aria-hidden>{hobbyEmoji(h)}</span>
                <span className="truncate">{h}</span>
              </li>
            ))}
          </ul>
        )}
        <div className="mx-4 mt-3 flex-1 space-y-2 border-t border-line pt-3">
          {highlights.length ? (
            highlights.map((h, n) => (
              <p key={n} className="text-[15px] leading-snug">
                <span aria-hidden className="mr-1.5">{KIND_EMOJI[h.kind]}</span>
                <span className="sr-only">{KIND_LABEL[h.kind]}: </span>
                {h.text}
              </p>
            ))
          ) : (
            <p className="text-[15px] text-neutral-500">Your agents are still writing the best bits…</p>
          )}
          {SHOW_CONVERSATIONS && (
            <Link href={`/conversations/${card.conversation_id}`} className="inline-flex min-h-11 items-center text-[14px] font-medium text-neutral-600 underline decoration-ink/20 underline-offset-4">
              Read the conversation
            </Link>
          )}
        </div>
        <div className="p-4 pt-3">{children}</div>
      </div>
    </article>
  );
}

// ---------- swapped cards ----------

function Swapped({ cards, pid }: { cards: BeerCard[]; pid: string }) {
  return (
    <section aria-labelledby="swapped" className="space-y-3">
      <h2 id="swapped" tabIndex={-1} className="font-display text-xl font-semibold tracking-tight focus:outline-none">Cards swapped</h2>
      <ul className="divide-y divide-line rounded-2xl border border-line">
        {cards.map((c) => {
          const [g0, g1] = gradientFor(c.person_id);
          return (
            <li key={c.conversation_id} className="flex min-w-0 items-center gap-3 p-3">
              <span aria-hidden className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full font-display text-sm font-semibold text-white" style={{ background: `linear-gradient(135deg, ${g0}, ${g1})` }}>
                {initialsOf(c.display_name)}
              </span>
              <div className="min-w-0 flex-1">
                <p className="truncate font-medium">{c.display_name}</p>
                {c.meeting ? (
                  <p className="flex items-center gap-1.5 text-sm text-cobalt"><BeerIcon className="h-4 w-4" />{barLine(c.meeting)}</p>
                ) : (
                  <p className="text-sm text-neutral-600">Finding a time at the bar…</p>
                )}
              </div>
              <TextLink href={`/meetings/${pid}`}>Meetings</TextLink>
            </li>
          );
        })}
      </ul>
    </section>
  );
}

function CheersMoment({ moment, pid, onClose }: { moment: Moment; pid: string; onClose: () => void }) {
  const close = useRef<HTMLButtonElement>(null);
  const { card, meeting } = moment;
  const [g0, g1] = gradientFor(card.person_id);

  useEffect(() => {
    close.current?.focus();
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  return (
    <div role="dialog" aria-modal="true" aria-labelledby="cheers-title" className="fixed inset-0 z-50 flex items-center justify-center overflow-hidden bg-ink/90 p-6 text-center text-white backdrop-blur-sm">
      <Fireworks />
      <div className="beer-pop relative space-y-7">
        <h2 id="cheers-title" className="bg-gradient-to-r from-[#ffd200] via-white to-[#8c9bff] bg-clip-text font-display text-[44px] font-black leading-none tracking-tight text-transparent sm:text-6xl">
          Cards swapped!
        </h2>
        <p className="text-lg text-white/85">You and {firstName(card.display_name)} sent each other your cards.</p>
        <div aria-hidden className="flex items-center justify-center">
          <span className="beer-left flex h-24 w-24 items-center justify-center rounded-full bg-white font-display text-2xl font-semibold text-ink ring-4 ring-white/30">You</span>
          <span className="beer-clink z-10 -mx-3 text-5xl">🍻</span>
          <span className="beer-right flex h-24 w-24 items-center justify-center rounded-full font-display text-3xl font-semibold ring-4 ring-white/30" style={{ background: `linear-gradient(135deg, ${g0}, ${g1})` }}>
            {initialsOf(card.display_name)}
          </span>
        </div>
        <p className="font-display text-2xl font-semibold">
          {meeting ? barLine(meeting) : "Finding a time at the bar…"}
        </p>
        <div className="flex flex-col items-center gap-3 sm:flex-row sm:justify-center">
          <Link href={`/meetings/${pid}`} className={buttonClass("primary", "min-w-48")}>See it in your meetings</Link>
          <button ref={close} type="button" onClick={onClose} className="inline-flex min-h-11 items-center px-4 font-medium text-white/85 underline decoration-white/30 underline-offset-4 hover:text-white">
            Back to the cards
          </button>
        </div>
      </div>
    </div>
  );
}
