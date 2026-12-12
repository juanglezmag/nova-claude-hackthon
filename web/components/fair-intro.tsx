"use client";

import { useSearchParams } from "next/navigation";
import { ErrorBox, Loading } from "@/components/states";
import { ButtonLink } from "@/components/ui";
import { FairCompanies, useFair } from "@/components/fair-companies";
import { Meeting, Steps } from "@/components/event-view";

const SLUG = /^[a-z0-9-]{3,40}$/;

/** The short context a phone sees after the QR: where you are, what your agent does, which companies are here. */
export function FairIntro({ slug, join = false, part = "all" }: { slug: string; join?: boolean; part?: "all" | "top" | "companies" }) {
  const { data, error, retry } = useFair(slug);
  if (part === "companies") return data ? <FairCompanies stands={data.stands} people={data.people} candidates={data.candidates} /> : null;
  if (error) return <ErrorBox message={error} onRetry={retry} />;
  if (!data) return <Loading label="Loading the fair…" shape="hero" />;
  const { event, stands, people } = data;
  if (part === "top")
    return (
      <section className="hero -mt-8 mx-[calc(50%-50vw)] sm:-mt-10">
        <div className="mx-auto max-w-5xl px-4 py-9 sm:px-6 sm:py-12">
          <p className="text-sm font-medium text-white/70">
            {event.name}
            {event.city ? `, ${event.city}` : ""}
          </p>
          <h1 className="mt-3 font-display text-[40px] font-semibold leading-none tracking-[-0.04em] text-balance sm:text-[56px]">Skip the queue.</h1>
          <p className="mt-4 max-w-[42ch] text-lg leading-snug text-white/80">
            Your agent talks to every stand first. A double yes gets you a reserved time and a brief.
          </p>
          <p className="mt-5 text-[15px] text-white/70 tabular-nums">
            {stands.length} {stands.length === 1 ? "person" : "people"} at the stands · {people} {people === 1 ? "candidate" : "candidates"} joined
          </p>
        </div>
      </section>
    );
  return (
    <div>
      <section className="hero -mt-8 mx-[calc(50%-50vw)] sm:-mt-10">
        <div className="mx-auto grid max-w-5xl items-center gap-12 px-4 py-12 sm:px-6 sm:py-16 lg:grid-cols-[minmax(0,1fr)_21rem]">
          <div>
          <p className="text-sm font-medium text-white/70">
            {event.name}
            {event.city ? `, ${event.city}` : ""}
          </p>
          <h1 className="mt-3 max-w-[18ch] font-display text-[40px] font-semibold leading-none tracking-[-0.04em] text-balance sm:text-[60px]">
            Skip the queue.
          </h1>
          <p className="mt-5 max-w-[42ch] text-lg leading-snug text-white/80">
            Your agent talks to every stand first. A double yes gets you a reserved time and a brief.
          </p>
          {join && (
            <div className="mt-8">
              {!("join_open" in event) || event.join_open ? (
                <ButtonLink href={`/join?event=${encodeURIComponent(event.id)}`}>Join the fair</ButtonLink>
              ) : (
                <p className="font-medium text-white">Sign-ups are closed for this fair.</p>
              )}
            </div>
          )}
          </div>
          <Meeting />
        </div>
      </section>
      <div className="py-8">
        <Steps />
      </div>
      <FairCompanies stands={stands} people={people} candidates={data.candidates} />
    </div>
  );
}

/** On /join: the fair's context above the form, only when the link names an event (`?event=<slug>`). */
export function FairIntroFromParams({ part = "top" }: { part?: "top" | "companies" }) {
  const raw = useSearchParams().get("event") ?? "";
  return SLUG.test(raw) ? <FairIntro slug={raw} part={part} /> : null;
}
