"use client";

import { useSyncExternalStore } from "react";
import type { CSSProperties, ReactNode } from "react";
import type { Screen, ScreenProps, StyleVersion } from "../types";
import type { SampleMatch, SampleCandidate } from "../sample";

// White label: one layout, any brand. A brand is one small object (about ten values). The component code never names a brand:
// it only reads CSS variables that are set on the root element. Four invented brands plus "Your colour", where every other
// colour is derived from the one the user picks, so that no colour can break the page.

// ---------- colour maths ----------

const WHITE = "#ffffff";
const BLACK = "#000000";

function rgb(hex: string): [number, number, number] {
  const h = /^#[0-9a-f]{6}$/i.test(hex) ? hex.slice(1) : "777777";
  return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)];
}
function toHex(c: number[]): string {
  return "#" + c.map((v) => Math.round(Math.min(255, Math.max(0, v))).toString(16).padStart(2, "0")).join("");
}
function mix(a: string, b: string, t: number): string {
  const x = rgb(a);
  const y = rgb(b);
  return toHex(x.map((v, i) => v * (1 - t) + y[i] * t));
}
function lum(hex: string): number {
  const [r, g, b] = rgb(hex).map((v) => {
    const c = v / 255;
    return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}
function ratio(a: string, b: string): number {
  const x = lum(a);
  const y = lum(b);
  return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05);
}
/** Black or white, whichever is more readable on this colour. The better one is always at least 4.5 to 1. */
function textOn(bg: string): string {
  return ratio(WHITE, bg) >= ratio(BLACK, bg) ? WHITE : BLACK;
}
/** Moves a colour toward `toward` until it reads at 4.5 to 1 on every background given. */
function readable(fg: string, bgs: string[], toward: string): string {
  let c = fg;
  for (let i = 0; i < 40; i++) {
    if (bgs.every((b) => ratio(c, b) >= 4.5)) return c;
    c = mix(c, toward, 0.1);
  }
  return toward;
}

// ---------- brands ----------

interface Brand {
  label: string; // short name in the switcher
  name: string; // the organiser's name
  mark: string; // path of the mark, drawn in a 32 x 32 box
  bg: string;
  card: string;
  ink: string;
  accent: string;
  radius: number; // px
  pad: number; // rem, the density
  font: string;
  upper: boolean; // headings in capitals
  track: string; // letter spacing of headings
  weight: number; // weight of headings
  h1: string; // size of the main heading
  head: "band" | "ink" | "plain"; // the header: accent band, dark band or plain line
  center: boolean; // header centred
}

const SANS = 'ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif';

const BRANDS: Brand[] = [
  {
    label: "University", name: "Universidad Aldara",
    mark: "M16 3 3 10v2h26v-2L16 3Zm-10 11v10h4V14H6Zm8 0v10h4V14h-4Zm8 0v10h4V14h-4ZM4 26v3h24v-3H4Z",
    bg: "#F6F3EC", card: "#FFFFFF", ink: "#1B2233", accent: "#1F3A6E", radius: 4, pad: 1.25,
    font: 'Georgia, "Times New Roman", serif', upper: false, track: "0", weight: 700, h1: "2.25rem", head: "band", center: false,
  },
  {
    label: "Tech fair", name: "Voltmark Tech Fair",
    mark: "M16 2 28 9v14l-12 7L4 23V9l12-7Zm0 7-6 3.5v7L16 23l6-3.5v-7L16 9Z",
    bg: "#0A0F1A", card: "#121A2B", ink: "#E4ECF8", accent: "#35E0A1", radius: 0, pad: 0.875,
    font: 'ui-monospace, "SF Mono", Menlo, Consolas, monospace', upper: true, track: "0.04em", weight: 700, h1: "1.75rem", head: "plain", center: false,
  },
  {
    label: "City fair", name: "Ciudad Abierta Empleo",
    mark: "M4 20a12 12 0 0 1 24 0H4Zm0 3h5v6H4v-6Zm7 0h5v6h-5v-6Zm7 0h5v6h-5v-6Zm7 0h3v6h-3v-6Z",
    bg: "#FFF3DC", card: "#FFFFFF", ink: "#2B1B12", accent: "#D2410F", radius: 20, pad: 1.25,
    font: 'ui-rounded, "Trebuchet MS", "Segoe UI", sans-serif', upper: false, track: "-0.01em", weight: 800, h1: "2.5rem", head: "ink", center: false,
  },
  {
    label: "Hotel group", name: "Maison Verrier Hospitality",
    mark: "M16 2 28 16 16 30 4 16 16 2Zm0 7L9.5 16 16 23l6.5-7L16 9Z",
    bg: "#15110E", card: "#1E1814", ink: "#F2E9DA", accent: "#C8A15A", radius: 2, pad: 1.75,
    font: 'Georgia, "Times New Roman", serif', upper: true, track: "0.16em", weight: 400, h1: "1.875rem", head: "plain", center: true,
  },
];

const CUSTOM_LABEL = "Your colour";

function customBrand(color: string): Brand {
  return {
    label: CUSTOM_LABEL, name: "Your organisation",
    mark: "M16 3a13 13 0 1 0 0 26 13 13 0 0 0 0-26Zm0 8a5 5 0 1 1 0 10 5 5 0 0 1 0-10Z",
    bg: mix(WHITE, color, 0.07), card: WHITE, ink: "#16181D", accent: color, radius: 12, pad: 1.25,
    font: SANS, upper: false, track: "-0.01em", weight: 700, h1: "2.25rem", head: "band", center: false,
  };
}

/** The whole look as CSS variables. Every text colour is checked against the colours it sits on. */
function cssVars(b: Brand): CSSProperties {
  const tint = mix(b.card, b.accent, 0.14);
  const mute = readable(mix(b.ink, b.bg, 0.4), [b.bg, b.card], b.ink);
  const acText = readable(b.accent, [b.bg, b.card, tint], b.ink);
  const on = textOn(b.accent);
  const head = b.head === "band" ? { bg: b.accent, on } : b.head === "ink" ? { bg: b.ink, on: textOn(b.ink) } : { bg: b.card, on: b.ink };
  const v: Record<string, string> = {
    "--bg": b.bg, "--card": b.card, "--ink": b.ink, "--mute": mute, "--line": mix(b.bg, b.ink, 0.28),
    "--ac": b.accent, "--on": on, "--act": acText, "--tint": tint,
    "--hbg": head.bg, "--hon": head.on, "--hline": b.head === "plain" ? b.accent : head.bg,
    "--r": `${b.radius}px`, "--p": `${b.pad}rem`, "--g": `${b.pad * 0.8}rem`,
    "--hf": b.font, "--tt": b.upper ? "uppercase" : "none", "--ls": b.track, "--hw": String(b.weight), "--h1": b.h1,
    fontFamily: b.font,
  };
  return v as CSSProperties;
}

// ---------- the small store: the chosen brand survives moving between screens ----------

interface Choice { index: number; color: string }
const INITIAL: Choice = { index: 0, color: "#7B3FE4" };
let choice: Choice = INITIAL;
const listeners = new Set<() => void>();
function setChoice(next: Partial<Choice>) {
  choice = { ...choice, ...next };
  listeners.forEach((l) => l());
}
function subscribe(l: () => void) {
  listeners.add(l);
  return () => { listeners.delete(l); };
}
const getSnapshot = () => choice;
const getServerSnapshot = () => INITIAL;

// ---------- pieces ----------

const focus = "focus-visible:outline focus-visible:outline-[3px] focus-visible:outline-offset-2 focus-visible:outline-[color:var(--ink)]";
const motion = "transition-colors motion-reduce:transition-none";
const card = "rounded-[var(--r)] border border-[color:var(--line)] bg-[var(--card)] p-[var(--p)]";
const headStyle: CSSProperties = { fontFamily: "var(--hf)", textTransform: "var(--tt)" as CSSProperties["textTransform"], letterSpacing: "var(--ls)", fontWeight: "var(--hw)" as unknown as number };

function Mark({ d }: { d: string }) {
  return <svg viewBox="0 0 32 32" width="32" height="32" aria-hidden="true" className="shrink-0"><path d={d} fill="currentColor" fillRule="evenodd" /></svg>;
}

function Switcher({ brand }: { brand: Choice }) {
  const all = [...BRANDS.map((b) => b.label), CUSTOM_LABEL];
  return (
    <div className="border-b border-[color:var(--line)] bg-[var(--card)]">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-2 px-4 py-2 @2xl:px-6">
        <span className="text-sm font-semibold text-[color:var(--mute)]">Brand:</span>
        {all.map((label, i) => {
          const on = brand.index === i;
          return (
            <button
              key={label}
              type="button"
              aria-pressed={on}
              onClick={() => setChoice({ index: i })}
              className={`min-h-11 rounded-full border-2 px-4 text-sm font-semibold ${motion} ${focus} ${on ? "border-[color:var(--ac)] bg-[var(--ac)] text-[color:var(--on)]" : "border-[color:var(--line)] bg-transparent text-[color:var(--ink)] hover:border-[color:var(--ink)]"}`}
            >
              {label}
            </button>
          );
        })}
        <label className="flex min-h-11 items-center gap-2 text-sm font-medium">
          <span>Pick a colour</span>
          <input
            type="color"
            value={brand.color}
            onChange={(e) => setChoice({ index: BRANDS.length, color: e.target.value })}
            className={`h-11 w-14 cursor-pointer rounded border-2 border-[color:var(--line)] bg-transparent p-0.5 ${focus}`}
          />
        </label>
      </div>
    </div>
  );
}

const NAV: { id: Screen; label: string }[] = [
  { id: "results", label: "Results" },
  { id: "match", label: "One match" },
  { id: "shortlist", label: "Shortlist" },
  { id: "brief", label: "Brief" },
];

function Frame({ here, go, event, children }: { here: Screen; go: (s: Screen) => void; event: string; children: ReactNode }) {
  const c = useSyncExternalStore(subscribe, getSnapshot, getServerSnapshot);
  const b = c.index < BRANDS.length ? BRANDS[c.index] : customBrand(c.color);
  return (
    <div style={cssVars(b)} className="min-h-full overflow-x-hidden bg-[var(--bg)] text-[color:var(--ink)]">
      <Switcher brand={c} />
      <header className="border-b-4 border-[color:var(--hline)] bg-[var(--hbg)] text-[color:var(--hon)]">
        <div className={`mx-auto flex max-w-6xl items-center gap-3 px-4 py-[var(--g)] @2xl:px-6 ${b.center ? "flex-col text-center" : ""}`}>
          <Mark d={b.mark} />
          <div className="min-w-0">
            <p className="break-words text-lg font-bold leading-tight" style={headStyle}>{b.name}</p>
            <p className="text-sm">{event}</p>
          </div>
        </div>
      </header>
      <nav aria-label="Screens" className="mx-auto flex max-w-6xl flex-wrap gap-2 px-4 pt-4 @2xl:px-6">
        {NAV.map((n) => (
          <button
            key={n.id}
            type="button"
            onClick={() => go(n.id)}
            aria-current={n.id === here ? "page" : undefined}
            className={`min-h-11 rounded-[var(--r)] border px-4 text-sm font-semibold ${motion} ${focus} ${n.id === here ? "border-[color:var(--ac)] bg-[var(--ac)] text-[color:var(--on)]" : "border-[color:var(--line)] bg-[var(--card)] text-[color:var(--ink)] hover:border-[color:var(--ink)]"}`}
          >
            {n.label}
          </button>
        ))}
      </nav>
      <main className="mx-auto max-w-6xl space-y-[var(--g)] px-4 py-[var(--g)] @2xl:px-6 @2xl:py-[var(--p)]">{children}</main>
      <footer className="mx-auto max-w-6xl px-4 pb-6 pt-2 text-xs text-[color:var(--mute)] @2xl:px-6">Powered by Beforehand</footer>
    </div>
  );
}

function H1({ children, sub }: { children: ReactNode; sub?: ReactNode }) {
  return (
    <div className="space-y-1">
      <h3 className="break-words leading-tight" style={{ ...headStyle, fontSize: "var(--h1)" }}>{children}</h3>
      {sub && <p className="text-[color:var(--mute)]">{sub}</p>}
    </div>
  );
}

function H4({ children }: { children: ReactNode }) {
  return <h4 className="text-sm text-[color:var(--act)]" style={{ ...headStyle, fontWeight: 700 }}>{children}</h4>;
}

function Back({ onClick, children }: { onClick: () => void; children: ReactNode }) {
  return <button type="button" onClick={onClick} className={`inline-flex min-h-11 items-center rounded-[var(--r)] font-semibold text-[color:var(--act)] underline underline-offset-4 ${focus}`}>{children}</button>;
}

function Initials({ name }: { name: string }) {
  const t = name.split(/\s+/).map((w) => w[0]).slice(0, 2).join("");
  return <span aria-hidden="true" className="flex h-11 w-11 shrink-0 items-center justify-center rounded-[var(--r)] bg-[var(--ac)] text-sm font-bold text-[color:var(--on)]">{t}</span>;
}

function Score({ n }: { n: number }) {
  return <span className="shrink-0 text-xl font-bold tabular-nums" style={headStyle}>{n}<span className="text-sm font-normal text-[color:var(--mute)]">/100</span></span>;
}

function Dots({ label, n }: { label: string; n: number }) {
  return (
    <p className="flex items-center gap-2 text-sm font-medium text-[color:var(--mute)]">
      {label}
      <span role="img" aria-label={`${n} out of 5`} className="flex gap-1">
        {[1, 2, 3, 4, 5].map((i) => <span key={i} className={`h-3 w-3 rounded-full ${i <= n ? "bg-[var(--act)]" : "bg-[var(--line)]"}`} />)}
      </span>
    </p>
  );
}

function Chip({ children }: { children: ReactNode }) {
  return <span className="inline-block rounded-full border border-[color:var(--act)] bg-[var(--tint)] px-3 py-0.5 text-sm font-semibold text-[color:var(--ink)]">{children}</span>;
}

function Why({ title, items }: { title: string; items: string[] }) {
  return <div className="space-y-2"><H4>{title}</H4><ul className="list-disc space-y-1 pl-5 marker:text-[color:var(--act)]">{items.map((w) => <li key={w}>{w}</li>)}</ul></div>;
}

function Meeting({ m, big }: { m: NonNullable<SampleMatch["meeting"]>; big?: boolean }) {
  return (
    <div className="flex items-center justify-between gap-3 rounded-[var(--r)] bg-[var(--tint)] p-3">
      <div>
        <p className={`${big ? "text-2xl" : "text-base"} font-bold tabular-nums`} style={headStyle}>{m.time}</p>
        <p className="text-sm">{m.day} · {m.place}</p>
      </div>
      <Chip>{m.status}</Chip>
    </div>
  );
}

// ---------- screens ----------

function Results({ data, go }: ScreenProps) {
  const { seeker } = data;
  return (
    <Frame here="results" go={go} event={data.event}>
      <H1 sub={`${seeker.name}: your agent had ${seeker.conversations} conversations at ${data.event}.`}>{seeker.matches.length} worth meeting</H1>
      <ul className="grid gap-[var(--g)] @2xl:grid-cols-3">
        {seeker.matches.map((m) => (
          <li key={m.id} className="flex">
            <button type="button" onClick={() => go("match")} className={`${card} flex w-full flex-col gap-3 text-left ${motion} ${focus} hover:border-[color:var(--ac)]`}>
              <span className="flex items-start gap-3">
                <Initials name={m.company} />
                <span className="min-w-0 flex-1">
                  <span className="block break-words font-bold">{m.company}</span>
                  <span className="block text-sm text-[color:var(--mute)]">{m.team}</span>
                  <span className="block break-words">{m.role}</span>
                </span>
                <Score n={m.score} />
              </span>
              {m.meeting
                ? <span className="mt-auto flex items-center justify-between gap-3 border-t border-[color:var(--line)] pt-3 text-sm"><span>{m.meeting.time} · {m.meeting.place}</span><Chip>{m.meeting.status}</Chip></span>
                : <span className="mt-auto border-t border-[color:var(--line)] pt-3 text-sm text-[color:var(--mute)]">No time reserved yet</span>}
            </button>
          </li>
        ))}
      </ul>
      <section className={card}>
        <H4>Your agent said no for you</H4>
        <div className="mt-2 space-y-1">
          {seeker.saidNo.map((n) => <p key={n.company}><b>{n.company}.</b> <span className="text-[color:var(--mute)]">{n.reason}</span></p>)}
        </div>
      </section>
    </Frame>
  );
}

function Match({ data, go }: ScreenProps) {
  const m = data.seeker.matches[0];
  return (
    <Frame here="match" go={go} event={data.event}>
      <Back onClick={() => go("results")}>Back to results</Back>
      <div className="grid gap-[var(--g)] @2xl:grid-cols-5">
        <section className={`${card} space-y-4 @2xl:col-span-2`}>
          <div className="flex items-start gap-3">
            <Initials name={m.company} />
            <div className="min-w-0 flex-1"><h3 className="break-words text-xl" style={headStyle}>{m.company}</h3><p className="text-sm text-[color:var(--mute)]">{m.team}</p><p className="break-words">{m.role}</p></div>
            <Score n={m.score} />
          </div>
          {m.meeting && <Meeting m={m.meeting} big />}
          <div className="flex flex-wrap gap-x-6 gap-y-2"><Dots label="Good for you" n={m.goodForYou} /><Dots label="Good for them" n={m.goodForThem} /></div>
        </section>
        <section className={`${card} space-y-5 @2xl:col-span-3`}>
          <div className="space-y-2"><H4>Ask them first</H4><p className="text-xl font-medium leading-snug">{m.ask}</p></div>
          <Why title="Why you fit" items={m.why} />
        </section>
      </div>
    </Frame>
  );
}

function Stat({ n, label }: { n: number; label: string }) {
  return <div className={`${card} flex flex-col-reverse justify-end`}><dt className="text-sm text-[color:var(--mute)]">{label}</dt><dd className="text-3xl font-bold tabular-nums" style={headStyle}>{n}</dd></div>;
}

function Shortlist({ data, go }: ScreenProps) {
  const r = data.recruiter;
  return (
    <Frame here="shortlist" go={go} event={data.event}>
      <H1 sub={`${r.name} · ${r.role} · ${data.event}`}>{r.company}</H1>
      <dl className="grid grid-cols-2 gap-[var(--g)] @2xl:grid-cols-4">
        <Stat n={r.talked} label="Candidates talked to" /><Stat n={r.goodFits} label="Good fits" /><Stat n={r.meetings} label="Meetings" /><Stat n={r.waiting} label="Waiting for you" />
      </dl>
      <ul className="grid gap-[var(--g)] @2xl:grid-cols-2">
        {r.candidates.map((c) => (
          <li key={c.id} className="flex">
            <button type="button" onClick={() => go("brief")} className={`${card} flex w-full items-center gap-3 text-left ${motion} ${focus} hover:border-[color:var(--ac)]`}>
              <Initials name={c.name} />
              <span className="min-w-0 flex-1">
                <span className="block break-words font-bold">{c.name}</span>
                <span className="block break-words text-sm text-[color:var(--mute)]">{c.headline}</span>
                <span className="mt-1.5 block text-sm">{c.status}{c.time ? ` · ${c.time}` : ""}</span>
              </span>
              <Score n={c.score} />
            </button>
          </li>
        ))}
      </ul>
    </Frame>
  );
}

function Brief({ data, go }: ScreenProps) {
  const c: SampleCandidate = data.recruiter.candidates[1];
  return (
    <Frame here="brief" go={go} event={data.event}>
      <Back onClick={() => go("shortlist")}>Back to the list</Back>
      <div className="grid gap-[var(--g)] @2xl:grid-cols-5">
        <section className={`${card} space-y-4 @2xl:col-span-2`}>
          <div className="flex items-start gap-3">
            <Initials name={c.name} />
            <div className="min-w-0 flex-1"><h3 className="break-words text-xl" style={headStyle}>{c.name}</h3><p className="break-words text-sm text-[color:var(--mute)]">{c.headline}</p></div>
            <Score n={c.score} />
          </div>
          <p><Chip>{c.status}</Chip></p>
          <div className="flex flex-col gap-3 @2xl:flex-row @2xl:flex-wrap">
            <button type="button" onClick={() => go("shortlist")} className={`min-h-11 flex-1 rounded-[var(--r)] border-2 border-[color:var(--ac)] bg-[var(--ac)] px-5 font-bold text-[color:var(--on)] ${motion} ${focus}`}>Accept</button>
            <button type="button" onClick={() => go("shortlist")} className={`min-h-11 flex-1 rounded-[var(--r)] border-2 border-[color:var(--ink)] bg-transparent px-5 font-bold text-[color:var(--ink)] ${motion} ${focus}`}>Decline</button>
          </div>
        </section>
        <section className={`${card} space-y-5 @2xl:col-span-3`}>
          <Why title="Why they fit" items={c.why} />
          <div className="space-y-2"><H4>Worth checking</H4><p>{c.check}</p></div>
          <div className="space-y-2"><H4>A first question</H4><p className="text-xl font-medium leading-snug">{c.ask}</p></div>
        </section>
      </div>
    </Frame>
  );
}

const whiteLabel: StyleVersion = {
  slug: "white-label",
  name: "White label",
  idea: "One layout that takes on the colour, shape and voice of whoever organises the fair.",
  differences: ["A brand switcher changes colour, corners, type, spacing and header at once", "The organiser's name and mark lead; Beforehand is a small credit", "Pick any colour and the text colour is worked out so it stays readable"],
  screens: { results: Results, match: Match, shortlist: Shortlist, brief: Brief },
};
export default whiteLabel;
