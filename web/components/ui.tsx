import Link from "next/link";
import { photoFor } from "@/lib/people-photo";

type Variant = "primary" | "secondary" | "onDark";

const base =
  "inline-flex min-h-12 select-none items-center justify-center gap-2 rounded-[10px] px-5 text-base font-medium transition-[color,background-color,border-color,transform] duration-150 ease-[var(--ease-out)] active:scale-[0.97] motion-reduce:active:scale-100 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-cobalt disabled:cursor-not-allowed disabled:opacity-45 disabled:active:scale-100 sm:min-h-11 sm:text-[15px]";
const variants: Record<Variant, string> = {
  // Cobalt is the one accent: the main action of a screen, and the double yes.
  primary: "bg-cobalt font-semibold text-white hover:bg-cobalt-deep",
  secondary: "border border-ink/20 bg-white text-ink hover:border-ink/50 focus-visible:outline-ink",
  // The quiet second action on an ink hero.
  onDark: "border border-white/30 text-white hover:border-white/70 focus-visible:outline-white",
};

export function buttonClass(variant: Variant = "primary", extra = "") {
  return `${base} ${variants[variant]} ${extra}`;
}

export function Button({
  variant = "primary",
  className = "",
  ...props
}: React.ComponentPropsWithRef<"button"> & { variant?: Variant }) {
  return <button className={buttonClass(variant, className)} {...props} />;
}

export function ButtonLink({ href, variant = "primary", className = "", children }: { href: string; variant?: Variant; className?: string; children: React.ReactNode }) {
  return (
    <Link href={href} className={buttonClass(variant, className)}>
      {children}
    </Link>
  );
}

export function TextLink({ href, children }: { href: string; children: React.ReactNode }) {
  return (
    <Link href={href} className="font-medium underline decoration-current/30 underline-offset-4 transition-[text-decoration-color] duration-150 hover:decoration-current">
      {children}
    </Link>
  );
}

export function PageTitle({ title, children }: { title: string; children?: React.ReactNode }) {
  return (
    <div className="space-y-3">
      <h1 className="font-display text-[34px] font-semibold leading-[1.05] tracking-[-0.035em] text-balance sm:text-[44px]">{title}</h1>
      {children && <div className="max-w-[56ch] text-[17px] leading-snug text-neutral-600">{children}</div>}
    </div>
  );
}

export function SectionTitle({ children, aside }: { children: React.ReactNode; aside?: React.ReactNode }) {
  return (
    <div className="flex items-baseline justify-between gap-3 border-b border-ink pb-2.5">
      <h2 className="font-display text-xl font-semibold tracking-tight">{children}</h2>
      {aside && <span className="text-[15px] text-neutral-500 tabular-nums">{aside}</span>}
    </div>
  );
}

export function initials(name: string) {
  // Words that start with a letter, so "Ana (guest)" gives "A", not "A(".
  const parts = name.trim().split(/\s+/).filter((w) => /^\p{L}/u.test(w));
  if (!parts.length) return "?";
  return ((parts[0][0] ?? "") + (parts.length > 1 ? parts[parts.length - 1][0] : "")).toUpperCase();
}

/** Initials in a circle. `you` fills it black; `lit` fills it cobalt (a match). */
export function Avatar({ name, you = false, lit = false, plain = false }: { name: string; you?: boolean; lit?: boolean; plain?: boolean }) {
  // Other people get a stock photo (lib/people-photo.ts). Initials stay for you, for real people (`plain`) and for
  // anything that is not a person's name (a company agent, an id).
  const photo = !you && !plain ? photoFor(name) : null;
  if (photo) {
    const ring = lit ? "ring-2 ring-cobalt ring-offset-1" : "border border-ink/15";
    // eslint-disable-next-line @next/next/no-img-element -- small local JPEGs
    return <img src={photo} alt="" aria-hidden className={`h-10 w-10 shrink-0 rounded-full bg-wash object-cover ${ring}`} />;
  }
  const look = you ? "bg-ink text-white" : lit ? "bg-cobalt text-white" : "border border-ink/15 bg-white text-ink";
  return (
    <span aria-hidden className={`inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-full font-display text-sm font-semibold ${look}`}>
      {initials(name)}
    </span>
  );
}

export function Skeleton({ className = "" }: { className?: string }) {
  return <div className={`skeleton ${className}`} />;
}

/** The small grey label above a value ("Ask first", "Why"). Sentence case, never a pill. */
export function Label({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return <p className={`text-[13px] font-medium text-neutral-500 ${className}`}>{children}</p>;
}

/** A form field: label above, optional hint under the label, the control last. `error` turns the hint red. */
export function Field({ label, hint, error, children }: { label: string; hint?: React.ReactNode; error?: string | null; children: React.ReactNode }) {
  return (
    <label className="block">
      <span className="block text-[15px] font-medium">{label}</span>
      {hint && !error && <span className="mt-0.5 block text-sm text-neutral-500">{hint}</span>}
      {error && <span className="mt-0.5 block text-sm text-[#b42318]">{error}</span>}
      <span className="mt-1.5 block">{children}</span>
    </label>
  );
}
