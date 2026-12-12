"use client";

import { ErrorBox, Loading } from "@/components/states";
import { ButtonLink } from "@/components/ui";
import { FairCompanies, useFair } from "@/components/fair-companies";
import { Meeting, Steps } from "@/components/event-view";
import { candidateStats } from "@/lib/join";

/** The short context a phone sees after the QR: where you are, what your agent does, which companies are here. */
export function FairIntro({ slug, join = false, part = "all" }: { slug: string; join?: boolean; part?: "all" | "top" | "companies" }) {
  const { data, error, retry } = useFair(slug);
  if (part === "companies") return data ? <FairCompanies stands={data.stands} candidates={data.candidates} /> : null;
  if (error) return <ErrorBox message={error} onRetry={retry} />;
  if (!data) return <Loading label="Loading the fair…" shape="hero" />;
  const { event, stands, candidates } = data;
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
            Find relevant stands and get a question to ask at each one.
          </p>
          <p className="mt-5 text-[15px] text-white/70 tabular-nums">
            {stands.length} {stands.length === 1 ? "stand agent" : "stand agents"} · {candidateStats(candidates).label}
          </p>
        </div>
      </section>
    );
  return (
    <div>
      <section className="hero -mt-8 mx-[calc(50%-50vw)] sm:-mt-10">
        <div className="mx-auto grid max-w-5xl items-center gap-7 px-4 py-8 sm:px-6 sm:py-16 lg:grid-cols-[minmax(0,1fr)_21rem] lg:gap-12">
          <div>
          <p className="text-sm font-medium text-white/70">
            {event.name}
            {event.city ? `, ${event.city}` : ""}
          </p>
          <h1 className="mt-3 max-w-[18ch] font-display text-[40px] font-semibold leading-none tracking-[-0.04em] text-balance sm:text-[60px]">
            Skip the queue.
          </h1>
          <p className="mt-5 max-w-[42ch] text-lg leading-snug text-white/80">
            Your agent checks the fit with selected stands. Review proposed meetings and see what to ask first.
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
      <FairCompanies stands={stands} candidates={candidates} />
    </div>
  );
}
