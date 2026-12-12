"use client";

import { useEffect, useId, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import {
  ApiError,
  createProfile,
  forgetLinkedInSecret,
  getLinkedInPrefill,
  getLinkedInStatus,
  getPastePrompt,
  pasteAgentAnswer,
  splitList,
  startLinkedIn,
  type CreatedProfile,
  type LinkedInPrefill,
} from "@/lib/api";
import { saveProfileId } from "@/lib/my-profile";
import { ErrorBox, Loading } from "@/components/states";
import { Button } from "@/components/ui";
import { CopyButton, extractJsonObject } from "@/components/connect-agent";

const MAX_PDF_BYTES = 10 * 1024 * 1024;

const field =
  "w-full rounded-lg border border-ink/20 bg-white px-3.5 py-2.5 text-base outline-hidden transition-colors placeholder:text-neutral-500 focus:border-ink focus:ring-1 focus:ring-ink";

/**
 * The sign-up form, inside a box on /join (the box gives the heading). `pasteOnly` keeps only the "Bring your agent"
 * path (J1: paste the answer of an assistant without MCP), without the CV choice or the side notes.
 */
export function JoinForm({ event, pasteOnly = false }: { event?: string; pasteOnly?: boolean }) {
  const uid = useId(); // two forms can share /join, so their ids must differ
  const [name, setName] = useState("");
  const [interests, setInterests] = useState("");
  const [offers, setOffers] = useState("");
  const [email, setEmail] = useState("");
  const [cvMode, setCvMode] = useState<"pdf" | "text" | "agent">(pasteOnly ? "agent" : "pdf");
  const [answer, setAnswer] = useState(""); // "agent" mode: the assistant's answer, pasted as is
  const pending = useRef<CreatedProfile | null>(null); // made, but the paste failed: a retry reuses it
  const [shownName, setShownName] = useState("");
  const [cvText, setCvText] = useState("");
  const [cvFile, setCvFile] = useState<File | null>(null);
  const [consent, setConsent] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [created, setCreated] = useState<CreatedProfile | null>(null);
  const fileInput = useRef<HTMLInputElement>(null);
  // Read from the URL directly (not useSearchParams): this form is also a Suspense fallback. Both values only show
  // after a fetch resolves, so the server render and the first client render agree.
  const [li] = useState(() => (typeof window === "undefined" ? "" : new URLSearchParams(window.location.search).get("li") ?? ""));
  const [linkedInFailed] = useState(() => typeof window !== "undefined" && new URLSearchParams(window.location.search).get("li_error") === "1");
  const [linkedIn, setLinkedIn] = useState<LinkedInPrefill | null>(null);
  const [linkedInOn, setLinkedInOn] = useState(false);

  // Join with LinkedIn: the button only when the API has the app keys; back from LinkedIn, prefill name and photo.
  useEffect(() => {
    if (pasteOnly) return;
    getLinkedInStatus().then((s) => setLinkedInOn(s.enabled), () => setLinkedInOn(false));
  }, [pasteOnly]);
  useEffect(() => {
    if (!li || pasteOnly) return;
    getLinkedInPrefill(li).then(
      (p) => {
        setLinkedIn(p);
        setName((n) => n || p.name);
      },
      () => setError("We could not finish the LinkedIn sign-in here. Fill in the form, it takes a minute."),
    );
  }, [li, pasteOnly]);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    const preview = cvMode === "agent" ? readPasted(answer) : null;
    if (cvMode === "agent") {
      if (!preview) return setError("Paste your assistant's whole answer: we cannot find the profile in it yet.");
      if (!preview.complete) return setError("The answer is missing a name, a headline, a summary, what you look for or what you offer.");
    }
    const shown = name.trim() || preview?.displayName || "";
    if (!shown) return setError("Add your name.");
    if (cvMode === "pdf" && cvFile) {
      if (cvFile.type && cvFile.type !== "application/pdf") return setError("The CV must be a PDF.");
      if (cvFile.size > MAX_PDF_BYTES) return setError("The PDF is larger than 10 MB.");
    }
    const hasCv = cvMode === "pdf" ? !!cvFile : cvMode === "text" ? !!cvText.trim() : true;
    if (!hasCv && !splitList(interests).length && !splitList(offers).length)
      return setError("Add a CV, or at least what you are looking for and what you offer.");
    if (!consent) return setError("Tick the box so your agent can talk to other attendees' agents for you.");
    setSubmitting(true);
    try {
      if (cvMode === "agent" && preview) {
        // The same sign-up, then the pasted answer replaces its profile (same path as an assistant over MCP).
        const res = pending.current ?? (await createProfile({ name: shown, interests: preview.wants, offers: preview.offers, email: email.trim(), cvText: preview.summary }));
        pending.current = res;
        saveProfileId(res.profileId, res.editToken);
        const card = await pasteAgentAnswer(res.profileId, answer);
        pending.current = null;
        setShownName(shown);
        setCreated({ ...res, card });
        return;
      }
      const res = await createProfile({
        name: name.trim(),
        interests: splitList(interests),
        offers: splitList(offers),
        email: email.trim(),
        cvText: cvMode === "text" ? cvText : "",
        cvFile: cvMode === "pdf" ? cvFile : null,
        event,
        li: linkedIn ? li : undefined,
      });
      saveProfileId(res.profileId, res.editToken);
      if (linkedIn) forgetLinkedInSecret();
      setShownName(shown);
      setCreated(res);
    } catch (err) {
      if (err instanceof ApiError && err.code === "linkedin_expired") {
        // The LinkedIn sign-in is gone: keep what was typed, drop LinkedIn, so the next press goes through.
        setLinkedIn(null);
        setError("Your LinkedIn sign-in expired. Press Create my agent again to join without it.");
      } else if (err instanceof ApiError && err.status >= 500 && cvMode === "pdf" && cvFile)
        setError("We could not read that PDF. Try another file, or paste the text instead.");
      else setError(err instanceof Error ? err.message : "Could not create your profile.");
    } finally {
      setSubmitting(false);
    }
  }

  if (created) return <AgentBadge created={created} name={shownName} />;

  return (
    <div className={pasteOnly ? "" : "grid gap-12 lg:grid-cols-[minmax(0,1fr)_minmax(0,20rem)] lg:gap-16"}>
      <form onSubmit={onSubmit} className="max-w-xl space-y-7" noValidate>

        {!pasteOnly && linkedIn && (
          <div className="flex items-center gap-3 rounded-xl border border-line bg-wash px-4 py-3">
            {linkedIn.photo ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img src={linkedIn.photo} alt="" referrerPolicy="no-referrer" className="h-10 w-10 shrink-0 rounded-full object-cover" />
            ) : null}
            <p className="min-w-0 text-[15px]">
              <span className="font-medium">Signed in with LinkedIn.</span>{" "}
              <span className="text-neutral-600">Your name and photo are filled in. Add your email and what you look for.</span>
            </p>
          </div>
        )}
        {!pasteOnly && !linkedIn && linkedInOn && (
          <div className="space-y-2">
            <button
              type="button"
              onClick={() => startLinkedIn(event).catch(() => setError("Could not open LinkedIn. Fill in the form instead."))}
              className="inline-flex min-h-11 w-full items-center justify-center gap-2.5 rounded-lg bg-[#0a66c2] px-5 text-[15px] font-medium text-white transition-[background-color,transform] duration-150 ease-[var(--ease-out)] hover:bg-[#004182] active:scale-[0.97] motion-reduce:active:scale-100 sm:w-auto"
            >
              <svg aria-hidden viewBox="0 0 24 24" className="h-5 w-5 fill-current">
                <path d="M20.45 20.45h-3.56v-5.57c0-1.33-.02-3.04-1.85-3.04-1.85 0-2.14 1.45-2.14 2.94v5.67H9.35V9h3.41v1.56h.05c.48-.9 1.64-1.85 3.37-1.85 3.6 0 4.27 2.37 4.27 5.46v6.28ZM5.34 7.43a2.06 2.06 0 1 1 0-4.13 2.06 2.06 0 0 1 0 4.13ZM7.12 20.45H3.56V9h3.56v11.45ZM22.22 0H1.77C.79 0 0 .77 0 1.73v20.54C0 23.23.79 24 1.77 24h20.45c.98 0 1.78-.77 1.78-1.73V1.73C24 .77 23.2 0 22.22 0Z" />
              </svg>
              Continue with LinkedIn
            </button>
            <p className="text-sm text-neutral-500">
              {linkedInFailed ? "LinkedIn sign-in did not finish. Try again, or fill in the form." : "Fills in your name and photo. Nothing is posted."}
            </p>
          </div>
        )}

        <label className="block space-y-1.5">
          <span className="text-[15px] font-medium">Your name</span>
          <input id={`${uid}-name`} className={field} value={name} onChange={(e) => setName(e.target.value)} autoComplete="name" required />
        </label>

        <label className="block space-y-1.5">
          <span className="text-[15px] font-medium">Email (we send your brief here)</span>
          <input id={`${uid}-email`} type="email" className={field} value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" inputMode="email" />
        </label>

        <fieldset className="space-y-2.5">
          <legend className={pasteOnly ? "sr-only" : "mb-2.5 text-[15px] font-medium"}>{pasteOnly ? "Your assistant's answer" : "CV"}</legend>
          <div role="group" aria-label="How to add your CV" hidden={pasteOnly} className="inline-flex rounded-lg bg-neutral-100 p-1 text-sm">
            {(["pdf", "text", "agent"] as const).map((m) => (
              <button
                key={m}
                type="button"
                onClick={() => setCvMode(m)}
                aria-pressed={cvMode === m}
                className={`min-h-11 rounded-md px-3.5 font-medium transition-colors ${cvMode === m ? "bg-white text-ink shadow-sm" : "text-neutral-500 hover:text-ink"}`}
              >
                {m === "pdf" ? "Upload PDF" : m === "text" ? "Paste text" : "Bring your agent"}
              </button>
            ))}
          </div>
          {cvMode === "agent" ? (
            <PasteFromAgent answer={answer} onAnswer={setAnswer} />
          ) : cvMode === "pdf" ? (
            <div
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                e.preventDefault();
                const f = e.dataTransfer.files?.[0];
                if (f) setCvFile(f);
              }}
              className={`flex flex-wrap items-center justify-between gap-3 rounded-lg border border-dashed px-4 py-4 ${cvFile ? "border-ink" : "border-ink/25"}`}
            >
              <div className="min-w-0">
                <p className="truncate text-[15px] font-medium">{cvFile ? cvFile.name : "Drop your CV here"}</p>
                <p className="text-sm text-neutral-500">{cvFile ? `${Math.max(1, Math.round(cvFile.size / 1024))} KB` : "PDF, up to 10 MB"}</p>
              </div>
              <Button type="button" variant="secondary" aria-label={cvFile ? "Change CV file" : "Choose CV file"} onClick={() => fileInput.current?.click()}>
                {cvFile ? "Change file" : "Choose file"}
              </Button>
              <input
                id={`${uid}-cv-file`}
                ref={fileInput}
                type="file"
                accept="application/pdf,.pdf"
                className="sr-only"
                tabIndex={-1}
                aria-hidden
                onChange={(e) => setCvFile(e.target.files?.[0] ?? null)}
              />
            </div>
          ) : (
            <textarea
              id={`${uid}-cv-text`}
              className={`${field} min-h-40 leading-relaxed`}
              value={cvText}
              onChange={(e) => setCvText(e.target.value)}
              placeholder="Paste your CV or a short career summary"
              aria-label="CV as text"
            />
          )}
        </fieldset>

        {cvMode !== "agent" && (
          <>
            <label className="block space-y-1.5">
              <span className="text-[15px] font-medium">What are you looking for?</span>
              <input
                id={`${uid}-interests`}
                className={field}
                value={interests}
                onChange={(e) => setInterests(e.target.value)}
                placeholder="A cofounder, AI agents, a backend job"
                aria-describedby={`${uid}-hint-commas`}
              />
            </label>

            <label className="block space-y-1.5">
              <span className="text-[15px] font-medium">What can you offer?</span>
              <input
                id={`${uid}-offers`}
                className={field}
                value={offers}
                onChange={(e) => setOffers(e.target.value)}
                placeholder="Python, product feedback, intros to investors"
                aria-describedby={`${uid}-hint-commas`}
              />
            </label>
            <p id={`${uid}-hint-commas`} className="-mt-4 text-sm text-neutral-500">
              Separate several with commas.
            </p>
          </>
        )}

        <label className="flex min-h-11 cursor-pointer items-start gap-3 text-[15px] leading-snug">
          <input
            id={`${uid}-consent`}
            type="checkbox"
            checked={consent}
            onChange={(e) => setConsent(e.target.checked)}
            className="mt-0.5 h-5 w-5 shrink-0 accent-ink"
          />
          <span>
            My agent may talk to other attendees&apos; agents for me, using my CV and what I write here. The organisers can read those conversations. I can delete my profile, my conversations, my results and my introductions whenever I want, with the Delete button on my profile page.
          </span>
        </label>

        {error && <ErrorBox message={error} />}

        <Button type="submit" disabled={submitting} className="w-full sm:w-auto">
          {submitting ? "Building your agent…" : "Create my agent"}
        </Button>
      </form>

      {!pasteOnly && <HowItWorks />}
    </div>
  );
}

interface PastedPreview {
  displayName: string;
  headline: string;
  summary: string;
  wants: string[];
  offers: string[];
  ask: string[];
  complete: boolean;
}

/** A preview of the pasted answer, read in the browser. The server parses it again and decides (Part 1's parser). */
function readPasted(raw: string): PastedPreview | null {
  const fixed = raw.replace(/[\u201c\u201d\u201e\u00ab\u00bb]/g, '"').replace(/[\u2018\u2019]/g, "'").replace(/,(\s*[}\]])/g, "$1");
  const v = extractJsonObject(raw) ?? extractJsonObject(fixed);
  if (!v) return null;
  const str = (x: unknown) => (typeof x === "string" ? x.trim() : "");
  const list = (x: unknown) => (Array.isArray(x) ? x : typeof x === "string" ? [x] : []).map(str).filter(Boolean).slice(0, 15);
  const p = { displayName: str(v.display_name), headline: str(v.headline), summary: str(v.summary), wants: list(v.wants), offers: list(v.offers), ask: list(v.ask) };
  return { ...p, complete: !!(p.displayName && p.headline && p.summary && p.wants.length && p.offers.length) };
}

/** "Bring your agent" for assistants without MCP (Instinct, chat apps): copy the prompt, paste the answer back. */
function PasteFromAgent({ answer, onAnswer }: { answer: string; onAnswer: (v: string) => void }) {
  const uid = useId();
  const [lang, setLang] = useState<"es" | "en">("es");
  const [prompt, setPrompt] = useState("");
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    let live = true;
    getPastePrompt(lang).then(
      (t) => {
        if (!live) return;
        setPrompt(t);
        setFailed(false);
      },
      () => live && setFailed(true),
    );
    return () => {
      live = false;
    };
  }, [lang]);
  const preview = answer.trim() ? readPasted(answer) : null;
  return (
    <div className="space-y-4">
      <p className="text-[15px] text-neutral-600">
        For Instinct or any chat app that knows you. Copy this prompt into it, check its answer, and paste the whole answer below. It replaces the CV.
      </p>
      <div className="flex flex-wrap items-center gap-3">
        <CopyButton text={prompt} label="Copy the prompt" />
        <button type="button" className="min-h-11 text-sm text-neutral-500 underline hover:text-ink" onClick={() => setLang(lang === "es" ? "en" : "es")}>
          {lang === "es" ? "Prompt in English" : "Prompt en español"}
        </button>
      </div>
      {failed ? (
        <p className="text-sm text-neutral-500">Could not load the prompt. Check your connection and try again.</p>
      ) : (
        <details className="text-sm">
          <summary className="cursor-pointer text-neutral-500">Read the prompt</summary>
          <pre className="mt-2 max-h-64 overflow-auto whitespace-pre-wrap rounded-lg bg-neutral-100 p-3 text-[13px]">{prompt}</pre>
        </details>
      )}
      <textarea
        id={`${uid}-agent-answer`}
        className={`${field} min-h-40 font-mono text-sm leading-relaxed`}
        value={answer}
        onChange={(e) => onAnswer(e.target.value)}
        placeholder="Paste your assistant's answer here"
        aria-label="Your assistant's answer"
      />
      {answer.trim() &&
        (preview ? (
          <div aria-live="polite" className="space-y-3 rounded-lg border border-ink/15 p-4">
            <p className="text-sm font-medium text-neutral-500">What will be sent</p>
            <p className="font-medium">{preview.displayName || "No name"}</p>
            <p className="text-[15px]">{preview.headline || "No headline"}</p>
            <Tags title="Looking for" items={preview.wants} />
            <Tags title="Offers" items={preview.offers} />
            <Tags title="Only if asked" items={preview.ask} />
            {!preview.complete && <p className="text-sm text-neutral-500">Something is missing: ask your assistant for the full JSON.</p>}
          </div>
        ) : (
          <p aria-live="polite" className="text-sm text-neutral-500">
            We cannot find the profile in that text yet. Paste the whole answer, with the JSON block.
          </p>
        ))}
    </div>
  );
}

/** What happens after joining, drawn as a short path that ends in the mint dot. */
function HowItWorks() {
  const steps = [
    { title: "Your agent", text: "Built from your CV, what you look for and what you offer." },
    { title: "A shortlist", text: "The people at the event most worth your time." },
    { title: "Short conversations", text: "Your agent talks to each of theirs, and you can read every word." },
    { title: "Match or no match", text: "With the reason and the first question to ask." },
  ];
  return (
    <aside aria-label="What happens next" className="self-start border-t border-ink pt-4 lg:sticky lg:top-24 lg:border-t-0 lg:pt-0">
      <p className="mb-5 font-display text-lg font-bold">What happens next</p>
      <ol className="space-y-0">
        {steps.map((s, i) => {
          const last = i === steps.length - 1;
          return (
            <li key={s.title} className="relative flex gap-4 pb-6 last:pb-0">
              {!last && <span aria-hidden className="absolute left-[7px] top-5 h-[calc(100%-12px)] w-px bg-ink/20" />}
              <span aria-hidden className={`relative mt-1 h-[15px] w-[15px] shrink-0 rounded-full border-2 border-ink ${last ? "bg-mint" : "bg-white"}`} />
              <div>
                <p className="font-medium leading-snug">{s.title}</p>
                <p className="text-[15px] text-neutral-600">{s.text}</p>
              </div>
            </li>
          );
        })}
      </ol>
    </aside>
  );
}

function Tags({ title, items }: { title: string; items: string[] }) {
  return (
    <div className="space-y-2">
      <p className="text-sm font-medium text-neutral-500">{title}</p>
      {items.length ? (
        <ul className="flex flex-wrap gap-1.5">
          {items.map((x) => (
            <li key={x} className="rounded-full border border-ink/15 px-3 py-1 text-sm">
              {x}
            </li>
          ))}
        </ul>
      ) : (
        <p className="text-sm text-neutral-500">Nothing yet</p>
      )}
    </div>
  );
}

function AgentBadge({ created, name }: { created: CreatedProfile; name: string }) {
  // The agent is made: its own screen leads with the interview (/ready/{pid}).
  const router = useRouter();
  useEffect(() => {
    router.replace(`/ready/${encodeURIComponent(created.profileId)}?name=${encodeURIComponent(name)}`);
  }, [router, created.profileId, name]);
  return <Loading label="Opening your agent…" />;
}
