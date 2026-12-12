"use client";

import { useCallback, useEffect, useState, useSyncExternalStore } from "react";
import { ApiError, claimOffer, declineOffer, getOffer, type SpotOffer, type SpotSlot } from "@/lib/api";
import { getEditToken } from "@/lib/edit-token";
import { useMyProfileId } from "@/lib/my-profile";
import { countdownText, offerChoice, slotLabel } from "@/lib/spot";
import { ErrorBox, Loading } from "@/components/states";
import { StandPlace } from "@/components/stand-place";
import { Button, ButtonLink, PageTitle, SectionTitle } from "@/components/ui";

const WRONG_PHONE = "Open this link on the phone you joined with.";
const noop = () => () => {};

/** A freed meeting spot offered to this person for 15 minutes. The email link carries no token: this device's own is used. */
export function SpotView({ offerId }: { offerId: string }) {
  const pid = useMyProfileId();
  const mounted = useSyncExternalStore(noop, () => true, () => false);
  if (!mounted) return <Loading rows={2} />;
  if (!pid || !getEditToken(pid)) return <Notice title="This link is for another phone">{WRONG_PHONE}</Notice>;
  return <Offer offerId={offerId} pid={pid} />;
}

function Notice({ title, children, pid }: { title: string; children: React.ReactNode; pid?: string }) {
  return (
    <div className="space-y-5">
      <PageTitle title={title}>
        <p>{children}</p>
      </PageTitle>
      {pid && <ButtonLink href={`/meetings/${pid}`}>Go to Meetings</ButtonLink>}
    </div>
  );
}

function Offer({ offerId, pid }: { offerId: string; pid: string }) {
  const [offer, setOffer] = useState<SpotOffer | null>(null);
  const [missing, setMissing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [tick, setTick] = useState(0);
  const [now, setNow] = useState(() => Date.now());
  const [pick, setPick] = useState(0);
  const [busy, setBusy] = useState<"claim" | "decline" | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [done, setDone] = useState<"booked" | "sent" | "declined" | null>(null); // booked: confirmed; sent: the company confirms
  const refresh = useCallback(() => setTick((n) => n + 1), []);

  useEffect(() => {
    let live = true;
    getOffer(offerId, pid).then(
      (o) => {
        if (!live) return;
        setOffer(o);
        setError(null);
      },
      (e) => {
        if (!live) return;
        if (e instanceof ApiError && (e.status === 404 || e.status === 403 || e.status === 401)) setMissing(true);
        else setError(e instanceof Error ? e.message : "Could not load this offer.");
      },
    );
    return () => {
      live = false;
    };
  }, [offerId, pid, tick]);

  const open = offer?.status === "open" && !done;
  useEffect(() => {
    if (!open) return;
    const id = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(id);
  }, [open]);

  if (missing) return <Notice title="This link is for another phone">{WRONG_PHONE}</Notice>;
  if (error && !offer) return <ErrorBox message={error} onRetry={refresh} />;
  if (!offer) return <Loading rows={2} />;

  if (done === "booked")
    return (
      <Notice title="Booked" pid={pid}>
        Your meeting with {offer.company} is confirmed. It is in your Meetings.
      </Notice>
    );
  if (done === "sent")
    return (
      <Notice title={`Sent to ${offer.company} to confirm`} pid={pid}>
        You will see it in your Meetings as soon as they confirm.
      </Notice>
    );
  if (offer.status === "claimed")
    return (
      <Notice title="You have the spot" pid={pid}>
        Your meeting with {offer.company} is in your Meetings.
      </Notice>
    );
  const expired = offer.status === "expired" || (open && new Date(offer.expires_at).getTime() <= now);
  if (done === "declined" || offer.status === "declined" || expired)
    return <Notice title="This spot went to the next person">{done === "declined" ? "Thanks for letting us know." : "The 15 minutes ran out, or it was passed on."}</Notice>;

  const choice = offerChoice(offer.slots);
  const slots: SpotSlot[] = choice.kind === "pick" ? choice.slots : [];
  const chosen: SpotSlot | undefined = slots[Math.min(pick, slots.length - 1)];

  async function claim() {
    if (!chosen) return;
    setBusy("claim");
    setActionError(null);
    try {
      const intro = await claimOffer(offerId, pid, chosen);
      setDone(intro.meeting?.status === "confirmed" ? "booked" : "sent");
    } catch (e) {
      setActionError(e instanceof ApiError && e.code === "slot_taken" ? "Someone just took that time. Pick another." : e instanceof Error ? e.message : "Could not book this time.");
      refresh(); // an expired offer or a taken slot shows
    } finally {
      setBusy(null);
    }
  }

  async function decline() {
    setBusy("decline");
    setActionError(null);
    try {
      await declineOffer(offerId, pid);
      setDone("declined");
    } catch (e) {
      setActionError(e instanceof Error ? e.message : "Could not pass on this spot.");
    } finally {
      setBusy(null);
    }
  }

  return (
    <div className="mx-auto max-w-md space-y-8">
      <PageTitle title={`A spot freed up with ${offer.company}`}>
        <p>
          Someone cancelled. You have <span className="font-semibold tabular-nums text-ink">{countdownText(offer.expires_at, now)}</span> to take it. Times are Madrid time.
        </p>
      </PageTitle>

      {!chosen ? (
        <p className="text-[15px] text-neutral-600">No time is free at this stand any more.</p>
      ) : (
      <section className="space-y-3">
        <SectionTitle>{slots.length > 1 ? "Pick a time" : "The time"}</SectionTitle>
        <div role="radiogroup" aria-label="Time" className="space-y-2">
          {slots.map((s, n) => (
            <button
              key={`${s.at}|${s.place}`}
              role="radio"
              aria-checked={pick === n}
              onClick={() => setPick(n)}
              className={`flex min-h-12 w-full items-center justify-between gap-3 rounded-lg border px-4 py-2 text-left transition-colors duration-150 ${pick === n ? "border-ink bg-ink text-white" : "border-ink/20 bg-white hover:border-ink/50"}`}
            >
              <span className="font-medium tabular-nums">{slotLabel(s.at, now)}</span>
              <span className={`min-w-0 break-words text-right text-[15px] ${pick === n ? "text-white/80" : "text-neutral-600"}`}>{s.place}</span>
            </button>
          ))}
        </div>
        {/* a company's stand: the place opens the floor plan, as on the Meetings page */}
        <p className="text-[15px] text-neutral-600">
          Where: <StandPlace place={chosen.place} />
        </p>
      </section>
      )}

      {actionError && <ErrorBox message={actionError} />}
      <div className="flex flex-col gap-3 sm:flex-row">
        {chosen && (
          <Button onClick={claim} disabled={busy !== null} className="w-full sm:w-auto">
            {busy === "claim" ? "Booking…" : "Book this time"}
          </Button>
        )}
        <Button variant="secondary" onClick={decline} disabled={busy !== null} className="w-full sm:w-auto">
          {busy === "decline" ? "Passing on…" : "No thanks"}
        </Button>
      </div>
    </div>
  );
}
