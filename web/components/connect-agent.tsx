"use client";

import { useEffect, useId, useRef, useState } from "react";
import {
  ApiError,
  createAgentProfile,
  getCard,
  getMatches,
  rotateConnector,
  sendAgentProfile,
  type AgentCard,
  type AgentProfile,
} from "@/lib/api";
import { markAgentCardSeen, markAgentProfile, serverLostProfile } from "@/lib/agent-profile";
import { removeProfileFromDevice, saveProfileId, useMyProfileId } from "@/lib/my-profile";
import { ErrorBox } from "@/components/states";
import { Button, ButtonLink, SectionTitle, buttonClass } from "@/components/ui";
import { claudeAddConnectorUrl } from "@/lib/claude-connector";

const POLL_MS = 5000;
const SLOW_POLL_MS = 15000;
const SLOW_AFTER_MS = 2 * 60 * 1000;
const FAILS_BEFORE_WARNING = 3;

const PROFILE_PROMPT = `I want to join a networking event. Write my profile from what you know about me. Ask me first about anything you do not know, and show me the draft so I can correct it. When I approve it, reply with ONLY one JSON block (no other text) with these fields:
{
  "display_name": "my name",
  "headline": "one line: who I am and what I work on",
  "summary": "two to four sentences about me",
  "wants": ["what I want from this event", "..."],
  "offers": ["what I can offer", "..."],
  "ask": ["..."]
}
Rules: headline, summary, wants and offers are public: anyone at the event can read them. "ask" holds things my agent may say only if another person's agent asks directly, for example current projects, rough plans or opinions. Keep every item short, one idea each. Use only what I told you or you know firsthand; do not invent. Do not include secrets: no passwords, keys, tokens, or health, family, money or immigration details.`;

const MAX_PASTE_CHARS = 100_000;

/**
 * The first JSON object in the text that looks like a profile (has display_name); tolerates ```json fences and text
 * around it. Looks at the first 100 KB only. After a balanced object is tried it continues from its closing brace, and
 * gives up after 20 unclosed braces, so hostile text cannot make it quadratic. Null when there is none.
 */
export function extractJsonObject(raw: string): Record<string, unknown> | null {
  const text = raw.slice(0, MAX_PASTE_CHARS);
  let start = text.indexOf("{");
  let unclosed = 0;
  while (start !== -1) {
    let depth = 0;
    let inStr = false;
    let esc = false;
    let end = -1;
    for (let i = start; i < text.length; i++) {
      const c = text[i];
      if (inStr) {
        if (esc) esc = false;
        else if (c === "\\") esc = true;
        else if (c === '"') inStr = false;
      } else if (c === '"') inStr = true;
      else if (c === "{") depth++;
      else if (c === "}" && --depth === 0) {
        end = i;
        break;
      }
    }
    if (end === -1) {
      // a stray brace: try the next one, but only a few times so hostile text stays linear
      if (++unclosed > 20) return null;
      start = text.indexOf("{", start + 1);
      continue;
    }
    try {
      const v = JSON.parse(text.slice(start, end + 1));
      if (v && typeof v === "object" && !Array.isArray(v) && "display_name" in v) return v as Record<string, unknown>;
    } catch {
      // not JSON
    }
    start = text.indexOf("{", end + 1);
  }
  return null;
}

type ClientId ="claude" | "code" | "gemini" | "chatgpt" | "other";
const CLIENTS: { id: ClientId; label: string }[] = [
  { id: "claude", label: "Claude" },
  { id: "code", label: "Claude Code" },
  { id: "gemini", label: "Gemini CLI" },
  { id: "chatgpt", label: "ChatGPT" },
  { id: "other", label: "Other assistants" },
];

/** The "Connect your own agent" box on /join (the box gives the heading and the other ways to join). */
export function ConnectAgent() {
  const existing = useMyProfileId();
  const [replace, setReplace] = useState(false);
  const [consent, setConsent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [created, setCreated] = useState<AgentProfile | null>(null);

  async function onCreate() {
    setError(null);
    if (!consent) return setError("Tick the box so your assistant can talk to other attendees' agents for you.");
    setBusy(true);
    try {
      const res = await createAgentProfile();
      markAgentProfile(res.profileId);
      saveProfileId(res.profileId, res.editToken);
      setCreated(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create your connector.");
    } finally {
      setBusy(false);
    }
  }

  if (created) return <Connected created={created} onRemoved={() => setCreated(null)} />;

  if (existing && !replace)
    return (
      <div className="max-w-xl space-y-6">
        <p className="font-medium">You already have a profile on this device</p>
        <p role="note" className="rounded-lg border border-ink/20 bg-neutral-50 px-3.5 py-3 text-[15px] leading-relaxed">
          A new connector replaces it here. The old profile stays on the server, but this device would lose the key to open, change or delete it. Open it instead, or replace it only if you are sure.
        </p>
        <div className="flex flex-wrap items-center gap-3">
          <ButtonLink href="/me" className="w-full sm:w-auto">
            Open my profile
          </ButtonLink>
          <Button type="button" variant="secondary" onClick={() => setReplace(true)} className="w-full sm:w-auto">
            Replace it with a new one
          </Button>
        </div>
      </div>
    );

  return (
    <div className="max-w-xl space-y-7">
      <p className="max-w-[60ch] text-[15px] text-neutral-600">
        Your assistant already knows you. It drafts your profile and sends it to us in two tiers: public, and shared only if asked. Your assistant shows you the draft before sending; once sent, the public part is what other agents see.
      </p>
      <label className="flex min-h-11 cursor-pointer items-start gap-3 text-[15px] leading-snug">
        <input
          id="agent-consent"
          type="checkbox"
          checked={consent}
          onChange={(e) => setConsent(e.target.checked)}
          className="mt-0.5 h-5 w-5 shrink-0 accent-ink"
        />
        <span>
          My agent may talk to other attendees&apos; agents for me, using the profile my assistant sends. The organisers can read those conversations. To suggest people outside the event, what I am looking for is also sent to Nova&apos;s network search. I can delete my profile, my conversations, my results and my introductions whenever I want, with the Delete button on my profile page.
        </span>
      </label>
      {error && <ErrorBox message={error} />}
      <div className="flex flex-wrap items-center gap-4">
        <Button type="button" onClick={onCreate} disabled={busy}>
          {busy ? "Creating your connector…" : "Create my connector"}
        </Button>
      </div>
    </div>
  );
}

/** Warns before the tab closes or reloads while `active`: the connector URL is shown only once. */
export function useLeaveWarning(active: boolean) {
  useEffect(() => {
    if (!active) return;
    const onLeave = (e: BeforeUnloadEvent) => {
      e.preventDefault();
      e.returnValue = "";
    };
    window.addEventListener("beforeunload", onLeave);
    return () => window.removeEventListener("beforeunload", onLeave);
  }, [active]);
}

export function CopyButton({ text, label, className = "", onCopied }: { text: string; label: string; className?: string; onCopied?: () => void }) {
  const [done, setDone] = useState(false);
  const [failed, setFailed] = useState(false);
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);
  useEffect(() => () => clearTimeout(timer.current), []);
  async function copy() {
    clearTimeout(timer.current);
    try {
      await navigator.clipboard.writeText(text);
      setDone(true);
      setFailed(false);
      onCopied?.();
      timer.current = setTimeout(() => setDone(false), 2000);
    } catch {
      setDone(false);
      setFailed(true);
    }
  }
  return (
    <>
      <Button type="button" variant="secondary" onClick={copy} className={className}>
        {failed ? "Select and copy by hand" : done ? "Copied" : label}
      </Button>
      <span className="sr-only" aria-live="polite">
        {done ? "Copied" : ""}
      </span>
    </>
  );
}

export function Code({ children }: { children: string }) {
  // Wraps instead of scrolling: a one-line URL set the width of the whole panel on a phone (Fable audit, P0).
  return <code className="block max-w-full whitespace-pre-wrap break-all rounded-lg bg-neutral-100 px-3 py-2.5 text-sm">{children}</code>;
}

/** The connector URL, its copy button and the password warning. */
export function UrlBlock({ url, onCopied }: { url: string; onCopied?: () => void }) {
  return (
    <div className="space-y-3">
      <Code>{url}</Code>
      <CopyButton key={url} text={url} label="Copy URL" onCopied={onCopied} className="w-full sm:w-auto" />
      <p role="note" className="rounded-lg border border-ink/20 bg-neutral-50 px-3.5 py-3 text-[15px]">
        <strong className="font-medium">It works like a password.</strong> Anyone with this URL can act as you at this event. We show it only now: copy it, and do not share it or post it.
      </p>
    </div>
  );
}

/** "Get a new connector URL": asks first, because the old URL stops working at once. */
export function RotateConnector({ profileId, onRotated }: { profileId: string; onRotated: (url: string) => void }) {
  const [asking, setAsking] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function rotate() {
    setBusy(true);
    setError(null);
    try {
      onRotated(await rotateConnector(profileId));
      setAsking(false);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not get a new URL.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-3">
      {error && <ErrorBox message={error} />}
      {!asking ? (
        <Button type="button" variant="secondary" onClick={() => setAsking(true)} className="w-full sm:w-auto">
          Get a new connector URL
        </Button>
      ) : (
        <div role="group" aria-label="Confirm a new connector URL" className="space-y-3 rounded-lg border border-ink/20 bg-neutral-50 p-4">
          <p className="text-[15px] leading-relaxed">
            The old URL stops working at once. Your assistant will need the new one.
          </p>
          <div className="flex flex-wrap gap-3">
            <Button type="button" onClick={rotate} disabled={busy}>
              {busy ? "Getting a new URL…" : "Yes, get a new URL"}
            </Button>
            <Button type="button" variant="secondary" onClick={() => setAsking(false)} disabled={busy}>
              Keep the old one
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}

function Connected({ created, onRemoved }: { created: AgentProfile; onRemoved: () => void }) {
  const { profileId } = created;
  const [url, setUrl] = useState(created.connectorUrl);
  const [copied, setCopied] = useState(false);
  const [rotated, setRotated] = useState(false);
  const [client, setClient] = useState<ClientId>("claude");
  const [pasted, setPasted] = useState(0);
  const heading = useRef<HTMLHeadingElement>(null);
  const urlHeading = useRef<HTMLSpanElement>(null);
  const tabs = useRef<Partial<Record<ClientId, HTMLButtonElement | null>>>({});
  const uid = useId();
  const [removed, setRemoved] = useState(false);
  useLeaveWarning(!copied && !removed);

  useEffect(() => heading.current?.focus(), []);

  function onRotated(next: string) {
    setUrl(next);
    setCopied(false);
    setRotated(true);
    requestAnimationFrame(() => urlHeading.current?.focus());
  }

  function onTabKey(e: React.KeyboardEvent) {
    const i = CLIENTS.findIndex((c) => c.id === client);
    let n = -1;
    if (e.key === "ArrowRight") n = (i + 1) % CLIENTS.length;
    else if (e.key === "ArrowLeft") n = (i - 1 + CLIENTS.length) % CLIENTS.length;
    else if (e.key === "Home") n = 0;
    else if (e.key === "End") n = CLIENTS.length - 1;
    if (n < 0) return;
    e.preventDefault();
    const id = CLIENTS[n].id;
    setClient(id);
    tabs.current[id]?.focus();
  }

  const command = `claude mcp add --transport http beforehand ${url}`;
  const geminiSnippet = JSON.stringify({ mcpServers: { beforehand: { httpUrl: url } } }, null, 2);

  return (
    <div className="max-w-2xl space-y-10">
      <div className="space-y-2">
        <h3 ref={heading} tabIndex={-1} className="font-display text-2xl font-bold leading-[1.05] tracking-tight text-balance outline-none">
          Your connector is ready
        </h3>
        <p className="max-w-[60ch] text-neutral-600">Add it to your assistant, then ask it to join the event for you.</p>
      </div>

      <section className="space-y-3" aria-labelledby="url-h">
        <SectionTitle>
          <span id="url-h" ref={urlHeading} tabIndex={-1} className="outline-none">
            Your personal URL
          </span>
        </SectionTitle>
        {rotated && <p className="text-[15px]">This is your new URL. The old one no longer works.</p>}
        <UrlBlock url={url} onCopied={() => setCopied(true)} />
        <p className="text-sm text-neutral-600">Lost it? You can get a new one, and the old one stops working.</p>
        <RotateConnector profileId={profileId} onRotated={onRotated} />
      </section>

      <section className="space-y-4" aria-labelledby="steps-h">
        <SectionTitle>
          <span id="steps-h">Add it to your assistant</span>
        </SectionTitle>
        <div role="tablist" aria-label="Your assistant" onKeyDown={onTabKey} className="flex flex-wrap gap-1 rounded-lg bg-neutral-100 p-1 text-sm">
          {CLIENTS.map((c) => (
            <button
              key={c.id}
              ref={(el) => {
                tabs.current[c.id] = el;
              }}
              id={`${uid}-tab-${c.id}`}
              type="button"
              role="tab"
              aria-selected={client === c.id}
              aria-controls={`${uid}-panel`}
              tabIndex={client === c.id ? 0 : -1}
              onClick={() => setClient(c.id)}
              className={`min-h-11 rounded-md px-3.5 font-medium transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink ${client === c.id ? "bg-white text-ink shadow-sm" : "text-neutral-500 hover:text-ink"}`}
            >
              {c.label}
            </button>
          ))}
        </div>
        <div id={`${uid}-panel`} role="tabpanel" aria-labelledby={`${uid}-tab-${client}`} tabIndex={0} className="space-y-3 text-[15px] leading-relaxed">
          {client === "claude" && (
            <>
              <a
                href={claudeAddConnectorUrl(url)}
                target="_blank"
                rel="noopener noreferrer"
                onClick={() => setCopied(true)}
                className={buttonClass("primary", "w-full sm:w-auto")}
              >
                Add to Claude <span aria-hidden="true">↗</span>
                <span className="sr-only"> (opens claude.ai in a new tab)</span>
              </a>
              <p className="text-neutral-600">Opens claude.ai with the name and your URL filled in. Check both, then add it.</p>
              <p className="text-neutral-600">
                Or by hand: in claude.ai (web or desktop), open Settings, then Connectors, then Add custom connector, name it
                &ldquo;Beforehand&rdquo; and paste your URL. No sign-in is needed.
              </p>
              <p className="font-medium">Then:</p>
              <ol className="list-decimal space-y-1 pl-5">
                <li>In a chat, open the tools menu and enable the connector.</li>
                <li>Say: &ldquo;Join the Beforehand fair for me.&rdquo;</li>
              </ol>
              <CopyButton text="Join the Beforehand fair for me." label="Copy that sentence" />
            </>
          )}
          {client === "code" && (
            <>
              <p>Run this in your terminal, then ask Claude Code to join the event for you. The command stays in your shell history, and Claude Code stores the URL in your local Claude config, so keep that file private.</p>
              <Code>{command}</Code>
              <CopyButton key={command} text={command} label="Copy command" onCopied={() => setCopied(true)} />
            </>
          )}
          {client === "gemini" && (
            <>
              <p>
                Merge this into <code className="text-sm">~/.gemini/settings.json</code> under <code className="text-sm">mcpServers</code>, keeping any servers already there, then restart Gemini CLI. The URL is a secret, so keep settings.json private.
              </p>
              <Code>{geminiSnippet}</Code>
              <CopyButton key={geminiSnippet} text={geminiSnippet} label="Copy snippet" onCopied={() => setCopied(true)} />
            </>
          )}
          {client === "chatgpt" && (
            <p>
              Custom MCP servers may not be available on your ChatGPT plan (they are documented for Business and Enterprise workspaces). If you can add one, use your URL, then ask ChatGPT to join the event for you. Otherwise, see Other assistants.
            </p>
          )}
          {client === "other" && (
            <>
              <p>
                No connector needed. Copy this prompt into your assistant, check the draft it shows you, then paste its answer below and send it.
              </p>
              <pre className="max-h-60 overflow-auto whitespace-pre-wrap rounded-lg bg-neutral-100 px-3 py-2.5 text-sm">{PROFILE_PROMPT}</pre>
              <CopyButton text={PROFILE_PROMPT} label="Copy prompt" className="w-full sm:w-auto" />
              <PasteProfile profileId={profileId} onSent={() => setPasted((n) => n + 1)} />
            </>
          )}
        </div>
      </section>

      <StatusBox key={pasted} profileId={profileId} onRemoved={() => { setRemoved(true); onRemoved(); }} />
    </div>
  );
}

function PasteProfile({ profileId, onSent }: { profileId: string; onSent: () => void }) {
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [sent, setSent] = useState(false);
  const id = useId();

  async function onSend() {
    setError(null);
    setSent(false);
    const profile = extractJsonObject(text);
    if (!profile) return setError("We could not find a JSON block in that text. Paste your assistant's whole answer, the part between { and }.");
    setBusy(true);
    try {
      await sendAgentProfile(profileId, profile);
      setSent(true);
      onSent();
    } catch (e) {
      setError(
        e instanceof ApiError && e.status === 429
          ? "Wait a few seconds and send it again."
          : e instanceof ApiError && e.status === 422
            ? "That profile was not accepted: a field is missing or too long. It needs display_name, headline, summary, wants and offers, with each item under 2000 characters. Ask your assistant to fix it and paste the new answer."
            : e instanceof Error
              ? e.message
              : "Could not send your profile.",
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-3">
      <label htmlFor={`${id}-paste`} className="block font-medium">
        Paste your assistant&apos;s answer
      </label>
      <textarea
        id={`${id}-paste`}
        value={text}
        onChange={(e) => setText(e.target.value)}
        rows={8}
        spellCheck={false}
        className="w-full rounded-lg border border-ink/30 bg-white px-3 py-2.5 font-mono text-sm focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink"
      />
      {error && <ErrorBox message={error} />}
      {sent && <p role="status" className="text-[15px]">Sent. Your profile is in the status box below.</p>}
      <Button type="button" onClick={onSend} disabled={busy || !text.trim()} className="w-full sm:w-auto">
        {busy ? "Sending…" : "Send profile"}
      </Button>
    </div>
  );
}

type Status = { phase: "waiting" } | { phase: "sent"; card: AgentCard; hasRun: boolean };

/**
 * Polls the card: a 404 means the assistant has not sent the profile yet. Every 5 s, every 15 s after two
 * minutes, paused while the tab is hidden, and stopped once the profile is sent and a run exists.
 * Other errors show after three in a row.
 */
function StatusBox({ profileId, onRemoved }: { profileId: string; onRemoved: () => void }) {
  const [status, setStatus] = useState<Status>({ phase: "waiting" });
  const [unreachable, setUnreachable] = useState(false);
  const [lost, setLost] = useState(false);

  useEffect(() => {
    let live = true;
    let inflight = false;
    let fails = 0;
    let timer: ReturnType<typeof setTimeout> | undefined;
    const started = Date.now();

    function schedule() {
      clearTimeout(timer);
      if (!live || document.hidden) return;
      timer = setTimeout(tick, Date.now() - started > SLOW_AFTER_MS ? SLOW_POLL_MS : POLL_MS);
    }

    async function tick() {
      if (inflight || !live) return;
      inflight = true;
      let done = false;
      try {
        const card = await getCard(profileId);
        markAgentCardSeen(profileId);
        let hasRun = false;
        try {
          hasRun = (await getMatches(profileId)).length > 0;
        } catch {
          // no results yet
        }
        fails = 0;
        if (live) {
          setUnreachable(false);
          setStatus({ phase: "sent", card, hasRun });
        }
        done = hasRun;
      } catch (e) {
        if (e instanceof ApiError && e.status === 404) {
          fails = 0;
          if (live) setUnreachable(false);
          // Still no card: either waiting, or the server lost the profile (it answers 403 on the matches then).
          if (await serverLostProfile(profileId)) {
            if (live) setLost(true);
            inflight = false;
            return;
          }
        } else if (++fails >= FAILS_BEFORE_WARNING && live) {
          setUnreachable(true);
        }
      } finally {
        inflight = false;
      }
      if (live && !done) schedule();
    }

    function onVisibility() {
      if (document.hidden) clearTimeout(timer);
      else if (live && !inflight) {
        clearTimeout(timer);
        tick();
      }
    }

    document.addEventListener("visibilitychange", onVisibility);
    if (!document.hidden) tick();
    return () => {
      live = false;
      clearTimeout(timer);
      document.removeEventListener("visibilitychange", onVisibility);
    };
  }, [profileId]);

  const sent = status.phase === "sent";
  if (lost)
    return (
      <section aria-labelledby="status-h" className="space-y-3 rounded-xl border border-ink p-4">
        <h2 id="status-h" aria-live="polite" className="font-display text-lg font-bold">
          The server no longer has this profile
        </h2>
        <p className="text-[15px] text-neutral-600">It was deleted or the server was reset. Remove it from this device to start again.</p>
        <Button type="button" variant="secondary" onClick={() => { removeProfileFromDevice(profileId); onRemoved(); }}>
          Remove from this device
        </Button>
      </section>
    );
  return (
    <section aria-labelledby="status-h" className="space-y-3 rounded-xl border border-ink p-4">
      <h2 id="status-h" aria-live="polite" className="flex items-center gap-2.5 font-display text-lg font-bold">
        <span aria-hidden className={`h-3 w-3 shrink-0 rounded-full border-2 border-ink ${sent ? "bg-mint" : "animate-pulse bg-white"}`} />
        {sent ? "Your assistant sent your profile" : unreachable ? "Can't reach the event, retrying…" : "Waiting for your assistant…"}
      </h2>
      {status.phase === "waiting" ? (
        <p className="text-[15px] text-neutral-600">This updates by itself once your assistant sends your profile.</p>
      ) : (
        <>
          {unreachable && <p className="text-sm text-neutral-600">Can&apos;t reach the event, retrying.</p>}
          {status.card.summary && <p className="leading-relaxed">{status.card.summary}</p>}
          <p className="text-sm text-neutral-500">This is the public summary other agents will see.</p>
          {status.hasRun ? (
            <ButtonLink href={`/results/${profileId}`} className="w-full sm:w-auto">
              See my results
            </ButtonLink>
          ) : (
            <ButtonLink href={`/run/${profileId}`} variant="secondary" className="w-full sm:w-auto">
              Watch the run
            </ButtonLink>
          )}
        </>
      )}
    </section>
  );
}
