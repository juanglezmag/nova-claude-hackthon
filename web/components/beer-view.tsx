"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { barLine, firstName, getBeer, orderHighlights, sendCheers, type BeerCard, type Highlight } from "@/lib/beer";
import { emojiOf, gradientFor, hobbyEmoji, initialsOf, passKey, readPassed, swipeOf, tiltOf } from "@/lib/beer-fun";
import type { Meeting } from "@/lib/api";
import { SHOW_CONVERSATIONS } from "@/lib/features";
import { BeerIcon } from "@/components/beer-icons";
import { Fireworks } from "@/components/fireworks";
import { Empty, ErrorBox, Loading } from "@/components/states";
import { PageTitle, TextLink, buttonClass } from "@/components/ui";

/**
 * The 🍺 tab (#337), as a swipe deck (#352): one big card per person your agent talked to. Swipe right (or 🍻, or →)
 * for Cheers, left (✕, ←) to pass. A Cheers is blind: the other person only learns about it when they said Cheers too,
 * and then both get "It's a Cheers!" and a time at the bar. A pass stays on this device and can be undone.
 */

const POLL_MS = 5000;
const FLY_MS = 320;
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

function usePassed(pid: string) {
  const [passed, setPassed] = useState<string[]>(() =>
    typeof window === "undefined" ? [] : readPassed(window.localStorage.getItem(passKey(pid))),
  );
  const save = useCallback(
    (next: string[]) => {
      setPassed(next);
      try {
        window.localStorage.setItem(passKey(pid), JSON.stringify(next));
      } catch {
        // storage blocked: the pass lasts until the page reloads
      }
    },
    [pid],
  );
  return [passed, save] as const;
}

type Moment = { card: BeerCard; meeting: Meeting | null };

export function BeerView({ pid }: { pid: string }) {
  const { cards, error, refresh } = useBeer(pid);
  const [passed, setPassed] = usePassed(pid);
  const [cheered, setCheered] = useState<string[]>([]); // sent from this page, until the next poll shows it
  const [leaving, setLeaving] = useState<{ cid: string; dir: "cheers" | "pass" } | null>(null);
  const [moment, setMoment] = useState<Moment | null>(null);
  const [note, setNote] = useState("");
  const [failed, setFailed] = useState<string | null>(null);

  const deck = (cards ?? []).filter(
    (c) => c.cheers === "none" && !passed.includes(c.conversation_id) && !cheered.includes(c.conversation_id),
  );
  const top = deck[0];
  const yours = (cards ?? []).filter((c) => c.cheers === "accepted" || c.cheers === "sent");

  function decide(dir: "cheers" | "pass") {
      if (!top || leaving || moment) return;
      setFailed(null);
      setLeaving({ cid: top.conversation_id, dir });
      const name = firstName(top.display_name);
      window.setTimeout(() => {
        setLeaving(null);
        if (dir === "pass") {
          setPassed([...passed, top.conversation_id]);
          setNote(`You passed on ${name}. Nobody is told.`);
          return;
        }
        setCheered((list) => [...list, top.conversation_id]);
        sendCheers(top.conversation_id, pid).then(
          (res) => {
            const r = (res ?? {}) as { status?: string; meeting?: Meeting | null };
            if (r.status === "accepted") {
              setMoment({ card: top, meeting: r.meeting ?? null });
              setNote(`It's a Cheers with ${name}!`);
            } else {
              setNote(`Cheers sent to ${name}. It stays secret until ${name} says Cheers too.`);
            }
            refresh();
          },
          (e) => {
            setCheered((list) => list.filter((x) => x !== top.conversation_id));
            setFailed(e instanceof Error ? e.message : "Could not send the Cheers. Try again.");
          },
        );
      }, FLY_MS);
  }

  function undo() {
    if (!passed.length || leaving) return;
    setPassed(passed.slice(0, -1));
    setNote("Back in your deck.");
  }

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (moment || e.defaultPrevented || e.altKey || e.ctrlKey || e.metaKey) return;
      const t = e.target as HTMLElement | null;
      if (t && (t.isContentEditable || ["INPUT", "TEXTAREA", "SELECT"].includes(t.tagName))) return;
      if (e.key === "ArrowRight") decide("cheers");
      else if (e.key === "ArrowLeft") decide("pass");
      else if (e.key === "Backspace" || (e.key === "z" && !e.shiftKey)) undo();
      else return;
      e.preventDefault();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }); // every render: the handlers read the current deck

  if (error && !cards) return <ErrorBox message={error} onRetry={refresh} />;
  if (!cards) return <Loading label="Loading your beers…" shape="cards" />;

  return (
    <div className="mx-auto max-w-md space-y-6">
      <PageTitle title="Beer">
        <p>Swipe right for a Cheers 🍻. If they swipe right too, it&apos;s a beer after the event.</p>
      </PageTitle>
      {error && <ErrorBox message={error} onRetry={refresh} />}

      {cards.length === 0 ? (
        <Empty title="No conversations with people yet">
          When your agent talks to other people at the event, they show up here. Start from <TextLink href={`/results/${pid}`}>your results</TextLink>.
        </Empty>
      ) : (
        <section aria-label="Your deck" className="space-y-6">
          <div className="relative mx-auto h-[clamp(420px,calc(100svh-330px),560px)] w-full max-w-[360px]">
            {deck.length === 0 ? (
              <div className="enter flex h-full flex-col items-center justify-center gap-3 rounded-[28px] border-2 border-dashed border-line p-8 text-center">
                <span className="text-6xl" aria-hidden>🍻</span>
                <p className="font-display text-xl font-semibold">You&apos;ve seen everyone</p>
                <p className="text-[15px] text-neutral-600">Your Cheers are below. When someone says Cheers back, it shows up in your meetings.</p>
              </div>
            ) : (
              deck.slice(0, 3).map((c, depth) => (
                <SwipeCard
                  key={c.conversation_id}
                  card={c}
                  depth={depth}
                  leaving={leaving?.cid === c.conversation_id ? leaving.dir : null}
                  onSwipe={decide}
                />
              )).reverse()
            )}
          </div>

          {deck.length > 0 && (
            <div className="flex items-center justify-center gap-5">
              <RoundButton label={top ? `Pass on ${top.display_name}` : "Pass"} onClick={() => decide("pass")} size="lg" tone="pass">
                <span className="text-2xl leading-none">✕</span>
              </RoundButton>
              <RoundButton label="Undo the last pass" onClick={undo} size="sm" tone="quiet" disabled={!passed.length}>
                <span className="text-lg leading-none">↺</span>
              </RoundButton>
              <RoundButton label={top ? `Cheers to ${top.display_name}` : "Cheers"} onClick={() => decide("cheers")} size="xl" tone="cheers">
                <BeerIcon className="h-8 w-8" />
              </RoundButton>
            </div>
          )}
          {deck.length > 0 && <p className="text-center text-sm text-neutral-500">Swipe, or use ← and → on your keyboard.</p>}
          {failed && <ErrorBox message={failed} />}
          <p aria-live="polite" className="sr-only">{note}</p>
        </section>
      )}

      {yours.length > 0 && <YourCheers cards={yours} pid={pid} />}
      {moment && <CheersMoment moment={moment} pid={pid} onClose={() => setMoment(null)} />}
    </div>
  );
}

// ---------- the card ----------

const SPOTS = [
  { top: "10%", left: "10%", size: "text-4xl", delay: "0s" },
  { top: "16%", left: "74%", size: "text-5xl", delay: "-1.2s" },
  { top: "52%", left: "8%", size: "text-5xl", delay: "-2.1s" },
  { top: "46%", left: "78%", size: "text-4xl", delay: "-0.6s" },
];

function SwipeCard({ card, depth, leaving, onSwipe }: {
  card: BeerCard;
  depth: number;
  leaving: "cheers" | "pass" | null;
  onSwipe: (dir: "cheers" | "pass") => void;
}) {
  const [drag, setDrag] = useState<{ x: number; y: number } | null>(null);
  const [open, setOpen] = useState(false);
  const start = useRef<{ x: number; y: number; id: number } | null>(null);
  const moved = useRef(false);
  const isTop = depth === 0;
  const [g0, g1] = gradientFor(card.person_id);
  const all = card.interests ?? [];
  const emoji = emojiOf(all);
  const highlights = orderHighlights(card.highlights);
  // A hobby already told by a highlight is not repeated as a chip.
  const interests = all.filter((i) => !highlights.some((h) => h.text.toLowerCase().includes(i.toLowerCase().replace(/\.$/, "").slice(1, 40))));
  const hero = highlights.find((h) => h.kind === "funny") ?? highlights[0];
  const rest = highlights.filter((h) => h !== hero);

  const dx = leaving ? (leaving === "cheers" ? 600 : -600) : drag?.x ?? 0;
  const dy = leaving ? 40 : drag?.y ?? 0;
  const transform = isTop
    ? `translate(${dx}px, ${dy}px) rotate(${tiltOf(dx)}deg)`
    : `translateY(${depth * 14}px) scale(${1 - depth * 0.05})`;
  const transition = drag ? "none" : `transform ${FLY_MS}ms var(--ease-out), opacity ${FLY_MS}ms ease`;
  const cheersO = Math.max(0, Math.min(1, dx / 110));
  const passO = Math.max(0, Math.min(1, -dx / 110));

  function down(e: React.PointerEvent) {
    if (!isTop || leaving || (e.target as HTMLElement).closest("a,button")) return;
    start.current = { x: e.clientX, y: e.clientY, id: e.pointerId };
    moved.current = false;
    (e.currentTarget as HTMLElement).setPointerCapture(e.pointerId);
    setDrag({ x: 0, y: 0 });
  }
  function move(e: React.PointerEvent) {
    const s = start.current;
    if (!s || s.id !== e.pointerId) return;
    const x = e.clientX - s.x;
    const y = e.clientY - s.y;
    if (Math.abs(x) > 6) moved.current = true;
    setDrag({ x, y: y * 0.3 });
  }
  function up(e: React.PointerEvent) {
    const s = start.current;
    if (!s || s.id !== e.pointerId) return;
    start.current = null;
    const dir = swipeOf(e.clientX - s.x);
    setDrag(null);
    if (dir) onSwipe(dir);
    else if (!moved.current) setOpen((v) => !v);
  }

  return (
    <article
      aria-hidden={!isTop}
      aria-label={isTop ? `${card.display_name}${card.matched ? ", a match" : ""}` : undefined}
      onPointerDown={down}
      onPointerMove={move}
      onPointerUp={up}
      onPointerCancel={() => {
        start.current = null;
        setDrag(null);
      }}
      style={{ transform, transition, zIndex: 10 - depth, opacity: leaving ? 0 : depth > 1 ? 0.7 : 1, touchAction: "pan-y" }}
      className={`absolute inset-0 flex select-none flex-col overflow-hidden rounded-[28px] bg-white shadow-[0_18px_50px_-12px_rgba(11,13,18,0.35)] ring-1 ring-ink/5 ${isTop ? "cursor-grab active:cursor-grabbing" : "pointer-events-none"}`}
    >
      <div className={`relative shrink-0 overflow-hidden transition-[height] duration-300 ${open ? "h-[34%]" : "h-[56%]"}`} style={{ background: `linear-gradient(135deg, ${g0}, ${g1})` }}>
        {emoji.map((em, i) => (
          <span key={i} aria-hidden className={`beer-float absolute ${SPOTS[i].size} drop-shadow-lg`} style={{ top: SPOTS[i].top, left: SPOTS[i].left, animationDelay: SPOTS[i].delay }}>
            {em}
          </span>
        ))}
        <span aria-hidden className="absolute left-1/2 top-[38%] flex h-28 w-28 -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-full bg-white/20 font-display text-5xl font-semibold text-white ring-4 ring-white/40 backdrop-blur-sm">
          {initialsOf(card.display_name)}
        </span>
        <div className="absolute inset-x-0 bottom-0 bg-gradient-to-t from-black/70 via-black/30 to-transparent px-5 pb-4 pt-12 text-white">
          <h2 className="line-clamp-1 break-words font-display text-[26px] font-semibold leading-tight tracking-tight">{card.display_name}</h2>
          {card.headline && <p className="line-clamp-1 text-[15px] text-white/85">{card.headline}</p>}
        </div>
        {card.matched && (
          <span className="absolute left-4 top-4 rounded-full bg-white px-3 py-1 text-xs font-semibold text-cobalt shadow">✨ Match</span>
        )}
        {isTop && (
          <>
            <span aria-hidden style={{ opacity: cheersO }} className="absolute right-5 top-6 -rotate-12 rounded-lg border-4 border-white px-3 py-1 font-display text-2xl font-black tracking-wider text-white">CHEERS 🍻</span>
            <span aria-hidden style={{ opacity: passO }} className="absolute right-5 top-6 rotate-12 rounded-lg border-4 border-white/90 bg-black/20 px-3 py-1 font-display text-2xl font-black tracking-wider text-white">PASS</span>
          </>
        )}
      </div>

      <div className="flex min-h-0 flex-1 flex-col gap-3 overflow-y-auto px-5 py-4">
        {interests.length > 0 && (
          <ul className="flex flex-wrap gap-1.5" aria-label="Hobbies">
            {interests.slice(0, open ? 6 : 3).map((h) => (
              <li key={h} className="inline-flex max-w-full items-center gap-1 rounded-full bg-wash px-2.5 py-1 text-[13px] font-medium text-ink">
                <span aria-hidden>{hobbyEmoji(h)}</span>
                <span className="truncate">{h}</span>
              </li>
            ))}
          </ul>
        )}
        {hero ? (
          <p className="text-[18px] font-medium leading-snug">
            <span aria-hidden className="mr-1.5">{KIND_EMOJI[hero.kind]}</span>
            <span className="sr-only">{KIND_LABEL[hero.kind]}: </span>“{hero.text}”
          </p>
        ) : (
          <p className="text-[15px] text-neutral-500">Your agents are still writing the best bits…</p>
        )}
        {open ? (
          <div className="enter space-y-2.5">
            {rest.map((h, n) => (
              <p key={n} className="text-[15px] leading-snug text-neutral-700">
                <span aria-hidden className="mr-1.5">{KIND_EMOJI[h.kind]}</span>
                <span className="sr-only">{KIND_LABEL[h.kind]}: </span>
                {h.text}
              </p>
            ))}
            {SHOW_CONVERSATIONS && (
              <Link href={`/conversations/${card.conversation_id}`} className="inline-flex min-h-11 items-center text-[15px] font-medium underline decoration-ink/20 underline-offset-4">
                Read the conversation
              </Link>
            )}
          </div>
        ) : (
          isTop && (rest.length > 0 || SHOW_CONVERSATIONS) && (
            <button type="button" onClick={() => setOpen(true)} className="self-start text-sm font-medium text-neutral-500 underline decoration-ink/20 underline-offset-4">
              {rest.length > 0 ? `+${rest.length} more` : "More"}
            </button>
          )
        )}
      </div>
    </article>
  );
}

function RoundButton({ label, onClick, size, tone, disabled = false, children }: {
  label: string;
  onClick: () => void;
  size: "sm" | "lg" | "xl";
  tone: "pass" | "cheers" | "quiet";
  disabled?: boolean;
  children: React.ReactNode;
}) {
  const dims = { sm: "h-11 w-11", lg: "h-16 w-16", xl: "h-20 w-20" }[size];
  const look = {
    pass: "bg-white text-ink ring-1 ring-ink/15 hover:ring-ink/40",
    cheers: "bg-cobalt text-white shadow-[0_10px_30px_-8px_rgba(31,59,255,0.7)] hover:bg-cobalt-deep",
    quiet: "bg-white text-neutral-500 ring-1 ring-ink/10",
  }[tone];
  return (
    <button
      type="button"
      aria-label={label}
      title={label}
      disabled={disabled}
      onClick={onClick}
      className={`inline-flex ${dims} items-center justify-center rounded-full transition-transform duration-150 active:scale-90 disabled:opacity-40 ${look}`}
    >
      {children}
    </button>
  );
}

// ---------- after the deck ----------

function YourCheers({ cards, pid }: { cards: BeerCard[]; pid: string }) {
  return (
    <section aria-labelledby="your-cheers" className="space-y-3">
      <h2 id="your-cheers" className="font-display text-xl font-semibold tracking-tight">Your Cheers</h2>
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
                {c.cheers === "accepted" && c.meeting ? (
                  <p className="flex items-center gap-1.5 text-sm text-cobalt"><BeerIcon className="h-4 w-4" />{barLine(c.meeting)}</p>
                ) : c.cheers === "accepted" ? (
                  <p className="text-sm text-neutral-600">You both said Cheers. Finding a time at the bar…</p>
                ) : (
                  <p className="text-sm text-neutral-500">Secret Cheers sent. Waiting for {firstName(c.display_name)} to swipe.</p>
                )}
              </div>
              {c.cheers === "accepted" && <TextLink href={`/meetings/${pid}`}>Meetings</TextLink>}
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
          It&apos;s a Cheers!
        </h2>
        <p className="text-lg text-white/85">You and {firstName(card.display_name)} both said Cheers.</p>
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
            Keep swiping
          </button>
        </div>
      </div>
    </div>
  );
}
