"use client";

import { useEffect, useRef, useState, useSyncExternalStore } from "react";
import { useRouter } from "next/navigation";
import {
  ApiError,
  createInstinctProfile,
  getCard,
  getPastePrompt,
  getProfileStatus,
  pasteAgentAnswer,
  rotateConnector,
  startRun,
  type AgentCard,
} from "@/lib/api";
import { markAgentCardSeen, markAgentProfile } from "@/lib/agent-profile";
import { saveProfileId, useMyProfileId } from "@/lib/my-profile";
import { CopyButton } from "@/components/connect-agent";
import { ErrorBox } from "@/components/states";
import { Button, ButtonLink, PageTitle, TextLink, buttonClass } from "@/components/ui";

// Instinct's WhatsApp number, international format without "+" (for example 34600000000). Read at build time.
const WA_NUMBER = (process.env.NEXT_PUBLIC_INSTINCT_WA_NUMBER || "").replace(/[^0-9]/g, "");
const POLL_MS = 3000;
const FAILS_BEFORE_WARNING = 3;
// The profile this device is waiting on (survives the trip to WhatsApp and back, even if the tab reloads).
const PENDING_KEY = "agent-networking.instinct-pending";

const field =
  "w-full rounded-lg border border-ink/30 bg-white px-3.5 py-2.5 text-base focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink";

/** The terms Instinct's message links to (this site's /terms). */
function termsUrl(): string {
  return typeof window === "undefined" ? "/terms" : `${window.location.origin}/terms`;
}

/** J4: the WhatsApp message the user sends Instinct. Their consent is in their own words, in their own message. */
export function instinctMessage(url: string, terms: string = termsUrl()): string {
  return (
    "Únete por mí al evento de networking de Nova (Madrid). " +
    `Acepto compartir mi perfil con el evento según sus condiciones: ${terms}. ` +
    `Abre ${url}, crea mi perfil con lo que ya sabes de mí (nombre, email, a qué me dedico, a quién quiero conocer y qué puedo ofrecer), sin nada privado. ` +
    "Si te falta algo importante, pregúntamelo aquí antes de enviarlo. " +
    "Cuando llegue mi brief a mi correo, resúmemelo por aquí."
  );
}

// The fresh link, handed from the button on /join to the waiting screen within this tab (never stored: it is a secret).
type Handoff = { profileId: string; agentUrl: string };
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

function whatsAppLink(message: string): string | null {
  return WA_NUMBER ? `https://wa.me/${WA_NUMBER}?text=${encodeURIComponent(message)}` : null;
}

/** Agent page URL from a connector URL (same secret): /mcp/a/<t> -> /a/<t>. */
function agentPageFromConnector(connectorUrl: string): string {
  return connectorUrl.replace(/\/mcp\/a\/([^/]+)\/?$/, "/a/$1");
}

function readPending(): string | null {
  try {
    return localStorage.getItem(PENDING_KEY);
  } catch {
    return null;
  }
}

const noSubscribe = () => () => {};

function writePending(pid: string | null) {
  try {
    if (pid) localStorage.setItem(PENDING_KEY, pid);
    else localStorage.removeItem(PENDING_KEY);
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

/** Link to /join/instinct, for the sign-up pages. */
export function InstinctLink({ icon }: { icon?: boolean }) {
  return (
    <ButtonLink href="/join/instinct" variant="secondary" className="w-full sm:w-auto">
      <InstinctMark icon={icon} />
      Connect with Instinct
    </ButtonLink>
  );
}

/** J4: the whole connection in one tap. Creates an empty, anonymous profile, then opens WhatsApp to Instinct with the
 * message already written (it carries the agent page link and the user's consent). Without a WhatsApp number the
 * waiting screen shows the message to copy. Returns an error message, or null when it went on to the waiting screen. */
async function oneTap(goWaiting: () => void): Promise<string | null> {
  // Opened now, inside the tap, so the browser does not block it; pointed at WhatsApp once the link exists.
  const tab = WA_NUMBER ? window.open("about:blank", "_blank") : null;
  try {
    const res = await createInstinctProfile();
    markAgentProfile(res.profileId);
    saveProfileId(res.profileId, res.editToken);
    writePending(res.profileId);
    setHandoff({ profileId: res.profileId, agentUrl: res.agentUrl });
    const wa = whatsAppLink(instinctMessage(res.agentUrl));
    if (tab && wa) {
      tab.opener = null;
      tab.location.href = wa;
    }
    goWaiting();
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

/** The button on /join: one tap and Instinct does the rest. With a profile already on this device it goes to
 * /join/instinct first, which says that a new one replaces it here. */
export function InstinctOneTap({ icon = false, className = "" }: { icon?: boolean; className?: string }) {
  const router = useRouter();
  const existing = useMyProfileId();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function go() {
    if (existing) return router.push("/join/instinct");
    setBusy(true);
    setError(null);
    const e = await oneTap(() => router.push("/join/instinct"));
    setBusy(false);
    setError(e);
  }

  return (
    <div className={className}>
      <button type="button" onClick={go} disabled={busy} aria-busy={busy} className="block w-full text-left disabled:opacity-60">
        <p className="flex items-center gap-2 font-display text-lg font-bold">
          <InstinctMark icon={icon} />
          {busy ? "Opening WhatsApp…" : "Connect with Instinct"}
        </p>
        <p className="text-[15px] text-neutral-600">One tap: Instinct already knows you and fills in your profile on WhatsApp.</p>
      </button>
      {error && (
        <div className="mt-3">
          <ErrorBox message={error} />
        </div>
      )}
    </div>
  );
}

/** /join/instinct: the waiting screen after the tap; on a direct visit, the same one-tap button. */
export function ConnectInstinct({ icon = false }: { icon?: boolean }) {
  const existing = useMyProfileId();
  const fresh = useSyncExternalStore(subscribeHandoff, () => handoff, () => null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Back from WhatsApp with a reloaded tab: resume waiting for the same profile (its link was shown once, so none here).
  const pending = useSyncExternalStore(noSubscribe, readPending, () => null);

  if (fresh) return <Waiting profileId={fresh.profileId} agentUrl={fresh.agentUrl} />;
  if (pending !== null && pending === existing) return <Waiting profileId={pending} agentUrl={null} />;

  async function go() {
    setBusy(true);
    setError(null);
    setError(await oneTap(() => {}));
    setBusy(false);
  }

  return (
    <div className="max-w-xl space-y-7">
      <PageTitle title="Connect with Instinct">
        <p>
          Instinct already knows you. One tap opens WhatsApp with a message for it: press Send and Instinct fills in your profile for this event. Nothing to type here. Nothing private is shared.{" "}
          <TextLink href="/terms">Terms</TextLink>
        </p>
      </PageTitle>
      {existing && (
        <p role="note" className="rounded-lg border border-ink/20 bg-neutral-50 px-3.5 py-3 text-[15px] leading-relaxed">
          You already have a profile on this device. A new one replaces it here: this device would lose the key to the old one. <TextLink href="/me">Open my profile</TextLink> instead?
        </p>
      )}
      {error && <ErrorBox message={error} />}
      <div className="flex flex-wrap items-center gap-4">
        <Button type="button" onClick={go} disabled={busy}>
          <InstinctMark icon={icon} />
          {busy ? "Opening WhatsApp…" : "Connect with Instinct"}
        </Button>
        <TextLink href="/join">Or tell us about you instead</TextLink>
      </div>
    </div>
  );
}

type Status = { phase: "waiting" } | { phase: "connected"; card: AgentCard | null };

function Waiting({ profileId, agentUrl }: { profileId: string; agentUrl: string | null }) {
  const [url, setUrl] = useState(agentUrl);
  const [status, setStatus] = useState<Status>({ phase: "waiting" });
  const [unreachable, setUnreachable] = useState(false);
  const [runError, setRunError] = useState<string | null>(null);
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
          writePending(null);
          markAgentCardSeen(profileId);
          let card: AgentCard | null = null;
          try {
            card = await getCard(profileId);
          } catch {
            // the summary is a nicety
          }
          setHandoff(null);
          if (!s.runId) {
            // the server starts the run when Instinct sends the profile; start it here if it could not
            startRun(profileId).catch((e) => live && setRunError(e instanceof Error ? e.message : "Could not start the run."));
          }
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
  }, [profileId]);

  if (status.phase === "connected")
    return (
      <div className="max-w-xl space-y-6">
        <h1 ref={heading} tabIndex={-1} aria-live="polite" className="flex items-center gap-3 font-display text-[32px] font-bold leading-[1.05] tracking-tight outline-none sm:text-[40px]">
          <span aria-hidden className="h-4 w-4 shrink-0 rounded-full border-2 border-ink bg-mint" />
          Connected via Instinct
        </h1>
        {status.card?.summary && <p className="leading-relaxed">{status.card.summary}</p>}
        <p className="text-sm text-neutral-500">This is the public summary other agents will see. Your agent is meeting people now.</p>
        {runError && <ErrorBox message={runError} />}
        <ButtonLink href={`/run/${profileId}`} className="w-full sm:w-auto">
          Watch the run
        </ButtonLink>
      </div>
    );

  const message = url ? instinctMessage(url) : null;
  const wa = message ? whatsAppLink(message) : null;

  return (
    <div className="max-w-xl space-y-8">
      <div className="space-y-2">
        <h1 ref={heading} tabIndex={-1} className="font-display text-[32px] font-bold leading-[1.05] tracking-tight outline-none sm:text-[40px]">
          Pulsa Enviar en WhatsApp. Instinct se encarga del resto.
        </h1>
        <p className="text-neutral-600">Instinct fills in your profile with what it knows about you, asks you on WhatsApp only what is missing, and tells you when you are in.</p>
      </div>

      {message ? (
        <section className="space-y-3" aria-label="Message for Instinct">
          {wa ? (
            <a href={wa} target="_blank" rel="noopener noreferrer" className={buttonClass("primary", "w-full sm:w-auto")}>
              <InstinctMark />
              WhatsApp didn&apos;t open? Open it
            </a>
          ) : (
            <p className="text-[15px]">Send this message to Instinct:</p>
          )}
          <details className="text-sm" open={!wa}>
            <summary className="cursor-pointer text-neutral-500">{wa ? "See the message" : "The message"}</summary>
            <p className="mt-2 whitespace-pre-wrap break-all rounded-lg bg-neutral-100 p-3 text-[14px]">{message}</p>
          </details>
          <CopyButton text={message} label="Copy the message" className="w-full sm:w-auto" />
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
      await pasteAgentAnswer(profileId, answer, true);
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
              I agree to share this profile with the event under its <TextLink href="/terms">terms</TextLink>.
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
