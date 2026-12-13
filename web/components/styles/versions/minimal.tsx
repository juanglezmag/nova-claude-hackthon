"use client";

import type { ReactNode } from "react";
import type { ScreenProps, StyleVersion } from "../types";

// Clean minimal: no boxes, lines, chips or avatars. Space, one left edge and type size do all the work.
// One typeface, two weights (normal and semibold), one accent used once per screen.

const focus = "focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-ink";
const accent = "text-[#1a46c4]"; // 7.6:1 on white
const link = "underline decoration-neutral-400 underline-offset-4 group-hover:decoration-ink hover:decoration-ink";

function Frame({ children }: { children: ReactNode }) {
  return (
    <div className="min-h-full bg-white font-sans text-[16px] leading-6 text-ink">
      <div className="mx-auto max-w-4xl px-6 py-8 @2xl:px-10 @2xl:py-14">{children}</div>
    </div>
  );
}

/** A narrow label column on the wide size, stacked above the content on the phone. */
function Row({ label, children, className = "" }: { label?: string; children: ReactNode; className?: string }) {
  return (
    <section className={`grid gap-y-2 @2xl:grid-cols-[9rem_minmax(0,1fr)] @2xl:gap-x-10 ${className}`}>
      {label ? <h4 className="text-sm font-normal leading-6 text-neutral-600 @2xl:pt-1">{label}</h4> : <span aria-hidden="true" className="hidden @2xl:block" />}
      <div className="min-w-0">{children}</div>
    </section>
  );
}

function Back({ onClick, children }: { onClick: () => void; children: ReactNode }) {
  return (
    <Row className="mb-10 @2xl:mb-14">
      <button onClick={onClick} className={`group -ml-1 inline-flex min-h-11 items-center px-1 text-neutral-600 hover:text-ink ${focus}`}>
        <span aria-hidden="true" className="mr-2">←</span>
        <span className={link}>{children}</span>
      </button>
    </Row>
  );
}

function Lines({ items }: { items: string[] }) {
  return <ul className="space-y-2">{items.map((w) => <li key={w}>{w}</li>)}</ul>;
}

function Results({ data, go }: ScreenProps) {
  const { seeker } = data;
  const [first, ...rest] = seeker.matches;
  const m = first.meeting;
  return (
    <Frame>
      <Row label="Your next meeting" className="mb-16">
        <button onClick={() => go("match")} className={`group block w-full text-left ${focus}`}>
          <h3 className="text-6xl font-semibold leading-none tracking-tight tabular-nums @2xl:text-7xl">
            <span className={accent}>{m?.time}</span>
          </h3>
          <span className="mt-4 block text-xl font-semibold">{m?.day} · {m?.place}</span>
          <span className="block text-neutral-600">{m?.status}</span>
          <span className="mt-6 block min-h-11 py-2">
            <span className={`font-semibold ${link}`}>{first.company}</span>
            <span className="block text-neutral-600">{first.role}</span>
            <span className="block text-neutral-600">Fit {first.score} of 100</span>
          </span>
        </button>
      </Row>

      <Row label="Also worth meeting" className="mb-16">
        <ul className="space-y-2">
          {rest.map((x) => (
            <li key={x.id}>
              <button onClick={() => go("match")} className={`group grid min-h-11 w-full gap-y-1 py-3 text-left @2xl:grid-cols-[minmax(0,1fr)_16rem] @2xl:gap-x-8 ${focus}`}>
                <span className="min-w-0">
                  <span className={`font-semibold ${link}`}>{x.company}</span>
                  <span className="block text-neutral-600">{x.role}</span>
                </span>
                <span className="text-neutral-600 @2xl:text-right">
                  <span className="block">Fit {x.score} of 100</span>
                  <span className="block">{x.meeting ? `${x.meeting.day} ${x.meeting.time} · ${x.meeting.place} · ${x.meeting.status}` : "No time yet"}</span>
                </span>
              </button>
            </li>
          ))}
        </ul>
      </Row>

      <Row label="Your agent said no">
        {seeker.saidNo.map((n) => <p key={n.company}><span className="font-semibold">{n.company}.</span> <span className="text-neutral-600">{n.reason}</span></p>)}
        <p className="mt-6 text-sm text-neutral-600">{seeker.conversations} conversations at {data.event}</p>
      </Row>
    </Frame>
  );
}

function Match({ data, go }: ScreenProps) {
  const m = data.seeker.matches[0];
  return (
    <Frame>
      <Back onClick={() => go("results")}>Back to results</Back>
      <Row className="mb-12">
        <h3 className="text-3xl font-semibold leading-9 tracking-tight">{m.company}</h3>
        <p className="text-neutral-600">{m.role}</p>
        <p className="text-neutral-600">Fit {m.score} of 100</p>
      </Row>
      {m.meeting && (
        <Row label="Your time" className="mb-12">
          <p className={`text-6xl font-semibold leading-none tracking-tight tabular-nums ${accent}`}>{m.meeting.time}</p>
          <p className="mt-4 text-xl font-semibold">{m.meeting.day} · {m.meeting.place}</p>
          <p className="text-neutral-600">{m.meeting.status}</p>
        </Row>
      )}
      <Row label="Ask them first" className="mb-12">
        <p className="text-xl font-semibold leading-8">{m.ask}</p>
      </Row>
      <Row label="Why you fit" className="mb-12">
        <Lines items={m.why} />
      </Row>
      <Row label="How good a fit">
        <p>Good for you: {m.goodForYou} of 5</p>
        <p>Good for them: {m.goodForThem} of 5</p>
      </Row>
    </Frame>
  );
}

function Shortlist({ data, go }: ScreenProps) {
  const r = data.recruiter;
  const open = r.candidates.filter((c) => c.status === "Needs your answer");
  const others = r.candidates.filter((c) => c.status !== "Needs your answer");
  return (
    <Frame>
      <Row className="mb-12">
        <h3 className="text-3xl font-semibold leading-9 tracking-tight">{r.company}</h3>
        <p className="text-neutral-600">{r.role} · {data.event}</p>
        <p className="mt-4 text-neutral-600">
          {r.talked} candidates talked to · {r.goodFits} good fits · {r.meetings} meetings · {r.waiting} waiting for you
        </p>
      </Row>

      <Row label="Needs your answer" className="mb-16">
        <p className={`mb-2 text-6xl font-semibold leading-none tabular-nums ${accent}`} aria-hidden="true">{open.length}</p>
        <ul className="space-y-2">
          {open.map((c) => (
            <li key={c.id}>
              <button onClick={() => go("brief")} className={`group grid min-h-11 w-full gap-y-1 py-3 text-left @2xl:grid-cols-[minmax(0,1fr)_9rem] @2xl:gap-x-8 ${focus}`}>
                <span className="min-w-0">
                  <span className={`text-xl font-semibold ${link}`}>{c.name}</span>
                  <span className="block text-neutral-600">{c.headline}</span>
                </span>
                <span className="text-neutral-600 @2xl:text-right">
                  <span className="block">Fit {c.score} of 100</span>
                  <span className="block">{c.status}</span>
                </span>
              </button>
            </li>
          ))}
        </ul>
      </Row>

      <Row label="Already decided">
        <ul className="space-y-2">
          {others.map((c) => (
            <li key={c.id}>
              <button onClick={() => go("brief")} className={`group grid min-h-11 w-full gap-y-1 py-3 text-left @2xl:grid-cols-[minmax(0,1fr)_9rem] @2xl:gap-x-8 ${focus}`}>
                <span className="min-w-0">
                  <span className={`font-semibold ${link}`}>{c.name}</span>
                  <span className="block text-neutral-600">{c.headline}</span>
                </span>
                <span className="text-neutral-600 @2xl:text-right">
                  <span className="block">Fit {c.score} of 100</span>
                  <span className="block">{c.status}{c.time ? ` · ${c.time}` : ""}</span>
                </span>
              </button>
            </li>
          ))}
        </ul>
      </Row>
    </Frame>
  );
}

function Brief({ data, go }: ScreenProps) {
  const c = data.recruiter.candidates[1];
  return (
    <Frame>
      <Back onClick={() => go("shortlist")}>Back to the list</Back>
      <Row className="mb-12">
        <h3 className="text-3xl font-semibold leading-9 tracking-tight">{c.name}</h3>
        <p className="text-neutral-600">{c.headline}</p>
        <p className="text-neutral-600">Fit {c.score} of 100 · {c.status}</p>
      </Row>
      <Row label="Why they fit" className="mb-12">
        <Lines items={c.why} />
      </Row>
      <Row label="Worth checking" className="mb-12">
        <p>{c.check}</p>
      </Row>
      <Row label="A first question" className="mb-14">
        <p className="text-xl font-semibold leading-8">{c.ask}</p>
      </Row>
      <Row label="Your answer">
        <div className="flex flex-wrap items-center gap-x-8 gap-y-2">
          <button onClick={() => go("shortlist")} className={`min-h-11 bg-[#1a46c4] px-6 font-semibold text-white hover:bg-ink ${focus}`}>Accept</button>
          <button onClick={() => go("shortlist")} className={`group min-h-11 ${focus}`}><span className={`font-semibold ${link}`}>Decline</span></button>
        </div>
      </Row>
    </Frame>
  );
}

const minimal: StyleVersion = {
  slug: "minimal",
  name: "Clean minimal",
  idea: "No boxes or decoration: space, one left edge and type size show what matters, and one blue marks the thing to act on.",
  differences: ["No cards, lines, chips or avatars", "One typeface, two weights, one blue per screen", "Wide size uses a label column and a content column"],
  screens: { results: Results, match: Match, shortlist: Shortlist, brief: Brief },
};
export default minimal;
