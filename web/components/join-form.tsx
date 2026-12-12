"use client";

import Link from "next/link";
import { useState } from "react";
import { ApiError, createProfile, splitList, type CreatedProfile } from "@/lib/api";
import { saveProfileId } from "@/lib/my-profile";
import { ErrorBox } from "@/components/states";

const MAX_PDF_BYTES = 10 * 1024 * 1024;

const input =
  "w-full rounded-md border border-zinc-300 bg-white px-3 py-2 text-base outline-none focus:border-zinc-900 focus:ring-1 focus:ring-zinc-900";

export function JoinForm() {
  const [name, setName] = useState("");
  const [interests, setInterests] = useState("");
  const [offers, setOffers] = useState("");
  const [cvMode, setCvMode] = useState<"pdf" | "text">("pdf");
  const [cvText, setCvText] = useState("");
  const [cvFile, setCvFile] = useState<File | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [created, setCreated] = useState<CreatedProfile | null>(null);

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
    setSubmitting(true);
    try {
      const res = await createProfile({
        name: name.trim(),
        interests: splitList(interests),
        offers: splitList(offers),
        cvText: cvMode === "text" ? cvText : "",
        cvFile: cvMode === "pdf" ? cvFile : null,
      });
      saveProfileId(res.profileId);
      setCreated(res);
    } catch (err) {
      if (err instanceof ApiError && err.status >= 500 && cvMode === "pdf" && cvFile)
        setError("We could not read that PDF. Try another file, or paste the text instead.");
      else setError(err instanceof Error ? err.message : "Could not create your profile.");
    } finally {
      setSubmitting(false);
    }
  }

  if (created) return <AgentCardView created={created} />;

  return (
    <form onSubmit={onSubmit} className="mx-auto max-w-xl space-y-5" noValidate>
      <div className="space-y-1">
        <h1 className="text-2xl font-semibold tracking-tight">Join the event</h1>
        <p className="text-sm text-zinc-600">
          We build an agent from your CV and goals. It talks to other attendees&apos; agents and tells you who is worth meeting, and why.
        </p>
      </div>

      <label className="block space-y-1">
        <span className="text-sm font-medium">Name</span>
        <input className={input} value={name} onChange={(e) => setName(e.target.value)} autoComplete="name" required />
      </label>

      <fieldset className="space-y-2">
        <legend className="text-sm font-medium">CV</legend>
        <div className="inline-flex rounded-md border border-zinc-300 bg-white p-0.5 text-sm">
          {(["pdf", "text"] as const).map((m) => (
            <button
              key={m}
              type="button"
              onClick={() => setCvMode(m)}
              aria-pressed={cvMode === m}
              className={`rounded px-3 py-1 ${cvMode === m ? "bg-zinc-900 text-white" : "text-zinc-700"}`}
            >
              {m === "pdf" ? "Upload PDF" : "Paste text"}
            </button>
          ))}
        </div>
        {cvMode === "pdf" ? (
          <input
            type="file"
            accept="application/pdf,.pdf"
            onChange={(e) => setCvFile(e.target.files?.[0] ?? null)}
            className="block w-full text-sm file:mr-3 file:rounded-md file:border file:border-zinc-300 file:bg-white file:px-3 file:py-1.5 file:text-sm"
          />
        ) : (
          <textarea
            className={`${input} min-h-40`}
            value={cvText}
            onChange={(e) => setCvText(e.target.value)}
            placeholder="Paste your CV or a short career summary"
          />
        )}
      </fieldset>

      <label className="block space-y-1">
        <span className="text-sm font-medium">What you are looking for</span>
        <input className={input} value={interests} onChange={(e) => setInterests(e.target.value)} placeholder="e.g. AI agents, a cofounder, hiring" />
        <span className="text-xs text-zinc-500">Separate with commas.</span>
      </label>

      <label className="block space-y-1">
        <span className="text-sm font-medium">What you can offer</span>
        <input className={input} value={offers} onChange={(e) => setOffers(e.target.value)} placeholder="e.g. Python, product feedback, intros to investors" />
        <span className="text-xs text-zinc-500">Separate with commas.</span>
      </label>

      {error && <ErrorBox message={error} />}

      <button
        type="submit"
        disabled={submitting}
        className="w-full rounded-md bg-zinc-900 px-4 py-2.5 text-sm font-medium text-white hover:bg-zinc-700 disabled:opacity-60 sm:w-auto"
      >
        {submitting ? "Building your agent…" : "Create my agent"}
      </button>
    </form>
  );
}

function List({ title, items }: { title: string; items: string[] }) {
  return (
    <div>
      <p className="text-xs font-semibold uppercase tracking-wide text-zinc-500">{title}</p>
      {items.length ? (
        <ul className="mt-1 list-disc pl-5 text-sm">
          {items.map((x) => (
            <li key={x}>{x}</li>
          ))}
        </ul>
      ) : (
        <p className="mt-1 text-sm text-zinc-500">Nothing yet.</p>
      )}
    </div>
  );
}

function AgentCardView({ created }: { created: CreatedProfile }) {
  const { card, profileId } = created;
  return (
    <div className="mx-auto max-w-xl space-y-5">
      <div className="space-y-1">
        <h1 className="text-2xl font-semibold tracking-tight">Your agent is ready</h1>
        <p className="text-sm text-zinc-600">This is how your agent will introduce you to others.</p>
      </div>
      <div className="space-y-4 rounded-md border border-zinc-200 bg-white p-4">
        <p className="text-sm leading-relaxed">{card.summary || "No summary."}</p>
        <List title="Looking for" items={card.wants} />
        <List title="Offers" items={card.offers} />
        {card.style && (
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-zinc-500">Style</p>
            <p className="mt-1 text-sm">{card.style}</p>
          </div>
        )}
      </div>
      <Link
        href={`/run/${profileId}`}
        className="block w-full rounded-md bg-zinc-900 px-4 py-2.5 text-center text-sm font-medium text-white hover:bg-zinc-700 sm:inline-block sm:w-auto"
      >
        Send my agent to meet people
      </Link>
    </div>
  );
}
