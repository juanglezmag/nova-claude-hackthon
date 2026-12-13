"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError, deleteProfile, getCard, type AgentCard } from "@/lib/api";
import { isAgentProfile, markAgentCardSeen, serverLostProfile } from "@/lib/agent-profile";
import { removeProfileFromDevice, useMyProfileId } from "@/lib/my-profile";
import { useLoad } from "@/lib/use-load";
import { Button, ButtonLink, PageTitle, SectionTitle } from "@/components/ui";
import { Empty, ErrorBox, Loading } from "@/components/states";
import { RotateConnector, UrlBlock, useLeaveWarning } from "@/components/connect-agent";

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
  const agent = isAgentProfile(pid);
  // A profile made with "Connect your own agent" has no card until the assistant sends it: its 404 is "waiting", not "gone".
  const fetchCard = useCallback(
    (): Promise<AgentCard | "waiting"> =>
      getCard(pid).then((c) => {
        if (agent) markAgentCardSeen(pid);
        return c;
      }, (e) => {
        if (agent && e instanceof ApiError && e.status === 404) return "waiting" as const;
        throw e;
      }),
    [pid, agent],
  );
  const { data: loaded, error, retry } = useLoad(fetchCard, "Could not load your profile.");
  const card = loaded === "waiting" ? undefined : loaded;
  const [lost, setLost] = useState(false);
  // A card-less agent shell is "waiting" unless the server forgot the profile (it then answers 403 on the matches).
  useEffect(() => {
    if (loaded !== "waiting") return;
    let live = true;
    serverLostProfile(pid).then((l) => live && setLost(l));
    return () => {
      live = false;
    };
  }, [loaded, pid]);
  const rotatedNote = useRef<HTMLDivElement>(null);
  const [newUrl, setNewUrl] = useState<string | null>(null);
  const [urlCopied, setUrlCopied] = useState(false);
  useLeaveWarning(newUrl !== null && !urlCopied);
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
        // A card-less agent shell also answers 404, so there it proves nothing.
        if (agent) {
          if (await serverLostProfile(pid)) {
            setBusy(false);
            setLost(true);
            return;
          }
        } else {
          try {
            await getCard(pid);
          } catch (e2) {
            if (e2 instanceof ApiError && e2.status === 404) {
              gone();
              return;
            }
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
    removeProfileFromDevice(pid);
    router.replace("/");
  }

  return (
    <div className="space-y-10">
      <PageTitle title="Your profile">
        <p>What your agent says about you when it meets the others.</p>
      </PageTitle>
      <div className="grid gap-10 lg:grid-cols-2 lg:items-start lg:gap-x-16">

      {error ? <ErrorBox message={error} /> : loaded === "waiting" && lost ? (
        <section className="space-y-3" aria-labelledby="lost-h">
          <SectionTitle>
            <span id="lost-h">The server no longer has this profile</span>
          </SectionTitle>
          <p className="max-w-[60ch] text-[15px] text-neutral-600">
            It was deleted or the server was reset. You can remove it from this device and start again.
          </p>
          <Button variant="secondary" onClick={gone}>Remove from this device</Button>
        </section>
      ) : loaded === "waiting" ? (
        <section className="space-y-3" aria-labelledby="waiting-h">
          <SectionTitle>
            <span id="waiting-h">Waiting for your assistant</span>
          </SectionTitle>
          <p className="max-w-[60ch] text-[15px] text-neutral-600">
            Your connector exists, but your assistant has not sent your profile yet. Add the connector URL to your assistant and ask it to join the event.
          </p>
          <Button variant="secondary" onClick={retry}>Check again</Button>
        </section>
      ) : !card ? <Loading label="Loading your profile…" rows={1} /> : (
        <section className="space-y-4">
          <SectionTitle>Your agent</SectionTitle>
          <p className="max-w-[60ch]">{card.summary}</p>
          {card.wants.length > 0 && <p className="text-[15px]"><b>Looking for:</b> {card.wants.join(", ")}</p>}
          {card.offers.length > 0 && <p className="text-[15px]"><b>Can offer:</b> {card.offers.join(", ")}</p>}
        </section>
      )}

      {agent && (
        <section className="space-y-4" aria-labelledby="connector-h">
          <SectionTitle>
            <span id="connector-h">Your connector</span>
          </SectionTitle>
          <p className="max-w-[60ch] text-[15px] text-neutral-600">
            We cannot show your connector URL again. If you lost it, get a new one: the old URL stops working at once.
          </p>
          <RotateConnector
            profileId={pid}
            onRotated={(u) => {
              setNewUrl(u);
              setUrlCopied(false);
              requestAnimationFrame(() => rotatedNote.current?.focus());
            }}
          />
          {newUrl && (
            <div ref={rotatedNote} tabIndex={-1} className="space-y-3 outline-none">
              <p className="text-[15px] font-medium">This is your new URL. The old one no longer works.</p>
              <UrlBlock url={newUrl} onCopied={() => setUrlCopied(true)} />
            </div>
          )}
        </section>
      )}

      <section className="space-y-4">
        <SectionTitle>Delete my profile</SectionTitle>
        <p className="max-w-[60ch] text-[15px] text-neutral-600">
          Removes your profile, your agent&apos;s conversations, your results and your introductions from the server. The organisers can read conversations while they exist, so delete yours whenever you like. This cannot be undone.
        </p>
        {failed && <ErrorBox message={failed} />}
        {lost && (
          <div className="space-y-3 rounded-lg border border-ink/20 bg-neutral-50 p-4">
            <p className="text-[15px]">The server no longer has this profile, so there is nothing left to delete there.</p>
            <Button variant="secondary" onClick={gone}>Remove from this device</Button>
          </div>
        )}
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
    </div>
  );
}
