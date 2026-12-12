"use client";

import { useRef, useState } from "react";
import { ApiError, createProfile, splitList, type CreatedProfile } from "@/lib/api";
import { saveProfileId } from "@/lib/my-profile";
import { ErrorBox } from "@/components/states";
import { IntroRecorder } from "@/components/intro-recorder";
import { Avatar, Button, ButtonLink, PageTitle } from "@/components/ui";

const MAX_PDF_BYTES = 10 * 1024 * 1024;

const field =
  "w-full rounded-lg border border-ink/20 bg-white px-3.5 py-2.5 text-base outline-hidden transition-colors placeholder:text-neutral-500 focus:border-ink focus:ring-1 focus:ring-ink";

export function JoinForm({ event }: { event?: string }) {
  const [name, setName] = useState("");
  const [interests, setInterests] = useState("");
  const [offers, setOffers] = useState("");
  const [email, setEmail] = useState("");
  const [cvMode, setCvMode] = useState<"pdf" | "text">("pdf");
  const [cvText, setCvText] = useState("");
  const [cvFile, setCvFile] = useState<File | null>(null);
  const [consent, setConsent] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [created, setCreated] = useState<CreatedProfile | null>(null);
  const fileInput = useRef<HTMLInputElement>(null);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (!name.trim()) return setError("Add your name.");
    if (cvMode === "pdf" && cvFile) {
      if (cvFile.type && cvFile.type !== "application/pdf") return setError("The CV must be a PDF.");
      if (cvFile.size > MAX_PDF_BYTES) return setError("The PDF is larger than 10 MB.");
    }
    const hasCv = cvMode === "pdf" ? !!cvFile : !!cvText.trim();
    if (!hasCv && !splitList(interests).length && !splitList(offers).length)
      return setError("Add a CV, or at least what you are looking for and what you offer.");
    if (!consent) return setError("Tick the box so your agent can talk to other attendees' agents for you.");
    setSubmitting(true);
    try {
      const res = await createProfile({
        name: name.trim(),
        interests: splitList(interests),
        offers: splitList(offers),
        email: email.trim(),
        cvText: cvMode === "text" ? cvText : "",
        cvFile: cvMode === "pdf" ? cvFile : null,
        event,
      });
      saveProfileId(res.profileId, res.editToken);
      setCreated(res);
    } catch (err) {
      if (err instanceof ApiError && err.status >= 500 && cvMode === "pdf" && cvFile)
        setError("We could not read that PDF. Try another file, or paste the text instead.");
      else setError(err instanceof Error ? err.message : "Could not create your profile.");
    } finally {
      setSubmitting(false);
    }
  }

  if (created) return <AgentBadge created={created} name={name.trim()} />;

  return (
    <div className="grid gap-12 lg:grid-cols-[minmax(0,1fr)_minmax(0,20rem)] lg:gap-16">
      <form onSubmit={onSubmit} className="max-w-xl space-y-7" noValidate>
        <PageTitle title="Join the event">
          <p>Two minutes. Your agent learns from your CV and from what you tell it here.</p>
        </PageTitle>

        <label className="block space-y-1.5">
          <span className="text-[15px] font-medium">Your name</span>
          <input id="join-name" className={field} value={name} onChange={(e) => setName(e.target.value)} autoComplete="name" required />
        </label>

        <label className="block space-y-1.5">
          <span className="text-[15px] font-medium">Email (te enviamos tu brief)</span>
          <input id="join-email" type="email" className={field} value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" inputMode="email" />
        </label>

        <fieldset className="space-y-2.5">
          <legend className="mb-2.5 text-[15px] font-medium">CV</legend>
          <div role="group" aria-label="How to add your CV" className="inline-flex rounded-lg bg-neutral-100 p-1 text-sm">
            {(["pdf", "text"] as const).map((m) => (
              <button
                key={m}
                type="button"
                onClick={() => setCvMode(m)}
                aria-pressed={cvMode === m}
                className={`min-h-11 rounded-md px-3.5 font-medium transition-colors ${cvMode === m ? "bg-white text-ink shadow-sm" : "text-neutral-500 hover:text-ink"}`}
              >
                {m === "pdf" ? "Upload PDF" : "Paste text"}
              </button>
            ))}
          </div>
          {cvMode === "pdf" ? (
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
                id="join-cv-file"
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
              id="join-cv-text"
              className={`${field} min-h-40 leading-relaxed`}
              value={cvText}
              onChange={(e) => setCvText(e.target.value)}
              placeholder="Paste your CV or a short career summary"
              aria-label="CV as text"
            />
          )}
        </fieldset>

        <label className="block space-y-1.5">
          <span className="text-[15px] font-medium">What are you looking for?</span>
          <input
            id="join-interests"
            className={field}
            value={interests}
            onChange={(e) => setInterests(e.target.value)}
            placeholder="A cofounder, AI agents, a backend job"
            aria-describedby="join-hint-commas"
          />
        </label>

        <label className="block space-y-1.5">
          <span className="text-[15px] font-medium">What can you offer?</span>
          <input
            id="join-offers"
            className={field}
            value={offers}
            onChange={(e) => setOffers(e.target.value)}
            placeholder="Python, product feedback, intros to investors"
            aria-describedby="join-hint-commas"
          />
        </label>
        <p id="join-hint-commas" className="-mt-4 text-sm text-neutral-500">
          Separate several with commas.
        </p>

        <label className="flex min-h-11 cursor-pointer items-start gap-3 text-[15px] leading-snug">
          <input
            id="join-consent"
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

      <HowItWorks />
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
  const { profileId } = created;
  const [card, setCard] = useState(created.card); // the intro rebuilds it
  const [introBusy, setIntroBusy] = useState(false);
  return (
    <div className="mx-auto max-w-lg space-y-8">
      <PageTitle title="One step left">
        <p>A two-minute interview tells your agent what your CV can&rsquo;t.</p>
      </PageTitle>
      {!introBusy && (
        <section className="space-y-4 rounded-2xl border border-ink bg-white p-5" aria-labelledby="interview-title">
          <div className="space-y-1">
            <h2 id="interview-title" className="font-display text-xl font-bold">Start with a short interview</h2>
            <p className="text-[15px] text-neutral-600">
              A few questions by text or voice: what you want, what you&rsquo;re good at, what you&rsquo;d say no to. Then your agent goes out.
            </p>
          </div>
          <ButtonLink href={`/interview/${profileId}`} className="w-full">
            Start the interview
          </ButtonLink>
        </section>
      )}
      <p className="text-sm font-medium text-neutral-500">Your agent so far</p>
      {/* Shaped like an event badge: a slot at the top, a colour band, the person below. */}
      <article className="overflow-hidden rounded-2xl border border-ink">
        <div className="flex items-center justify-center bg-mint py-4">
          <span aria-hidden className="h-2 w-14 rounded-full border border-ink bg-white" />
        </div>
        <div className="space-y-5 px-5 py-6">
          <div className="flex items-center gap-3">
            <Avatar name={name} you />
            <div className="min-w-0">
              <p className="truncate font-display text-xl font-bold leading-tight">{name}</p>
              <p className="text-sm text-neutral-500">Represented by an agent</p>
            </div>
          </div>
          {card.summary && card.summary !== name && <p className="leading-relaxed">{card.summary}</p>}
          <Tags title="Looking for" items={card.wants} />
          <Tags title="Offers" items={card.offers} />
          {card.style && (
            <div className="space-y-1">
              <p className="text-sm font-medium text-neutral-500">How it talks</p>
              <p>{card.style}</p>
            </div>
          )}
        </div>
      </article>
      <IntroRecorder pid={profileId} onCard={setCard} onBusy={setIntroBusy} />
      {introBusy ? (
        <Button disabled className="w-full">
          Finish your intro first
        </Button>
      ) : (
        <ButtonLink href={`/run/${profileId}`} variant="secondary" className="w-full">
          Skip the interview and send my agent now
        </ButtonLink>
      )}
    </div>
  );
}
