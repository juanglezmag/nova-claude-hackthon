"use client";

import { useCallback, useState } from "react";
import {
  bookStandMeeting,
  getAttendees,
  getEvent,
  getEventAttendees,
  getEventPublic,
  type Attendee,
  type EventInfo,
  type Intro,
} from "@/lib/api";
import { useLoad } from "@/lib/use-load";
import { useMyProfileId } from "@/lib/my-profile";
import { useIntros } from "@/lib/use-intros";
import { Avatar, Button, initials } from "@/components/ui";
import { ErrorBox } from "@/components/states";
import { MeetingBooked, bookedMeeting } from "@/components/meeting-booked";
import { partnerFor } from "@/lib/partners";
import { FloorPlanSheet } from "@/components/floor-plan";

/** First clause of the headline: "Hiring data engineers, Madrid" gives "Hiring data engineers". */
function short(headline: string) {
  return headline.split(/[,.;]/)[0].trim();
}

/** [chip label, one, many]: "1 engineer", "2 engineers". */
const KIND_LABEL: Record<string, [string, string, string]> = {
  student: ["Student", "student", "students"],
  hr: ["HR", "in HR", "in HR"],
  engineering: ["Engineering", "engineer", "engineers"],
  data: ["Data", "in data", "in data"],
  product: ["Product", "in product", "in product"],
  design: ["Design", "designer", "designers"],
  sales: ["Sales", "in sales", "in sales"],
  founder: ["Founder", "founder", "founders"],
};

/** Stands grouped by company, in the order the organiser listed them. A stand with no company is its own. */
function byCompany(stands: Attendee[]): [string, Attendee[]][] {
  const groups = new Map<string, Attendee[]>();
  const ordered = [...stands].sort((a, b) => (a.stand_order ?? 1e9) - (b.stand_order ?? 1e9));
  for (const s of ordered) {
    const key = s.company?.trim().toLowerCase() || `id:${s.id}`; // as the server: case-blind company, else the stand itself
    groups.set(key, [...(groups.get(key) ?? []), s]);
  }
  return [...groups.values()].map((team) => [team[0].company?.trim() || team[0].name, team]);
}

function NovaSeal({ compact = false }: { compact?: boolean }) {
  return (
    <span className="inline-flex shrink-0 items-center gap-1 rounded-full border border-[#12b5a5]/40 bg-[#e8faf7] px-1.5 py-0.5 text-xs font-medium text-[#0b6b62]">
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src="/partners/nova.svg" alt="" className="h-3.5 w-3.5 rounded-[3px]" />
      {compact ? "Nova" : "In Nova's network"}
    </span>
  );
}

function KindChip({ kind }: { kind?: string }) {
  const label = kind && KIND_LABEL[kind]?.[0];
  if (!label) return null;
  return <span className="shrink-0 rounded-full border border-line px-1.5 py-0.5 text-xs text-neutral-600">{label}</span>;
}

/** Who has joined as a candidate, by kind: "5 students · 3 engineers · 2 HR". */
function WhoIsHere({ candidates }: { candidates: Attendee[] }) {
  const counts = new Map<string, number>();
  for (const c of candidates) if (c.kind && KIND_LABEL[c.kind]) counts.set(c.kind, (counts.get(c.kind) ?? 0) + 1);
  const parts = [...counts.entries()].sort((a, b) => b[1] - a[1]).map(([k, n]) => `${n} ${KIND_LABEL[k][n === 1 ? 1 : 2]}`);
  if (!parts.length) return null;
  return <p className="text-sm text-neutral-600">{parts.join(" · ")}</p>;
}

interface Booking {
  pid: string;
  intros: Intro[];
  refresh: () => void;
}

/** C10, fair demo: an attendee books a meeting with a stand, matched or not. The company's yes is given. It books the
 * company's first listed stand; a meeting with any of its stands (#214: the team its hiring agent routed you to) counts. */
function BookStand({ standId, others, company, booking }: { standId: string; others: string[]; company: string; booking: Booking }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [made, setMade] = useState<Intro | null>(null);
  const existing = booking.intros.find((i) => (i.other_id === standId || others.includes(i.other_id)) && bookedMeeting(i)) ?? (made && bookedMeeting(made) ? made : undefined);
  if (existing) return <MeetingBooked intro={existing} pid={booking.pid} name={company} />;

  async function book() {
    setBusy(true);
    setError(null);
    try {
      setMade(await bookStandMeeting(standId, booking.pid));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not book the meeting.");
    } finally {
      setBusy(false);
      booking.refresh();
    }
  }

  return (
    <div className="space-y-3">
      <Button onClick={book} disabled={busy} className="w-full sm:w-auto">
        {busy ? "Booking…" : "Book a meeting"}
      </Button>
      {error && <ErrorBox message={error} />}
    </div>
  );
}

function WithBooking({ pid, children }: { pid: string; children: (b: Booking) => React.ReactNode }) {
  const { intros, refresh } = useIntros(pid);
  return <>{children({ pid, intros: intros ?? [], refresh })}</>;
}

/** The companies with a stand at this event: logo, the people at the stand, and the Nova fast track when it applies.
 *  An attendee on this device (not a stand) can book a meeting with each company. */
export function FairCompanies(props: { stands: Attendee[]; people: number; candidates?: Attendee[] }) {
  const myId = useMyProfileId();
  if (!myId || props.stands.some((s) => s.id === myId)) return <Companies {...props} booking={null} />;
  return <WithBooking pid={myId}>{(b) => <Companies {...props} booking={b} />}</WithBooking>;
}

function Companies({
  stands,
  people,
  candidates = [],
  booking,
}: {
  stands: Attendee[];
  people: number;
  candidates?: Attendee[];
  booking: Booking | null;
}) {
  const companies = byCompany(stands);
  const plan = companies.map(([company], i) => ({ n: i + 1, name: partnerFor(company)?.name ?? company }));
  const [mapOpen, setMapOpen] = useState(false);
  const [mapStand, setMapStand] = useState<number | null>(null);
  const showMap = (n: number | null) => {
    setMapStand(n);
    setMapOpen(true);
  };
  const closeMap = useCallback(() => setMapOpen(false), []);
  return (
    <section className="mx-[calc(50%-50vw)] border-t border-line pb-14 pt-10" aria-labelledby="companies-title">
      <div className="mx-auto max-w-5xl space-y-5 px-4 sm:px-6">
        <div className="space-y-2">
          <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
            <h2 id="companies-title" className="font-display text-xl font-semibold tracking-tight">
              Companies at this fair
            </h2>
            <div className="flex items-center gap-4">
              <p className="whitespace-nowrap text-[15px] text-neutral-500 tabular-nums">
                {people} {people === 1 ? "candidate" : "candidates"} joined
              </p>
              {companies.length > 0 && (
                <button
                  type="button"
                  onClick={() => showMap(null)}
                  className="inline-flex min-h-10 items-center gap-1.5 rounded-lg border border-ink/15 px-3 text-[14px] font-medium transition-[border-color,transform] duration-150 ease-[cubic-bezier(0.23,1,0.32,1)] hover:border-ink/40 active:scale-[0.97]"
                >
                  <MapIcon />
                  Floor plan
                </button>
              )}
            </div>
          </div>
          <WhoIsHere candidates={candidates} />
        </div>
        {stands.length === 0 ? (
          <p className="text-[15px] text-neutral-500">Stands are being set up.</p>
        ) : (
          <ul className="grid gap-3 sm:grid-cols-2">
            {companies.map(([company, team], i) => {
              const p = partnerFor(company);
              const viaNova = team.filter((t) => t.in_nova);
              // Stands come in the organiser's order, the company's hiring agent first: its wants say what the company looks for.
              const lookingFor = team.find((t) => t.looks_for?.length)?.looks_for ?? [];
              return (
                <li key={company} className="flex min-w-0 flex-col gap-4 rounded-xl border border-line bg-white p-5">
                  <div className="flex min-w-0 items-center gap-4">
                    {p ? (
                      // eslint-disable-next-line @next/next/no-img-element
                      <img src={p.logo} alt="" className="h-12 w-12 shrink-0 rounded-lg object-cover" />
                    ) : (
                      <span
                        aria-hidden
                        className="inline-flex h-12 w-12 shrink-0 items-center justify-center rounded-lg bg-ink font-display text-base font-semibold text-white"
                      >
                        {initials(company)}
                      </span>
                    )}
                    <div className="min-w-0">
                      <p title={company} className="line-clamp-2 break-words font-display text-lg font-semibold leading-tight tracking-tight">
                        {company}
                      </p>
                      <p className="mt-0.5 text-sm text-neutral-500 tabular-nums">
                        <button
                          type="button"
                          onClick={() => showMap(i + 1)}
                          aria-label={`Stand ${i + 1}: show it on the floor plan`}
                          className="-mx-1 -my-2 inline-flex items-center gap-1 rounded px-1 py-2 font-medium text-cobalt underline decoration-cobalt/30 underline-offset-[3px] transition-colors hover:decoration-cobalt"
                        >
                          <PinIcon />
                          Stand {i + 1}
                        </button>
                        {p && <span className="text-neutral-400"> · Hackathon partner</span>}
                      </p>
                    </div>
                  </div>
                  {p && (
                    <div className="space-y-1.5">
                      <p className="text-[15px] font-medium leading-snug">{p.tagline}</p>
                      <p className="line-clamp-2 text-[15px] leading-snug text-neutral-600">{p.about}</p>
                      {p.jobs && p.jobs.length > 0 && (
                        <div className="pt-2">
                          <p className="text-[13px] font-medium text-neutral-500">Hiring now</p>
                          <ul className="mt-0.5">
                            {p.jobs.slice(0, 2).map((j) => (
                              <li key={j.url} className="flex min-h-11 flex-wrap items-center gap-x-2 text-[15px] leading-snug">
                                <a href={j.url} target="_blank" rel="noopener" className="font-medium underline decoration-ink/30 underline-offset-4 hover:decoration-ink">
                                  {j.title}
                                  <span className="sr-only"> (opens in a new tab)</span>
                                </a>
                                <span className="text-sm text-neutral-500">{j.location}</span>
                              </li>
                            ))}
                          </ul>
                        </div>
                      )}
                      <p className="pt-1 text-[13px] leading-snug text-neutral-500">
                        {[p.sector, p.size, p.hq, p.stage].filter(Boolean).join(" · ")}
                      </p>
                      <a
                        href={p.website}
                        target="_blank"
                        rel="noopener"
                        className="inline-flex min-h-11 items-center text-[15px] font-medium underline decoration-ink/30 underline-offset-4 hover:decoration-ink"
                      >
                        {p.website.replace(/^https?:\/\/(www\.)?/, "")}
                        <span className="sr-only"> (opens in a new tab)</span>
                      </a>
                    </div>
                  )}
                  {lookingFor.length > 0 && (
                    <div>
                      <p className="text-[13px] font-medium text-neutral-500">Their agent looks for</p>
                      <ul className="mt-1 space-y-1">
                        {lookingFor.map((w, k) => (
                          <li key={`${w}-${k}`} className="flex gap-2 text-[15px] leading-snug">
                            <span aria-hidden className="mt-[0.55em] h-1.5 w-1.5 shrink-0 rounded-full bg-cobalt" />
                            <span className="line-clamp-2">{w}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                  <ul className="divide-y divide-line border-y border-line">
                    {team.map((t) => (
                      <li key={t.id} className="flex min-w-0 items-center gap-3 py-2.5">
                        <PersonPhoto name={t.name} photo={t.photo} />
                        <div className="min-w-0 flex-1">
                          <p title={t.name} className="line-clamp-2 break-words font-medium leading-snug">
                            {t.name}
                          </p>
                          <p className="truncate text-sm text-neutral-500">{t.headline ? short(t.headline) : "At the stand"}</p>
                        </div>
                        <div className="flex shrink-0 flex-col items-end gap-1 sm:flex-row sm:items-center">
                          <KindChip kind={t.kind} />
                          {t.in_nova && <NovaSeal compact />}
                        </div>
                      </li>
                    ))}
                  </ul>
                  {viaNova.length > 0 ? (
                    <p className="flex items-start gap-2 rounded-lg bg-[#e8faf7] px-3 py-2.5 text-sm text-[#0b4f48]">
                      {/* eslint-disable-next-line @next/next/no-img-element */}
                      <img src="/partners/nova.svg" alt="" className="mt-0.5 h-4 w-4 shrink-0 rounded-[3px]" />
                      <span>
                        <span className="font-semibold">Fast track with Nova.</span> {viaNova[0].name.split(" ")[0]} is in Nova&rsquo;s
                        network: a warmer way in than a cold intro.
                      </span>
                    </p>
                  ) : (
                    <p className="inline-flex items-center gap-2 text-sm text-neutral-600">
                      <span aria-hidden className="h-2 w-2 rounded-full bg-cobalt" />
                      {team.length === 1 ? "1 agent ready to talk to yours" : `${team.length} agents ready to talk to yours`}
                    </p>
                  )}
                  {booking && <BookStand standId={team[0].id} others={team.map((s) => s.id)} company={company} booking={booking} />}
                </li>
              );
            })}
          </ul>
        )}
      </div>
      <FloorPlanSheet stands={plan} open={mapOpen} selected={mapStand} onSelect={setMapStand} onClose={closeMap} />
    </section>
  );
}

function MapIcon() {
  return (
    <svg aria-hidden viewBox="0 0 24 24" className="h-4 w-4 fill-none stroke-current" strokeWidth={2} strokeLinejoin="round">
      <path d="M9 4 3 6v14l6-2 6 2 6-2V4l-6 2-6-2zM9 4v14M15 6v14" />
    </svg>
  );
}

function PinIcon() {
  return (
    <svg aria-hidden viewBox="0 0 24 24" className="h-3.5 w-3.5 fill-none stroke-current" strokeWidth={2.2}>
      <path d="M12 21s-7-6.2-7-11a7 7 0 0 1 14 0c0 4.8-7 11-7 11z" />
      <circle cx="12" cy="10" r="2.5" />
    </svg>
  );
}

// The join page mounts the fair twice (hero and company list): both share one load per event for a few seconds.
const fairLoads = new Map<string, { at: number; p: Promise<[EventInfo, Attendee[]]> }>();
const FAIR_SHARE_MS = 10_000;

function loadFair(slug?: string): Promise<[EventInfo, Attendee[]]> {
  const key = slug ?? "";
  const hit = fairLoads.get(key);
  if (hit && Date.now() - hit.at < FAIR_SHARE_MS) return hit.p;
  const p: Promise<[EventInfo, Attendee[]]> = slug
    ? Promise.all([getEventPublic(slug), getEventAttendees(slug)])
    : Promise.all([getEvent(), getAttendees()]);
  fairLoads.set(key, { at: Date.now(), p });
  p.catch(() => fairLoads.get(key)?.p === p && fairLoads.delete(key)); // not shared when it fails; a newer load stays
  return p;
}

/** Loads one event (or the default one) and its attendees; splits stands from people. */
export function useFair(slug?: string) {
  const fetchAll = useCallback(() => loadFair(slug), [slug]);
  const state = useLoad(fetchAll, "Could not load the event.");
  const data = state.data
    ? {
        event: state.data[0],
        stands: state.data[1].filter((a) => a.is_stand),
        people: state.data[1].filter((a) => !a.is_stand).length,
        candidates: state.data[1].filter((a) => !a.is_stand),
      }
    : null;
  return { ...state, data };
}

/** A stand person's LinkedIn photo; their initials when there is none or it fails to load (LinkedIn URLs expire). */
function PersonPhoto({ name, photo }: { name: string; photo?: string }) {
  const [broken, setBroken] = useState(false);
  if (!photo || broken) return <Avatar name={name} />;
  return (
    // eslint-disable-next-line @next/next/no-img-element
    <img src={photo} alt="" referrerPolicy="no-referrer" loading="lazy" onError={() => setBroken(true)} className="h-10 w-10 shrink-0 rounded-full object-cover" />
  );
}
