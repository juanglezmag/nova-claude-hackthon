"use client";

import { useEffect, useRef, useState, useSyncExternalStore } from "react";
import {
  ApiError,
  createInstinctProfile,
  getCard,
  getPastePrompt,
  getProfileStatus,
  pasteAgentAnswer,
  progressPath,
  rotateConnector,
  type AgentCard,
} from "@/lib/api";
import { markAgentCardSeen, markAgentProfile } from "@/lib/agent-profile";
import { saveProfileId, useMyProfileId } from "@/lib/my-profile";
import { CopyButton, ReplaceProfile } from "@/components/connect-agent";
import { RunView } from "@/components/run-view";
import { ErrorBox } from "@/components/states";
import { Button, TextLink, buttonClass } from "@/components/ui";

// Instinct's WhatsApp number, international format without "+" (for example 34600000000). Read at build time.
const WA_NUMBER = (process.env.NEXT_PUBLIC_INSTINCT_WA_NUMBER || "").replace(/[^0-9]/g, "");
const POLL_MS = 3000;
const FAILS_BEFORE_WARNING = 3;
// The profile this device is waiting on (survives the trip to WhatsApp and back, even if the tab reloads).
const PENDING_KEY = "agent-networking.instinct-pending";

const field = "field"; // globals.css

/** The terms Instinct's message links to (this site's /terms). */
function termsUrl(): string {
  return typeof window === "undefined" ? "/terms" : `${window.location.origin}/terms`;
}

/** J4: the WhatsApp message the user sends Instinct. Their consent is in their own words, in their own message. */
export function instinctMessage(url: string, terms: string = termsUrl()): string {
  return (
    "Prepara mi perfil para la feria de empleo de Beforehand. " +
    `Abre ${url} y muéstrame el borrador con mi nombre, a qué me dedico, a quién quiero conocer y qué puedo ofrecer. Omite los datos privados. ` +
    `Pídeme permiso antes de publicar mi perfil según las condiciones de ${terms}. Solo envíalo cuando yo lo apruebe. ` +
    "Cuando lo envíes, pásame el enlace «Ver progreso» del recibo: ahí sigo cómo va mi agente."
  );
}

// The fresh link, handed from the button on /join to the waiting screen within this tab (never stored: it is a secret).
type Handoff = { profileId: string; agentUrl: string; event?: string };
let handoff: Handoff | null = null;
const handoffListeners = new Set<() => void>();
function setHandoff(h: Handoff | null) {
  handoff = h;
  handoffListeners.forEach((l) => l());
}
function subscribeHandoff(l: () => void) {
  handoffListeners.add(l);
  return () => handoffListeners.delete(l);
}

/** WhatsApp with the text written: to Instinct's number, or the chat picker when there is none. */
function whatsAppLink(message: string): string {
  return `https://wa.me/${WA_NUMBER}?text=${encodeURIComponent(message)}`;
}

/** The connector token in an agent page URL (/a/<token>), or null. */
function tokenOf(agentUrl: string | null): string | null {
  const m = agentUrl?.match(/\/a\/([^/?#]+)\/?$/);
  return m ? decodeURIComponent(m[1]) : null;
}

/** Agent page URL from a connector URL (same secret): /mcp/a/<t> -> /a/<t>. */
function agentPageFromConnector(connectorUrl: string): string {
  return connectorUrl.replace(/\/mcp\/a\/([^/]+)\/?$/, "/a/$1");
}

function pendingKey(event?: string) {
  return event ? `${PENDING_KEY}.${event}` : PENDING_KEY;
}

function readPending(event?: string): string | null {
  try {
    return localStorage.getItem(pendingKey(event));
  } catch {
    return null;
  }
}

const noSubscribe = () => () => {};

function writePending(pid: string | null, event?: string) {
  try {
    if (pid) localStorage.setItem(pendingKey(event), pid);
    else localStorage.removeItem(pendingKey(event));
  } catch {
    // storage blocked
  }
}

/** Text badge for the button. Instinct is not a partner: only its name, or its icon when one is provided. */
export function InstinctMark({ icon }: { icon?: boolean }) {
  if (icon) {
    // eslint-disable-next-line @next/next/no-img-element
    return <img src="/brands/instinct.png" alt="" aria-hidden className="h-5 w-5" />;
  }
  return (
    <span aria-hidden className="rounded border border-current px-1.5 py-0.5 text-[11px] font-semibold uppercase tracking-wide">
      Instinct
    </span>
  );
}

/** J4/J5: the whole connection in one tap. Creates an empty, anonymous profile, then opens WhatsApp to Instinct with
 * the message already written (it carries the agent page link and requests a draft). Safari iOS only opens a window
 * from the tap itself, not after an await, so the window is opened synchronously in the tap and pointed at wa.me once
 * the profile exists; this page stays behind it as the waiting screen. If the browser blocks the window anyway, the
 * waiting screen's "Open WhatsApp" button is a real link: the next tap opens it. Returns an error, or null. */
async function oneTap(event?: string): Promise<string | null> {
  const tab = window.open("about:blank", "_blank");
  try {
    const res = await createInstinctProfile(event);
    markAgentProfile(res.profileId);
    saveProfileId(res.profileId, res.editToken);
    writePending(res.profileId, event);
    setHandoff({ profileId: res.profileId, agentUrl: res.agentUrl, event });
    if (tab) {
      tab.opener = null;
      tab.location.href = whatsAppLink(instinctMessage(res.agentUrl));
    }
    return null;
  } catch (err) {
    tab?.close();
    return err instanceof ApiError && err.status === 429
      ? "Too many people are connecting right now. Try again in a minute."
      : err instanceof Error
        ? err.message
        : "Could not start. Try again.";
  }
}

/** The Instinct box on /join: the one-tap button, then the live wait (also after a reload, back from WhatsApp). */
export function ConnectInstinct({ icon = false, event }: { icon?: boolean; event?: string }) {
  const existing = useMyProfileId();
  const [replacing, setReplacing] = useState<string | null>(null);
  const fresh = useSyncExternalStore(subscribeHandoff, () => handoff?.event === event ? handoff : null, () => null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Back from WhatsApp with a reloaded tab: resume waiting for the same profile (its link was shown once, so none here).
  const pending = useSyncExternalStore(noSubscribe, () => readPending(event), () => null);
  // The profile that connected on this screen. Connecting clears the handoff (a secret) and the pending mark (for the
  // next visit); the screen keeps showing it, so it lives here, not in either of them.
  const [connected, setConnected] = useState<string | null>(null);

  const following = existing && [fresh?.profileId, pending, connected].includes(existing) ? existing : null;
  if (following)
    return <Waiting key={following} profileId={following} event={event} agentUrl={fresh?.profileId === following ? fresh.agentUrl : null} icon={icon} onConnected={setConnected} />;
  if (existing && replacing !== existing) return <ReplaceProfile onReplace={() => setReplacing(existing)} />;

  async function go() {
    setBusy(true);
    setError(null);
    setError(await oneTap(event));
    setBusy(false);
  }

  return (
    <div className="max-w-xl space-y-7">
      <p className="max-w-[60ch] text-base leading-snug text-neutral-600">
        Open WhatsApp and ask Instinct to draft your profile. Review it there before approving. Once submitted,
        your name and profile become public and your agent starts conversations that organisers can read.{" "}
        <TextLink href="/terms">Terms</TextLink>
      </p>
      {error && <ErrorBox message={error} />}
      <div className="flex flex-wrap items-center gap-4">
        <Button type="button" onClick={go} disabled={busy} aria-busy={busy} className="w-full sm:w-auto">
          <InstinctMark icon={icon} />
          {busy ? "Opening WhatsApp…" : "Connect with Instinct"}
        </Button>
      </div>
    </div>
  );
}

type Status = { phase: "waiting" } | { phase: "connected"; card: AgentCard | null };

function Waiting({
  profileId,
  event,
  agentUrl,
  icon,
  onConnected,
}: {
  profileId: string;
  event?: string;
  agentUrl: string | null;
  icon: boolean;
  onConnected: (profileId: string) => void;
}) {
  const [url, setUrl] = useState(agentUrl);
  const [status, setStatus] = useState<Status>({ phase: "waiting" });
  const [unreachable, setUnreachable] = useState(false);
  const heading = useRef<HTMLHeadingElement>(null);

  useEffect(() => heading.current?.focus(), []);

  useEffect(() => {
    let live = true;
    let fails = 0;
    let timer: ReturnType<typeof setTimeout> | undefined;

    async function tick() {
      if (!live) return;
      try {
        const s = await getProfileStatus(profileId);
        fails = 0;
        if (!live) return;
        setUnreachable(false);
        if (s.connected) {
          // Hold this screen first: writePending(null) and setHandoff(null) below clear what the box above picked it by.
          onConnected(profileId);
          writePending(null, event);
          markAgentCardSeen(profileId);
          let card: AgentCard | null = null;
          try {
            card = await getCard(profileId);
          } catch {
            // the summary is a nicety
          }
          if (handoff?.profileId === profileId) setHandoff(null);
          // The server starts the run when Instinct sends the profile; the run view below follows it (or starts it).
          if (live) setStatus({ phase: "connected", card });
          return;
        }
      } catch {
        if (++fails >= FAILS_BEFORE_WARNING && live) setUnreachable(true);
      }
      if (live) timer = setTimeout(tick, POLL_MS);
    }

    tick();
    return () => {
      live = false;
      clearTimeout(timer);
    };
  }, [profileId, onConnected, event]);

  if (status.phase === "connected") {
    const token = tokenOf(url);
    return (
      <div className="space-y-8">
        <div className="max-w-xl space-y-6">
          <h3 ref={heading} tabIndex={-1} aria-live="polite" className="flex items-center gap-3 font-display text-2xl font-bold leading-[1.05] tracking-tight outline-none">
            <span aria-hidden className="h-4 w-4 shrink-0 rounded-full border-2 border-ink bg-mint" />
            Your profile is ready
          </h3>
          {status.card?.summary && <p className="leading-relaxed">{status.card.summary}</p>}
          <p className="text-sm text-neutral-500">This is your public summary. Follow your agent below.</p>
          {token && (
            <a href={progressPath(token)} data-testid="instinct-progress" className={buttonClass("secondary", "w-full sm:w-auto")}>
              View progress
            </a>
          )}
        </div>
        <RunView pid={profileId} embedded />
      </div>
    );
  }

  const message = url ? instinctMessage(url) : null;

  return (
    <div className="max-w-xl space-y-8">
      <div className="space-y-2">
        <h3 ref={heading} tabIndex={-1} className="font-display text-2xl font-bold leading-[1.05] tracking-tight outline-none">
          Review your draft in WhatsApp
        </h3>
        <p className="text-neutral-600">Send the request to Instinct. Check the draft, approve it there and return here to watch your agent.</p>
      </div>

      {message ? (
        <section className="space-y-3" aria-label="Message for Instinct">
          <a href={whatsAppLink(message)} target="_blank" rel="noopener noreferrer" data-testid="instinct-whatsapp" className={buttonClass("primary", "w-full sm:w-auto")}>
            <InstinctMark icon={icon} />
            Open WhatsApp
          </a>
          <p className="text-[15px] text-neutral-600">{WA_NUMBER ? "Press Send in WhatsApp." : "Pick the Instinct chat and press Send."}</p>
          <details className="text-sm">
            <summary className="cursor-pointer text-neutral-500">See or copy the message</summary>
            <p className="mt-2 whitespace-pre-wrap break-all rounded-lg bg-neutral-100 p-3 text-[14px]">{message}</p>
            <CopyButton text={message} label="Copy the message" className="mt-2" />
          </details>
          <p role="note" className="rounded-lg border border-ink/20 bg-neutral-50 px-3.5 py-3 text-[15px]">
            <strong className="font-medium">The link works like a password</strong> for sending your profile. Send it only to Instinct.
          </p>
        </section>
      ) : (
        <NewLink profileId={profileId} onLink={setUrl} />
      )}

      <section aria-labelledby="wait-h" className="space-y-2 rounded-xl border border-ink p-4">
        <h2 id="wait-h" aria-live="polite" className="flex items-center gap-2.5 font-display text-lg font-bold">
          <span aria-hidden className="h-3 w-3 shrink-0 animate-pulse rounded-full border-2 border-ink bg-white" />
          {unreachable ? "Can't reach the event, retrying…" : "Waiting for Instinct…"}
        </h2>
        <p className="text-[15px] text-neutral-600">This page updates by itself when your profile arrives.</p>
      </section>

      <PlanB profileId={profileId} />
    </div>
  );
}

/** After a reload the link is gone (shown once): get a new one; the old one stops working. */
function NewLink({ profileId, onLink }: { profileId: string; onLink: (url: string) => void }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  async function go() {
    setBusy(true);
    setError(null);
    try {
      onLink(agentPageFromConnector(await rotateConnector(profileId)));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not get a new link.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <section className="space-y-3">
      <p className="text-[15px]">Already sent the message? Just wait here. Need it again? Get a new link (the old one stops working).</p>
      {error && <ErrorBox message={error} />}
      <Button type="button" variant="secondary" onClick={go} disabled={busy}>
        {busy ? "Getting a new link…" : "Get a new link for Instinct"}
      </Button>
    </section>
  );
}

/** Plan B (J1): Instinct cannot open web pages. Copy the prompt to it, paste its answer here. */
function PlanB({ profileId }: { profileId: string }) {
  const [open, setOpen] = useState(false);
  const [prompt, setPrompt] = useState("");
  const [answer, setAnswer] = useState("");
  const [consent, setConsent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open || prompt) return;
    let live = true;
    getPastePrompt("es").then((t) => live && setPrompt(t), () => live && setError("Could not load the prompt. Check your connection."));
    return () => {
      live = false;
    };
  }, [open, prompt]);

  async function send() {
    setBusy(true);
    setError(null);
    try {
      await pasteAgentAnswer(profileId, answer, consent);
      // the waiting box picks up the profile on its next poll
    } catch (e) {
      setError(
        e instanceof ApiError && e.status === 429
          ? "Wait a few seconds and send it again."
          : e instanceof ApiError && e.status === 422
            ? "We could not find a complete profile in that answer. Ask Instinct for the whole JSON and paste it again."
            : e instanceof Error
              ? e.message
              : "Could not send it.",
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <details className="space-y-3" onToggle={(e) => setOpen((e.target as HTMLDetailsElement).open)}>
      <summary className="cursor-pointer text-[15px] text-neutral-600">Instinct can&apos;t open web pages? Copy and paste instead</summary>
      {open && (
        <div className="mt-3 space-y-3">
          <p className="text-[15px] text-neutral-600">Send this prompt to Instinct, then paste its whole answer here.</p>
          <CopyButton text={prompt} label="Copy the prompt" />
          <textarea
            className={`${field} min-h-40 font-mono text-sm`}
            value={answer}
            onChange={(e) => setAnswer(e.target.value)}
            placeholder="Paste Instinct's answer here"
            aria-label="Instinct's answer"
          />
          <label className="flex min-h-11 cursor-pointer items-start gap-3 text-[15px] leading-snug">
            <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} className="mt-0.5 h-5 w-5 shrink-0 accent-ink" />
            <span>
              I agree to publish this profile and let my agent start conversations that organisers can read under the event <TextLink href="/terms">terms</TextLink>.
            </span>
          </label>
          {error && <ErrorBox message={error} />}
          <Button type="button" onClick={send} disabled={busy || !answer.trim() || !consent}>
            {busy ? "Sending…" : "Send profile"}
          </Button>
        </div>
      )}
    </details>
  );
}
