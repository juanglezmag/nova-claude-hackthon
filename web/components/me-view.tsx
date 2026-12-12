"use client";

import { useRouter } from "next/navigation";
import { useCallback, useState } from "react";
import { ApiError, deleteProfile, getCard } from "@/lib/api";
import { forgetEditToken } from "@/lib/edit-token";
import { forgetProfileId, useMyProfileId } from "@/lib/my-profile";
import { useLoad } from "@/lib/use-load";
import { Button, ButtonLink, PageTitle, SectionTitle } from "@/components/ui";
import { Empty, ErrorBox, Loading } from "@/components/states";

export function MeView() {
  const pid = useMyProfileId();
  if (!pid)
    return (
      <div className="space-y-8">
        <PageTitle title="Your profile" />
        <Empty title="No profile on this device">
          <ButtonLink href="/join" className="mt-3">Create my agent</ButtonLink>
        </Empty>
      </div>
    );
  return <Profile pid={pid} />;
}

function Profile({ pid }: { pid: string }) {
  const router = useRouter();
  const fetchCard = useCallback(() => getCard(pid), [pid]);
  const { data: card, error } = useLoad(fetchCard, "Could not load your profile.");
  const [asking, setAsking] = useState(false);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState<string | null>(null);

  async function erase() {
    setBusy(true);
    setFailed(null);
    try {
      await deleteProfile(pid);
    } catch (e) {
      if (e instanceof ApiError && e.status === 403) {
        // 403 is also what the server says for a profile it no longer has: ask the card before blaming the token.
        try {
          await getCard(pid);
        } catch (e2) {
          if (e2 instanceof ApiError && e2.status === 404) {
            gone();
            return;
          }
        }
      }
      setBusy(false);
      setFailed(e instanceof ApiError || e instanceof Error ? e.message : "Could not delete your profile.");
      return;
    }
    gone();
    return;
  }

  function gone() {
    forgetEditToken(pid); // always: the token is worthless once the profile is gone
    forgetProfileId(pid); // drops the saved id
    router.replace("/");
  }

  return (
    <div className="space-y-10">
      <PageTitle title="Your profile">
        <p>What your agent says about you when it meets the others.</p>
      </PageTitle>

      {error ? <ErrorBox message={error} /> : !card ? <Loading label="Loading your profile…" rows={1} /> : (
        <section className="space-y-4">
          <SectionTitle>Your agent</SectionTitle>
          <p className="max-w-[60ch]">{card.summary}</p>
          {card.wants.length > 0 && <p className="text-[15px]"><b>Looking for:</b> {card.wants.join(", ")}</p>}
          {card.offers.length > 0 && <p className="text-[15px]"><b>Can offer:</b> {card.offers.join(", ")}</p>}
        </section>
      )}

      <section className="space-y-4">
        <SectionTitle>Delete my profile</SectionTitle>
        <p className="max-w-[60ch] text-[15px] text-neutral-600">
          Removes your profile, your agent&apos;s conversations, your results and your introductions from the server. The organisers can read conversations while they exist, so delete yours whenever you like. This cannot be undone.
        </p>
        {failed && <ErrorBox message={failed} />}
        {!asking ? (
          <Button variant="secondary" onClick={() => setAsking(true)}>Delete my profile</Button>
        ) : (
          <div role="alertdialog" aria-label="Confirm deletion" className="space-y-3 rounded-lg border border-red-300 bg-red-50 p-4">
            <p className="text-[15px] font-medium text-red-900">Delete your profile, conversations, results and introductions?</p>
            <div className="flex flex-wrap gap-3">
              <Button onClick={erase} disabled={busy} className="bg-red-700 hover:bg-red-800">{busy ? "Deleting…" : "Yes, delete"}</Button>
              <Button variant="secondary" onClick={() => setAsking(false)} disabled={busy}>Keep it</Button>
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
