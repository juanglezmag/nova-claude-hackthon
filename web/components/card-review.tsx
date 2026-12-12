"use client";

import { useCallback, useState } from "react";
import { ApiError, confirmInterview, getCard, type AgentCard, type CardItem, type InterviewCard, type ItemCategory, type SharedItem, type Tier } from "@/lib/api";
import { useLoad } from "@/lib/use-load";
import { reviewPolicy } from "@/lib/join";
import { ErrorBox } from "@/components/states";
import { Button, ButtonLink, PageTitle, SectionTitle, TextLink } from "@/components/ui";

const TIERS: { tier: Tier; label: string; hint: string }[] = [
  { tier: "public", label: "Public", hint: "Your agent may say it to anyone it meets." },
  { tier: "ask", label: "Reserved", hint: "For matching. You can review it after saving. It stays out of agent conversations." },
  { tier: "secret", label: "Private", hint: "For matching. Hidden from your saved summary and agent conversations. You can share it yourself once both sides confirm a meeting." },
];
const RANK: Record<Tier, number> = { public: 0, ask: 1, secret: 2 };

const CATEGORY: Record<ItemCategory, string> = {
  goal: "Goal",
  offer: "Offer",
  constraint: "Constraint",
  exclusion: "Avoid",
  timing: "Timing",
  contact: "Contact",
  background: "Background",
  other: "Other",
};

export type Shared = { public: SharedItem[]; ask: SharedItem[] };
type Row = { item: CardItem; was: Tier; removed: boolean };

/**
 * Review before saving. You can remove an item or make it more private;
 * you cannot make it less private (the server enforces the same rule).
 */
export function CardReview({ pid, iid, card, onSaved }: { pid: string; iid: string; card: InterviewCard; onSaved: (shared: Shared) => void }) {
  const [rows, setRows] = useState<Row[]>(() => card.items.map((item) => ({ item, was: item.tier, removed: false })));
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const { publicCount, keepProfile } = reviewPolicy(rows);

  function update(id: string, f: (r: Row) => Row) {
    setRows((rs) => rs.map((r) => (r.item.id === id ? f(r) : r)));
  }

  async function confirm() {
    if (saving || !publicCount) return;
    setSaving(true);
    setError(null);
    const kept = rows.filter((r) => !r.removed).map((r) => r.item);
    try {
      const res = await confirmInterview(pid, iid, { ...card, items: kept }, keepProfile);
      onSaved(res); // the parent drops the card, so the secrets leave memory once it is saved
    } catch (e) {
      setError(e instanceof ApiError || e instanceof Error ? e.message : "Could not save your card.");
      setSaving(false);
    }
  }

  const live = rows.filter((r) => !r.removed);
  const count = (t: Tier) => live.filter((r) => r.item.tier === t).length;

  return (
    <div className="mx-auto max-w-lg space-y-8">
      <PageTitle title="Review your card">
        <p>Only public details can appear in conversations. Remove anything incorrect or restrict who can see it before saving.</p>
      </PageTitle>

      {rows.length === 0 ? (
        <p className="rounded-lg border border-dashed border-ink/20 px-5 py-8 text-center text-neutral-600">The interview found no details to add. Your existing profile is unchanged.</p>
      ) : (
        <>
          <p aria-live="polite" className="text-sm text-neutral-600 tabular-nums">
            {publicCount} public, {count("ask")} reserved, {count("secret")} private
          </p>
          <fieldset disabled={saving} className="min-w-0">
            <legend className="sr-only">Choose privacy for each detail</legend>
            <ul className="divide-y divide-line border-y border-line">
              {rows.map((r) => (
                <ItemRow key={r.item.id} row={r} onTier={(tier) => update(r.item.id, (x) => ({ ...x, item: { ...x.item, tier } }))} onRemoved={(removed) => update(r.item.id, (x) => ({ ...x, removed }))} />
              ))}
            </ul>
          </fieldset>
        </>
      )}

      {publicCount > 0 ? (
        <div className="space-y-4">
          <p role="status" className="rounded-xl border border-ink/15 bg-neutral-50 p-4 text-[15px] leading-relaxed">
            {keepProfile
              ? "Saving adds these public details to your existing profile."
              : "Saving replaces your public profile with your name and the details marked Public above. Previous CV details are left out to protect your choices."}
          </p>
          {error && <ErrorBox message={error} />}
          <Button onClick={() => void confirm()} disabled={saving} className="w-full">
            {saving ? "Saving…" : "Confirm and save my card"}
          </Button>
        </div>
      ) : (
        <p role="status" className="text-[15px] leading-relaxed">
          Keep at least one public detail to save your changes. Your previous profile is still online.
          You can <button type="button" className="font-medium underline underline-offset-4" onClick={() => window.location.reload()}>restart the interview</button> or <TextLink href="/me">review or delete your profile</TextLink>.
        </p>
      )}
    </div>
  );
}

function ItemRow({ row, onTier, onRemoved }: { row: Row; onTier: (t: Tier) => void; onRemoved: (removed: boolean) => void }) {
  const { item, was, removed } = row;
  if (removed) {
    return (
      <li className="flex items-center justify-between gap-3 py-3 text-neutral-500">
        <span className="min-w-0 truncate line-through">{item.text}</span>
        <button onClick={() => onRemoved(false)} className="min-h-11 shrink-0 font-medium underline underline-offset-4">
          Undo
        </button>
      </li>
    );
  }
  return (
    <li className="space-y-3 py-4">
      <div>
        <p className="text-xs font-medium uppercase tracking-wide text-neutral-500">{CATEGORY[item.category] ?? "Other"}</p>
        <p className="break-words leading-relaxed">{item.text}</p>
      </div>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div role="radiogroup" aria-label={`Who may see: ${item.text}`} className="inline-flex overflow-hidden rounded-lg border border-ink/20">
          {TIERS.map((t) => {
            const on = item.tier === t.tier;
            const locked = RANK[t.tier] < RANK[was];
            return (
              <button
                key={t.tier}
                type="button"
                role="radio"
                aria-checked={on}
                disabled={locked}
                title={locked ? "You can make an item more private, not less" : t.hint}
                onClick={() => onTier(t.tier)}
                className={`min-h-11 px-3 text-sm font-medium focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-ink disabled:cursor-not-allowed disabled:opacity-40 ${on ? "bg-ink text-white" : "bg-white text-ink hover:bg-neutral-100"}`}
              >
                {t.label}
              </button>
            );
          })}
        </div>
        <button onClick={() => onRemoved(true)} className="min-h-11 text-sm font-medium underline underline-offset-4">
          Remove
        </button>
      </div>
      <p className="text-sm text-neutral-500">{TIERS.find((t) => t.tier === item.tier)?.hint}</p>
    </li>
  );
}

/** After confirm: what is shared (never secrets) and the agent card as the server now has it. */
export function Saved({ pid, shared }: { pid: string; shared: Shared }) {
  const fetchCard = useCallback(() => getCard(pid), [pid]);
  const { data: card, error } = useLoad(fetchCard, "Could not load your agent card.");
  return (
    <div className="mx-auto max-w-lg space-y-8">
      <PageTitle title="Your agent is updated">
        <p>It now speaks for you with this card.</p>
      </PageTitle>

      {card ? <AgentCardView card={card} /> : error ? <ErrorBox message={error} /> : <p role="status" className="text-neutral-500">Loading your card…</p>}

      <section className="space-y-3">
        <SectionTitle aside={shared.public.length}>Public interview details</SectionTitle>
        <Items items={shared.public} empty="Nothing public." />
      </section>
      {shared.ask.length > 0 && (
        <section className="space-y-3">
          <SectionTitle aside={shared.ask.length}>Reserved details for matching</SectionTitle>
          <Items items={shared.ask} empty="" />
        </section>
      )}
      <p className="text-sm text-neutral-600">Reserved and private details stay out of agent conversations. Private items are also hidden from this summary.</p>

      <ButtonLink href={`/run/${pid}?new=1`} className="w-full">
        Send my agent to meet people
      </ButtonLink>
    </div>
  );
}

function Items({ items, empty }: { items: SharedItem[]; empty: string }) {
  if (!items.length) return <p className="text-neutral-500">{empty}</p>;
  return (
    <ul className="space-y-2">
      {items.map((i) => (
        <li key={i.id}>
          <span className="text-sm text-neutral-500">{CATEGORY[i.category] ?? "Other"}: </span>
          {i.text}
        </li>
      ))}
    </ul>
  );
}

function AgentCardView({ card }: { card: AgentCard }) {
  return (
    <article className="space-y-4 rounded-2xl border border-line px-5 py-6">
      {card.summary && <p className="leading-relaxed">{card.summary}</p>}
      <Tags title="Looking for" items={card.wants} />
      <Tags title="Offers" items={card.offers} />
      {card.style && (
        <div className="space-y-1">
          <p className="text-sm font-medium text-neutral-500">How it talks</p>
          <p>{card.style}</p>
        </div>
      )}
    </article>
  );
}

function Tags({ title, items }: { title: string; items: string[] }) {
  if (!items.length) return null;
  return (
    <div className="space-y-1.5">
      <p className="text-sm font-medium text-neutral-500">{title}</p>
      <ul className="flex flex-wrap gap-2">
        {items.map((t) => (
          <li key={t} className="rounded-full border border-ink/15 px-3 py-1 text-sm">
            {t}
          </li>
        ))}
      </ul>
    </div>
  );
}
