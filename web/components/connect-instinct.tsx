"use client";

import { useEffect, useRef, useState, useSyncExternalStore } from "react";
import {
  ApiError,
  createAgentProfile,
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
import { Button, ButtonLink, PageTitle, SectionTitle, TextLink, buttonClass } from "@/components/ui";

// Instinct's WhatsApp number, international format without "+" (for example 34600000000). Read at build time.
const WA_NUMBER = (process.env.NEXT_PUBLIC_INSTINCT_WA_NUMBER || "").replace(/[^0-9]/g, "");
const POLL_MS = 3000;
const FAILS_BEFORE_WARNING = 3;
// The profile this device is waiting on (survives the trip to WhatsApp and back, even if the tab reloads).
const PENDING_KEY = "agent-networking.instinct-pending";

const field =
  "w-full rounded-lg border border-ink/30 bg-white px-3.5 py-2.5 text-base focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink";

export function instinctMessage(url: string): string {
  return `Conéctame al evento Nova. Abre ${url}, rellena mi perfil con lo que sabes de mí (sin nada secreto), envíalo y avísame cuando esté.`;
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

type Step = { kind: "form" } | { kind: "waiting"; profileId: string; agentUrl: string | null };

export function ConnectInstinct({ icon = false }: { icon?: boolean }) {
  const existing = useMyProfileId();
  const [step, setStep] = useState<Step>({ kind: "form" });
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [consent, setConsent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Back from WhatsApp with a reloaded tab: resume waiting for the same profile (its link was shown once, so none here).
  const pending = useSyncExternalStore(noSubscribe, readPending, () => null);
  const resume = step.kind === "form" && pending !== null && pending === existing;

  async function onStart(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (!name.trim()) return setError("Tell us your name.");
    if (!consent) return setError("Tick the box so Instinct can send your profile and your agent can talk to other attendees' agents for you.");
    setBusy(true);
    try {
      const res = await createAgentProfile({ name: name.trim(), email: email.trim() });
      markAgentProfile(res.profileId);
      saveProfileId(res.profileId, res.editToken);
      writePending(res.profileId);
      setStep({ kind: "waiting", profileId: res.profileId, agentUrl: res.agentPageUrl || agentPageFromConnector(res.connectorUrl) });
    } catch (err) {
      setError(
        err instanceof ApiError && err.status === 422 && /email/i.test(err.message)
          ? "That email does not look right."
          : err instanceof Error
            ? err.message
            : "Could not start. Try again.",
      );
    } finally {
      setBusy(false);
    }
  }

  if (step.kind === "waiting") return <Waiting profileId={step.profileId} agentUrl={step.agentUrl} name={name} />;
  if (resume) return <Waiting profileId={pending} agentUrl={null} name="" />;

  return (
    <form onSubmit={onStart} className="max-w-xl space-y-7" noValidate>
      <PageTitle title="Connect with Instinct">
        <p>
          Instinct already knows you. We send it, over WhatsApp, a private link to fill in your profile for this event. You only press Send. Nothing secret is shared.
        </p>
      </PageTitle>
      {existing && (
        <p role="note" className="rounded-lg border border-ink/20 bg-neutral-50 px-3.5 py-3 text-[15px] leading-relaxed">
          You already have a profile on this device. A new one replaces it here: this device would lose the key to the old one. <TextLink href="/me">Open my profile</TextLink> instead?
        </p>
      )}
      <label className="block space-y-1.5">
        <span className="text-[15px] font-medium">Your name</span>
        <input className={field} value={name} onChange={(e) => setName(e.target.value)} autoComplete="name" required />
      </label>
      <label className="block space-y-1.5">
        <span className="text-[15px] font-medium">Email (te enviamos tu brief)</span>
        <input type="email" className={field} value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" inputMode="email" />
      </label>
      <label className="flex min-h-11 cursor-pointer items-start gap-3 text-[15px] leading-snug">
        <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} className="mt-0.5 h-5 w-5 shrink-0 accent-ink" />
        <span>
          Instinct may send my profile to this event, and my agent may talk to other attendees&apos; agents for me with it. The organisers can read those conversations. I can delete my profile, my conversations, my results and my introductions whenever I want, with the Delete button on my profile page.
        </span>
      </label>
      {error && <ErrorBox message={error} />}
      <div className="flex flex-wrap items-center gap-4">
        <Button type="submit" disabled={busy}>
          <InstinctMark icon={icon} />
          {busy ? "Preparing your link…" : "Connect with Instinct"}
        </Button>
        <TextLink href="/join">Or tell us about you instead</TextLink>
      </div>
    </form>
  );
}

type Status = { phase: "waiting" } | { phase: "connected"; card: AgentCard | null };

function Waiting({ profileId, agentUrl, name }: { profileId: string; agentUrl: string | null; name: string }) {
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
          {name ? `${name}, one tap left` : "One tap left"}
        </h1>
        <p className="text-neutral-600">Open WhatsApp and press Send. Instinct fills in your profile and tells you when it is done.</p>
      </div>

      {message ? (
        <section className="space-y-3" aria-label="Message for Instinct">
          {wa ? (
            <a href={wa} target="_blank" rel="noopener noreferrer" className={buttonClass("primary", "w-full sm:w-auto")}>
              <InstinctMark />
              Open WhatsApp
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
      await pasteAgentAnswer(profileId, answer);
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
    <section className="space-y-3" aria-labelledby="planb-h">
      <SectionTitle>
        <span id="planb-h">Instinct can&apos;t open web pages?</span>
      </SectionTitle>
      {!open ? (
        <Button type="button" variant="secondary" onClick={() => setOpen(true)}>
          Copy and paste instead
        </Button>
      ) : (
        <div className="space-y-3">
          <p className="text-[15px] text-neutral-600">Send this prompt to Instinct, then paste its whole answer here.</p>
          <CopyButton text={prompt} label="Copy the prompt" />
          <textarea
            className={`${field} min-h-40 font-mono text-sm`}
            value={answer}
            onChange={(e) => setAnswer(e.target.value)}
            placeholder="Paste Instinct's answer here"
            aria-label="Instinct's answer"
          />
          {error && <ErrorBox message={error} />}
          <Button type="button" onClick={send} disabled={busy || !answer.trim()}>
            {busy ? "Sending…" : "Send profile"}
          </Button>
        </div>
      )}
    </section>
  );
}
