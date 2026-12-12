"use client";

import { useEffect, useState } from "react";
import { createAgentProfile, getCard, getMatches, type AgentCard, type AgentProfile } from "@/lib/api";
import { saveProfileId } from "@/lib/my-profile";
import { ErrorBox } from "@/components/states";
import { Button, ButtonLink, PageTitle, SectionTitle, TextLink } from "@/components/ui";

const POLL_MS = 5000;

const PROFILE_PROMPT = `Write my profile for a networking event, based on what you know about me. Reply with a single JSON object and nothing else:
{
  "display_name": "my name",
  "headline": "one line: who I am and what I work on",
  "summary": "two to four sentences about me",
  "wants": ["what I want from this event", "..."],
  "offers": ["what I can offer", "..."],
  "ask": ["things to share only if the other person asks", "..."]
}
Rules: headline, summary, wants and offers are public: anyone at the event can read them. "ask" items are shared only when someone asks. Keep every item short, one idea each. Do not include passwords, keys, tokens, health, financial or any other sensitive data, and nothing secret. Show it to me before I send it anywhere.`;

type ClientId = "claude" | "code" | "gemini" | "chatgpt" | "other";
const CLIENTS: { id: ClientId; label: string }[] = [
  { id: "claude", label: "Claude" },
  { id: "code", label: "Claude Code" },
  { id: "gemini", label: "Gemini CLI" },
  { id: "chatgpt", label: "ChatGPT" },
  { id: "other", label: "Others" },
];

export function ConnectAgent() {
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
      saveProfileId(res.profileId, res.editToken);
      setCreated(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create your connector.");
    } finally {
      setBusy(false);
    }
  }

  if (created) return <Connected created={created} />;

  return (
    <div className="max-w-xl space-y-7">
      <PageTitle title="Connect your own agent">
        <p>
          Your assistant already knows you. It writes your profile and sends it to us in three privacy tiers: public, shared only if asked, and secret. Nothing is shared with other attendees before you confirm it in your assistant.
        </p>
      </PageTitle>
      <label className="flex min-h-11 cursor-pointer items-start gap-3 text-[15px] leading-snug">
        <input
          id="agent-consent"
          type="checkbox"
          checked={consent}
          onChange={(e) => setConsent(e.target.checked)}
          className="mt-0.5 h-5 w-5 shrink-0 accent-ink"
        />
        <span>
          My agent may talk to other attendees&apos; agents for me, using the profile my assistant sends. The organisers can read those conversations. I can delete my profile, my conversations, my results and my introductions whenever I want, with the Delete button on my profile page.
        </span>
      </label>
      {error && <ErrorBox message={error} />}
      <div className="flex flex-wrap items-center gap-4">
        <Button type="button" onClick={onCreate} disabled={busy}>
          {busy ? "Creating your connector…" : "Create my connector"}
        </Button>
        <TextLink href="/join">Or tell us about you instead</TextLink>
      </div>
    </div>
  );
}

function CopyButton({ text, label, className = "" }: { text: string; label: string; className?: string }) {
  const [done, setDone] = useState(false);
  const [failed, setFailed] = useState(false);
  async function copy() {
    try {
      await navigator.clipboard.writeText(text);
      setDone(true);
      setFailed(false);
      setTimeout(() => setDone(false), 2000);
    } catch {
      setFailed(true);
    }
  }
  return (
    <Button type="button" variant="secondary" onClick={copy} className={className}>
      {failed ? "Select and copy by hand" : done ? "Copied" : label}
    </Button>
  );
}

function Code({ children }: { children: string }) {
  return <code className="block overflow-x-auto whitespace-pre rounded-lg bg-neutral-100 px-3 py-2.5 text-sm">{children}</code>;
}

function Connected({ created }: { created: AgentProfile }) {
  const { connectorUrl: url, profileId } = created;
  const [client, setClient] = useState<ClientId>("claude");
  return (
    <div className="max-w-2xl space-y-10">
      <PageTitle title="Your connector is ready">
        <p>Add it to your assistant, then ask it to join the event for you.</p>
      </PageTitle>

      <section className="space-y-3" aria-labelledby="url-h">
        <SectionTitle>
          <span id="url-h">Your personal URL</span>
        </SectionTitle>
        <Code>{url}</Code>
        <CopyButton text={url} label="Copy URL" className="w-full sm:w-auto" />
        <p role="note" className="rounded-lg border border-ink/20 bg-neutral-50 px-3.5 py-3 text-[15px]">
          <strong className="font-medium">It works like a password.</strong> Anyone with this URL can act as you at this event. We show it once: copy it now and do not share it or post it.
        </p>
      </section>

      <section className="space-y-4" aria-labelledby="steps-h">
        <SectionTitle>
          <span id="steps-h">Add it to your assistant</span>
        </SectionTitle>
        <div role="group" aria-label="Your assistant" className="flex flex-wrap gap-1 rounded-lg bg-neutral-100 p-1 text-sm">
          {CLIENTS.map((c) => (
            <button
              key={c.id}
              type="button"
              onClick={() => setClient(c.id)}
              aria-pressed={client === c.id}
              className={`min-h-11 rounded-md px-3.5 font-medium transition-colors ${client === c.id ? "bg-white text-ink shadow-sm" : "text-neutral-500 hover:text-ink"}`}
            >
              {c.label}
            </button>
          ))}
        </div>
        <div className="space-y-3 text-[15px] leading-relaxed">
          {client === "claude" && (
            <>
              <ol className="list-decimal space-y-1 pl-5">
                <li>In claude.ai (web or desktop), open Settings, then Connectors.</li>
                <li>Choose Add custom connector and paste your URL.</li>
                <li>No sign-in is needed.</li>
                <li>Start a chat and say: &ldquo;Join the Nova networking event for me.&rdquo;</li>
              </ol>
              <CopyButton text="Join the Nova networking event for me." label="Copy that sentence" />
            </>
          )}
          {client === "code" && (
            <>
              <p>Run this in your terminal, then ask Claude Code to join the event for you.</p>
              <Code>{`claude mcp add --transport http nova-event ${url}`}</Code>
              <CopyButton text={`claude mcp add --transport http nova-event ${url}`} label="Copy command" />
            </>
          )}
          {client === "gemini" && (
            <>
              <p>
                Add this to <code className="text-sm">settings.json</code> under <code className="text-sm">mcpServers</code>, then restart Gemini CLI.
              </p>
              <Code>{JSON.stringify({ mcpServers: { "nova-event": { httpUrl: url } } }, null, 2)}</Code>
              <CopyButton text={JSON.stringify({ mcpServers: { "nova-event": { httpUrl: url } } }, null, 2)} label="Copy snippet" />
            </>
          )}
          {client === "chatgpt" && (
            <p>
              ChatGPT Business and Enterprise: add a custom MCP server with your URL, then ask it to join the event for you. On ChatGPT Plus use the prompt below.
            </p>
          )}
          {client === "other" && (
            <p>Gemini app, Muse, Instinct and any assistant without custom connectors: use the prompt below.</p>
          )}
        </div>
      </section>

      <section className="space-y-3" aria-labelledby="prompt-h">
        <SectionTitle>
          <span id="prompt-h">No connector? Use a prompt</span>
        </SectionTitle>
        <p className="text-[15px] text-neutral-600">Paste this into any assistant. It writes your profile for you to check. Never put passwords or keys in it.</p>
        <pre className="max-h-60 overflow-auto whitespace-pre-wrap rounded-lg bg-neutral-100 px-3 py-2.5 text-sm">{PROFILE_PROMPT}</pre>
        <CopyButton text={PROFILE_PROMPT} label="Copy prompt" className="w-full sm:w-auto" />
      </section>

      <StatusBox profileId={profileId} />
    </div>
  );
}

type Status = { phase: "waiting" } | { phase: "sent"; card: AgentCard; hasRun: boolean };

/** Polls the card every 5 s: a 404 means the assistant has not sent the profile yet. */
function StatusBox({ profileId }: { profileId: string }) {
  const [status, setStatus] = useState<Status>({ phase: "waiting" });
  useEffect(() => {
    let live = true;
    let timer: ReturnType<typeof setTimeout>;
    async function tick() {
      let next: Status | null = null;
      try {
        const card = await getCard(profileId);
        let hasRun = false;
        try {
          hasRun = (await getMatches(profileId)).length > 0;
        } catch {
          // no results yet
        }
        next = { phase: "sent", card, hasRun };
      } catch {
        next = null; // 404 or network: still waiting
      }
      if (!live) return;
      if (next) setStatus(next);
      timer = setTimeout(tick, POLL_MS);
    }
    tick();
    return () => {
      live = false;
      clearTimeout(timer);
    };
  }, [profileId]);

  return (
    <section aria-labelledby="status-h" aria-live="polite" className="space-y-3 rounded-xl border border-ink p-4">
      <h2 id="status-h" className="flex items-center gap-2.5 font-display text-lg font-bold">
        <span aria-hidden className={`h-3 w-3 rounded-full border-2 border-ink ${status.phase === "sent" ? "bg-mint" : "animate-pulse bg-white"}`} />
        {status.phase === "sent" ? "Your assistant sent your profile" : "Waiting for your assistant…"}
      </h2>
      {status.phase === "waiting" ? (
        <p className="text-[15px] text-neutral-600">This updates by itself once your assistant sends your profile.</p>
      ) : (
        <>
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
