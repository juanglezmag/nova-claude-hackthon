"use client";

import { useSearchParams } from "next/navigation";
import { ErrorBox, Loading } from "@/components/states";
import { ButtonLink } from "@/components/ui";
import { FairCompanies, useFair } from "@/components/fair-companies";
import { Meeting, Steps } from "@/components/event-view";

const SLUG = /^[a-z0-9-]{3,40}$/;

/** The short context a phone sees after the QR: where you are, what your agent does, which companies are here. */
export function FairIntro({ slug, join = false }: { slug: string; join?: boolean }) {
  const { data, error, retry } = useFair(slug);
  if (error) return <ErrorBox message={error} onRetry={retry} />;
  if (!data) return <Loading label="Loading the fair…" />;
  const { event, stands, people } = data;
  return (
    <div>
      <section className="-mt-8 mx-[calc(50%-50vw)] bg-mint sm:-mt-10">
        <div className="mx-auto grid max-w-5xl items-center gap-10 px-4 py-10 sm:px-6 sm:py-12 lg:grid-cols-[minmax(0,1fr)_18rem]">
          <div>
          <p className="text-[15px] font-medium">
            {event.name}
            {event.city ? `, ${event.city}` : ""}
          </p>
          <h1 className="mt-2 max-w-[18ch] font-display text-[36px] font-bold leading-[1.04] tracking-tight text-balance sm:text-[52px]">
            Skip the queue.
          </h1>
          <p className="mt-4 max-w-[42ch] text-lg leading-snug">
            Your agent talks to every company first. If both sides say yes, you get a time at their stand.
          </p>
          {join && (
            <div className="mt-6">
              {!("join_open" in event) || event.join_open ? (
                <ButtonLink href={`/join?event=${encodeURIComponent(event.id)}`}>Join the fair</ButtonLink>
              ) : (
                <p className="font-medium">Sign-ups are closed for this fair.</p>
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
      <FairCompanies stands={stands} people={people} />
    </div>
  );
}

/** On /join: the fair's context above the form, only when the link names an event (`?event=<slug>`). */
export function FairIntroFromParams() {
  const raw = useSearchParams().get("event") ?? "";
  return SLUG.test(raw) ? <FairIntro slug={raw} /> : null;
}
