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
import { Button, Field, buttonClass } from "@/components/ui";
import { CopyButton, extractJsonObject } from "@/components/connect-agent";

const MAX_PDF_BYTES = 10 * 1024 * 1024;

const field = "field"; // globals.css

// The messages that belong to one control: that control is marked, not only the box above the button.
const NO_NAME = "Add your name.";
const NO_CONTENT = "Add a CV, or at least what you are looking for and what you offer.";
const NO_CONSENT = "Tick the box so your agent can talk to other attendees' agents for you.";

/**
 * Demo profile for the fair: one tap fills the "My agent" path with this
 * answer, as if an assistant had written it, and the normal "Create my agent" flow runs from there.
 */
const DEMO_NAME = "Álvaro Torró";
const DEMO_EMAIL = "demo@example.com";
const DEMO_PROFILE = {
  display_name: DEMO_NAME,
  headline: "Product Engineer construyendo agentes de IA, busco rol de AI Product Manager / AI Engineer en Madrid",
  summary:
    "Soy Ingeniero Informático. Llevo 6 años construyendo producto de principio a fin: he llevado tres productos SaaS de la idea a producción con equipos de 4 a 8 ingenieros. Ahora construyo agentes con LLM (este proyecto: agentes que hacen networking por ti, con Claude y MCP). Me mueve el ownership y quiero aprender en una startup antes de montar la mía.",
  wants: [
    "Rol de AI Product Manager o AI Engineer en Madrid o Barcelona",
    "Startups de IA aplicada con agentes en producción (voz, sanidad, operaciones)",
    "Equipos con mentalidad de fundador",
  ],
  offers: [
    "Construir agentes LLM de principio a fin (MCP, orquestación, evaluación)",
    "Producto: pasar de una idea a una demo en producción en 48 h",
    "6 años de producto y operaciones en marketplaces B2B",
  ],
  ask: ["disponibilidad y si me vale el modelo híbrido en Barcelona"],
};
const DEMO_EVENT = "join-demo-profile"; // DemoButton -> the "Tell us about you" form

/** At the top of /join: opens the "Tell us about you" box and fills its form with the demo profile. */
export function DemoButton() {
  return (
    <button
      type="button"
      className={buttonClass("secondary", "w-full sm:w-auto")}
      onClick={() => {
        if (window.location.hash === "#about") window.dispatchEvent(new HashChangeEvent("hashchange"));
        else window.location.hash = "about";
        window.dispatchEvent(new Event(DEMO_EVENT));
      }}
    >
      Load demo profile
    </button>
  );
}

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
  const [dragging, setDragging] = useState(false);
  // Read from the URL directly (not useSearchParams): this form is also a Suspense fallback. Both values only show
  // after a fetch resolves, so the server render and the first client render agree.
  const [li] = useState(() => (typeof window === "undefined" ? "" : new URLSearchParams(window.location.search).get("li") ?? ""));
  const [linkedInFailed] = useState(() => typeof window !== "undefined" && new URLSearchParams(window.location.search).get("li_error") === "1");
  const [linkedIn, setLinkedIn] = useState<LinkedInPrefill | null>(null);
  const [linkedInOn, setLinkedInOn] = useState(false);
  useEffect(() => {
    if (pasteOnly) return;
    const fill = () => {
      setError(null);
      setName(DEMO_NAME);
      setEmail(DEMO_EMAIL);
      setCvMode("agent");
      setAnswer(JSON.stringify(DEMO_PROFILE, null, 2));
      setConsent(true);
    };
    window.addEventListener(DEMO_EVENT, fill);
    return () => window.removeEventListener(DEMO_EVENT, fill);
  }, [pasteOnly]);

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
    if (!shown) return setError(NO_NAME);
    if (cvMode === "pdf" && cvFile) {
      if (cvFile.type && cvFile.type !== "application/pdf") return setError("The CV must be a PDF.");
      if (cvFile.size > MAX_PDF_BYTES) return setError("The PDF is larger than 10 MB.");
    }
    const hasCv = cvMode === "pdf" ? !!cvFile : cvMode === "text" ? !!cvText.trim() : true;
    if (!hasCv && !splitList(interests).length && !splitList(offers).length)
      return setError(NO_CONTENT);
    if (!consent) return setError(NO_CONSENT);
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
      <form onSubmit={onSubmit} className="max-w-xl" noValidate>
        {!pasteOnly && linkedIn && (
          <div className="enter mb-7 flex items-center gap-3 border-y border-line py-3.5">
            {linkedIn.photo ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img src={linkedIn.photo} alt="" referrerPolicy="no-referrer" className="h-10 w-10 shrink-0 rounded-full object-cover" />
            ) : null}
            <p className="min-w-0 text-[15px] leading-snug">
              <span className="font-medium">Signed in with LinkedIn.</span>{" "}
              <span className="text-neutral-600">Your name and photo are filled in. Add your email and what you look for.</span>
            </p>
          </div>
        )}
        {!pasteOnly && !linkedIn && linkedInOn && (
          <div className="enter mb-7 space-y-2">
            <button
              type="button"
              onClick={() => startLinkedIn(event).catch(() => setError("Could not open LinkedIn. Fill in the form instead."))}
              className={buttonClass("secondary", "w-full gap-2.5")}
            >
              <svg aria-hidden viewBox="0 0 24 24" className="h-5 w-5 fill-[#0a66c2]">
                <path d="M20.45 20.45h-3.56v-5.57c0-1.33-.02-3.04-1.85-3.04-1.85 0-2.14 1.45-2.14 2.94v5.67H9.35V9h3.41v1.56h.05c.48-.9 1.64-1.85 3.37-1.85 3.6 0 4.27 2.37 4.27 5.46v6.28ZM5.34 7.43a2.06 2.06 0 1 1 0-4.13 2.06 2.06 0 0 1 0 4.13ZM7.12 20.45H3.56V9h3.56v11.45ZM22.22 0H1.77C.79 0 0 .77 0 1.73v20.54C0 23.23.79 24 1.77 24h20.45c.98 0 1.78-.77 1.78-1.73V1.73C24 .77 23.2 0 22.22 0Z" />
              </svg>
              Continue with LinkedIn
            </button>
            <p className="text-sm text-neutral-500">
              {linkedInFailed ? "LinkedIn sign-in did not finish. Try again, or fill in the form." : "Fills in your name and photo. Nothing is posted."}
            </p>
            <p aria-hidden className="flex items-center gap-3 pt-3 text-sm text-neutral-500 before:h-px before:flex-1 before:bg-line after:h-px after:flex-1 after:bg-line">
              or fill it in
            </p>
          </div>
        )}

        <div className="space-y-5">
          <Field label="Your name" error={error === NO_NAME ? "We need a name to show the stands." : null}>
            <input
              id={`${uid}-name`}
              className={field}
              value={name}
              onChange={(e) => setName(e.target.value)}
              autoComplete="name"
              autoCapitalize="words"
              enterKeyHint="next"
              aria-invalid={error === NO_NAME || undefined}
              required
            />
          </Field>

          <Field label="Email" hint="We send your brief here.">
            <input
              id={`${uid}-email`}
              type="email"
              className={field}
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              autoComplete="email"
              inputMode="email"
              autoCapitalize="none"
              spellCheck={false}
              enterKeyHint="next"
            />
          </Field>
        </div>

        <fieldset className={pasteOnly ? "mt-5" : "mt-8 border-t border-line pt-6"}>
          <legend className={pasteOnly ? "sr-only" : "float-left mb-3 w-full text-[15px] font-medium"}>{pasteOnly ? "Your assistant's answer" : "Your CV"}</legend>
          <div role="group" aria-label="How to add your CV" hidden={pasteOnly} className="clear-both grid grid-cols-3 gap-1 rounded-[10px] bg-neutral-100 p-1 text-[15px] [&[hidden]]:hidden">
            {(["pdf", "text", "agent"] as const).map((m) => (
              <button
                key={m}
                type="button"
                onClick={() => setCvMode(m)}
                aria-pressed={cvMode === m}
                className={`min-h-11 whitespace-nowrap rounded-[7px] px-2 font-medium transition-[color,background-color,box-shadow] duration-150 ${cvMode === m ? "bg-white text-ink shadow-[0_1px_2px_rgb(11_13_18/0.12)]" : "text-neutral-600 hover:text-ink"}`}
              >
                {m === "pdf" ? "Upload PDF" : m === "text" ? "Paste text" : "My agent"}
              </button>
            ))}
          </div>
          <div className={pasteOnly ? "" : "mt-3"}>
            {cvMode === "agent" ? (
              <PasteFromAgent answer={answer} onAnswer={setAnswer} />
            ) : cvMode === "pdf" ? (
              <div
                onDragOver={(e) => {
                  e.preventDefault();
                  setDragging(true);
                }}
                onDragLeave={() => setDragging(false)}
                onDrop={(e) => {
                  e.preventDefault();
                  setDragging(false);
                  const f = e.dataTransfer.files?.[0];
                  if (f) setCvFile(f);
                }}
                className={`flex items-center gap-3 rounded-[10px] border px-4 py-3.5 transition-colors duration-150 ${
                  cvFile ? "border-ink/30 bg-white" : dragging ? "border-ink bg-neutral-50" : error === NO_CONTENT ? "border-dashed border-[#b42318]" : "border-dashed border-ink/30"
                }`}
              >
                <svg aria-hidden viewBox="0 0 20 20" className="h-5 w-5 shrink-0 fill-none stroke-current stroke-[1.5] text-neutral-500 [stroke-linecap:round] [stroke-linejoin:round]">
                  {cvFile ? <path d="M4.5 10.5 8 14l7.5-8" className="text-ink" stroke="currentColor" /> : <path d="M11.5 2.5h-6v15h9v-12zM11.5 2.5v3h3M7.5 10h5M7.5 13h5" />}
                </svg>
                <div className="min-w-0 flex-1">
                  <p className="truncate text-[15px] font-medium">{cvFile ? cvFile.name : "Your CV as a PDF"}</p>
                  <p className="text-sm text-neutral-500 tabular-nums">{cvFile ? `${Math.max(1, Math.round(cvFile.size / 1024))} KB, ready to send` : "Up to 10 MB, optional"}</p>
                </div>
                <Button type="button" variant="secondary" aria-label={cvFile ? "Change CV file" : "Choose CV file"} onClick={() => fileInput.current?.click()} className="min-h-11 shrink-0 px-4 text-[15px]">
                  {cvFile ? "Change" : "Choose file"}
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
          </div>
        </fieldset>

        {cvMode !== "agent" && (
          <div className="mt-8 space-y-5 border-t border-line pt-6">
            <Field label="What are you looking for?" hint={<span id={`${uid}-hint-commas`}>Separate several with commas.</span>}>
              <input
                id={`${uid}-interests`}
                className={field}
                value={interests}
                onChange={(e) => setInterests(e.target.value)}
                placeholder="A backend job, a data team, an internship"
                aria-describedby={`${uid}-hint-commas`}
                aria-invalid={error === NO_CONTENT || undefined}
                enterKeyHint="next"
              />
            </Field>

            <Field label="What can you offer?">
              <input
                id={`${uid}-offers`}
                className={field}
                value={offers}
                onChange={(e) => setOffers(e.target.value)}
                placeholder="Python, three years of data pipelines"
                aria-describedby={`${uid}-hint-commas`}
                aria-invalid={error === NO_CONTENT || undefined}
                enterKeyHint="done"
              />
            </Field>
          </div>
        )}

        <label className={`mt-8 flex cursor-pointer items-start gap-3 border-t pt-6 ${error === NO_CONSENT ? "border-[#b42318]" : "border-line"}`}>
          <input
            id={`${uid}-consent`}
            type="checkbox"
            checked={consent}
            onChange={(e) => {
              setConsent(e.target.checked);
              if (e.target.checked && error === NO_CONSENT) setError(null); // the hint goes once the box is ticked
            }}
            aria-invalid={error === NO_CONSENT || undefined}
            className="mt-0.5 h-[22px] w-[22px] shrink-0 accent-ink"
          />
          <span className="text-[15px] leading-snug">
            <span className="font-medium">My agent may talk to other attendees&apos; agents for me.</span>{" "}
            <span className="text-neutral-600">The organisers can read those conversations. I can delete it all from my profile.</span>
          </span>
        </label>
        <details className="mt-1 pl-[34px] text-[15px] leading-snug text-neutral-600">
          <summary className="inline-flex min-h-11 cursor-pointer items-center font-medium text-ink underline decoration-ink/30 underline-offset-4">What this means</summary>
          <span className="mt-1 block">
            It uses my CV and what I write here. To suggest people outside the event, what I am looking for is also sent to Nova&apos;s network search. I can delete my profile, my conversations, my results and my introductions whenever I want, with the Delete button on my profile page.
          </span>
        </details>

        {/* On a phone the button stays in reach while you fill in the form, and an error shows right above it. */}
        <div
          className={
            pasteOnly
              ? "mt-6 space-y-3"
              : "sticky bottom-0 z-[1] -mx-4 mt-6 space-y-3 border-t border-line bg-white px-4 pb-[max(0.75rem,env(safe-area-inset-bottom))] pt-3 sm:static sm:mx-0 sm:border-0 sm:p-0"
          }
        >
          {error && <ErrorBox message={error} />}
          <Button type="submit" disabled={submitting} aria-busy={submitting} className="w-full sm:w-auto sm:min-w-48">
            {submitting ? "Building your agent…" : "Create my agent"}
          </Button>
        </div>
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
  const [lang, setLang] = useState<"es" | "en">("en");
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
        <button type="button" className="min-h-11 text-[15px] text-neutral-600 underline decoration-ink/30 underline-offset-4 hover:text-ink" onClick={() => setLang(lang === "es" ? "en" : "es")}>
          {lang === "es" ? "Prompt in English" : "Prompt en español"}
        </button>
      </div>
      {failed ? (
        <p className="text-sm text-neutral-500">Could not load the prompt. Check your connection and try again.</p>
      ) : (
        <details className="text-sm">
          <summary className="inline-flex min-h-11 cursor-pointer items-center text-[15px] text-neutral-600 underline decoration-ink/30 underline-offset-4 hover:text-ink">Read the prompt</summary>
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
    { title: "A shortlist", text: "The stands and people most worth your time." },
    { title: "Short conversations", text: "Your agent talks to each of theirs, and you can read every word." },
    { title: "A yes or a no", text: "With the reason, the first question to ask and, on a double yes, a time to meet." },
  ];
  return (
    <aside aria-label="What happens next" className="hidden self-start border-t border-line pt-6 lg:sticky lg:top-24 lg:block lg:border-l lg:border-t-0 lg:pl-8 lg:pt-0">
      <p className="mb-5 font-display text-lg font-semibold tracking-tight">What happens next</p>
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
            <li key={x} className="rounded-md border border-line bg-neutral-50 px-2.5 py-1 text-sm">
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
