"use client";

import { useEffect, useState } from "react";
import { askLabel, bareQuestion } from "@/lib/brief";
import { acceptIntro, ApiError, declineIntro, getRevealOptions, revealToIntro, type Intro, type SharedItem } from "@/lib/api";
import { useIntros } from "@/lib/use-intros";
import { Chip, Empty, ErrorBox, Loading } from "@/components/states";
import { Avatar, Button, ButtonLink, PageTitle, SectionTitle, TextLink } from "@/components/ui";
import { SHOW_CONVERSATIONS } from "@/lib/features";

export function IntrosView({ pid }: { pid: string }) {
  const { intros, error, refresh } = useIntros(pid);
  const hasAccepted = !!intros?.some((i) => i.can_reveal && i.meeting?.status === "confirmed" && !i.simulated);
  const options = useRevealOptions(pid, hasAccepted);

  if (!intros && error) return <ErrorBox message={error} onRetry={refresh} />;
  if (!intros) return <Loading label="Loading requests…" shape="cards" />;

  const received = intros.filter((i) => i.direction === "received" && i.status === "requested");
  const accepted = intros.filter((i) => i.status === "accepted");
  const sent = intros.filter((i) => i.direction === "sent" && i.status === "requested");
  const declined = intros.filter((i) => i.status === "declined");

  return (
    <div className="mx-auto max-w-2xl space-y-12">
      <PageTitle title="Requests">
        <p>A meeting request needs a reply. Only confirmed meetings can be added to your calendar.</p>
      </PageTitle>
      {error && <ErrorBox message={`Could not refresh: ${error}`} />}

      {intros.length === 0 && (
        <Empty title="No requests yet">
          Ask for an intro from <TextLink href={`/results/${pid}`}>your matches</TextLink>.
        </Empty>
      )}

      {received.length > 0 && (
        <section className="space-y-4">
          <SectionTitle aside={received.length}>Asked to meet you</SectionTitle>
          <ul className="space-y-3">
            {received.map((i) => (
              <ReceivedCard key={i.id} intro={i} pid={pid} onDone={refresh} />
            ))}
          </ul>
        </section>
      )}

      {accepted.length > 0 && (
        <section className="space-y-4">
          <SectionTitle aside={accepted.length}>Introductions and meeting requests</SectionTitle>
          <ul className="space-y-4">
            {accepted.map((i) => (
              <li key={i.id} className="overflow-hidden rounded-xl border border-cobalt">
                <div className="flex items-center justify-between gap-3 bg-cobalt px-5 py-3 text-white">
                  <span className="min-w-0 break-words font-medium">{i.simulated ? "Demo · Automated reply" :
                    i.meeting?.status === "cancelled" ? "Meeting cancelled" :
                    i.meeting?.status === "proposed" ? (i.meeting.proposed_by_you ? "Waiting for confirmation" : "Your confirmation needed") :
                    i.meeting ? (i.answered_by ? `Confirmed with ${i.answered_by}` : "Meeting confirmed") : "Introduction accepted"}</span>
                  {typeof i.score === "number" && <span className="font-display text-lg font-semibold tabular-nums">{i.score}</span>}
                </div>
                <div className="space-y-4 px-5 py-5">
                  <div className="flex items-center gap-3">
                    <Avatar name={i.other_name} lit />
                    <div className="min-w-0">
                      <p className="truncate font-display text-lg font-semibold leading-tight">{i.other_name}</p>
                      {i.headline && <p className="truncate text-sm text-neutral-500">{i.headline}</p>}
                    </div>
                  </div>
                  {bareQuestion(i.first_question) && (
                    <div className="space-y-1">
                      <p className="text-sm font-medium text-neutral-500">{askLabel(i.other_name)}</p>
                      <p className="font-display text-lg font-medium leading-snug">“{bareQuestion(i.first_question)}”</p>
                    </div>
                  )}
                  {i.prep_status && <PrepSection intro={i} />}
                  <div className="flex flex-wrap items-center gap-x-6 gap-y-2">
                    {i.simulated ? <span className="text-sm">No real meeting was arranged.</span> : i.meeting ? (
                      <TextLink href={`/meetings/${pid}`}>See your meeting</TextLink>
                    ) : (
                      <ButtonLink href={`/meetings/${pid}`} className="w-full sm:w-auto">
                        Set a time to meet
                      </ButtonLink>
                    )}
                    {SHOW_CONVERSATIONS && i.match_id && <TextLink href={`/conversations/${i.match_id}`}>Read the conversation</TextLink>}
                  </div>
                  <RevealSection intro={i} pid={pid} options={options} />
                </div>
              </li>
            ))}
          </ul>
        </section>
      )}

      {sent.length > 0 && (
        <section className="space-y-2">
          <SectionTitle aside={sent.length}>Waiting for an answer</SectionTitle>
          <ul className="divide-y divide-line">
            {sent.map((i) => (
              <li key={i.id} className="flex items-center gap-3 py-3">
                <Avatar name={i.other_name} />
                <p className="min-w-0 flex-1 truncate font-medium">{i.other_name}</p>
                <Chip tone="busy">Pending</Chip>
              </li>
            ))}
          </ul>
        </section>
      )}

      {declined.length > 0 && (
        <section className="space-y-2">
          <SectionTitle aside={declined.length}>Not this time</SectionTitle>
          <ul className="divide-y divide-line">
            {declined.map((i) => (
              <li key={i.id} className="flex items-center gap-3 py-3 text-neutral-500">
                <Avatar name={i.other_name} />
                <p className="min-w-0 flex-1 truncate">{i.other_name}</p>
                <Chip tone="muted">{i.direction === "sent" ? "Declined" : "You declined"}</Chip>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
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
    <li className="space-y-4 rounded-xl border border-ink/20 p-5">
      <div className="flex items-center gap-3">
        <Avatar name={intro.other_name} />
        <p className="min-w-0 flex-1">
          <span className="font-medium">{intro.other_name}</span> would like an introduction.
        </p>
      </div>
      {error && <ErrorBox message={error} />}
      <div className="flex gap-3">
        <Button onClick={() => answer("accept")} disabled={busy !== null} className="flex-1 sm:flex-none">
          {busy === "accept" ? "Accepting…" : "Accept"}
        </Button>
        <Button variant="secondary" onClick={() => answer("decline")} disabled={busy !== null} className="flex-1 sm:flex-none">
          {busy === "decline" ? "Declining…" : "Decline"}
        </Button>
      </div>
    </li>
  );
}

/** Your secrets, loaded once when there is an accepted intro. null while loading, [] when none or unavailable. */
function useRevealOptions(pid: string, enabled: boolean): SharedItem[] | null {
  const [options, setOptions] = useState<SharedItem[] | null>(null);
  useEffect(() => {
    if (!enabled) return;
    let live = true;
    getRevealOptions(pid).then(
      (list) => live && setOptions(list),
      () => live && setOptions([]),
    );
    return () => {
      live = false;
    };
  }, [pid, enabled]);
  return options;
}

/** After a double yes: tick which of your own private items this person sees. Nothing is ticked by default. */
function RevealSection({ intro, pid, options }: { intro: Intro; pid: string; options: SharedItem[] | null }) {
  const [picked, setPicked] = useState<string[] | null>(null); // null: show what the server has
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [hidden, setHidden] = useState(false);

  if (hidden || !intro.can_reveal || intro.simulated || intro.meeting?.status !== "confirmed" || options === null) return null;
  const theirs = intro.revealed_by_them ?? [];
  const current = picked ?? (intro.revealed_by_you ?? []).map((s) => s.id);

  function toggle(id: string) {
    setSaved(false);
    setPicked(current.includes(id) ? current.filter((x) => x !== id) : [...current, id]);
  }

  async function save() {
    setSaving(true);
    setError(null);
    try {
      await revealToIntro(intro.id, pid, current);
      setSaved(true);
    } catch (e) {
      if (e instanceof ApiError && e.code === "no_person") setHidden(true);
      else setError(e instanceof Error ? e.message : "Could not save.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="space-y-4 border-t border-line pt-4">
      <div className="space-y-2">
        <p className="text-sm font-medium text-neutral-500">Share something private</p>
        {options.length === 0 ? (
          <p className="text-sm text-neutral-500">Your private notes from the interview appear here once you have done it.</p>
        ) : (
          <>
            <p className="text-sm text-neutral-500">Only what you tick is shown, and only to {intro.other_name}.</p>
            <ul className="space-y-2">
              {options.map((o) => (
                <li key={o.id}>
                  <label className="flex min-h-11 cursor-pointer items-start gap-3 text-sm leading-snug">
                    <input
                      type="checkbox"
                      className="mt-0.5 size-5 shrink-0 accent-ink"
                      checked={current.includes(o.id)}
                      onChange={() => toggle(o.id)}
                    />
                    <span>
                      <span className="text-neutral-500">{o.category}: </span>
                      {o.text}
                    </span>
                  </label>
                </li>
              ))}
            </ul>
            {error && <ErrorBox message={error} />}
            <div className="flex items-center gap-3">
              <Button variant="secondary" onClick={save} disabled={saving}>
                {saving ? "Saving…" : "Save"}
              </Button>
              {saved && <span className="text-sm text-neutral-500">Saved</span>}
            </div>
          </>
        )}
      </div>
      {theirs.length > 0 && (
        <div className="space-y-1">
          <p className="text-sm font-medium text-neutral-500">They shared</p>
          <ul className="space-y-1 text-sm leading-snug">
            {theirs.map((s) => (
              <li key={s.id}>
                <span className="text-neutral-500">{s.category}: </span>
                {s.text}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

/** K1: before the meeting, the stand's own agent (Karumi's) already answered a few questions. Third-party text,
 * shown quoted and attributed, never as our own words. */
function PrepSection({ intro }: { intro: Intro }) {
  const answers = intro.prep ?? [];
  return (
    <div className="space-y-3 rounded-lg border border-line bg-neutral-50 px-4 py-4" data-testid="prep">
      <div className="flex items-center justify-between gap-3">
        <p className="text-sm font-medium">Their agent already answered you</p>
        {intro.prep_status === "pending" && <Chip tone="busy">Asking their agent…</Chip>}
        {intro.prep_status === "failed" && answers.length === 0 && <Chip tone="muted">Not available</Chip>}
      </div>
      {answers.length > 0 && (
        <ul className="space-y-3">
          {answers.map((a, n) => (
            <li key={n} className="space-y-1">
              <p className="text-sm text-neutral-500">{a.question}</p>
              <blockquote className="border-l-2 border-cobalt pl-3 text-[15px] leading-snug">“{a.answer}”</blockquote>
            </li>
          ))}
        </ul>
      )}
      {answers.length > 0 && <p className="text-xs text-neutral-500">From {answers[0].source}, before your meeting. Their words, not ours.</p>}
    </div>
  );
}
