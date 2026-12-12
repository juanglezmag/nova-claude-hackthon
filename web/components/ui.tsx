import Link from "next/link";

type Variant = "primary" | "secondary" | "onDark";

const base =
  "inline-flex min-h-11 items-center justify-center gap-2 rounded-lg px-5 text-[15px] font-medium transition-[color,background-color,border-color,transform] duration-150 ease-[var(--ease-out)] active:scale-[0.97] motion-reduce:active:scale-100 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-cobalt disabled:cursor-not-allowed disabled:opacity-50";
const variants: Record<Variant, string> = {
  primary: "bg-cobalt text-white shadow-sm hover:bg-cobalt-deep",
  secondary: "border border-ink/15 bg-white text-ink hover:border-ink/40",
  // The quiet second action on an ink hero.
  onDark: "border border-white/25 text-white hover:border-white/60 focus-visible:outline-white",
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
    <Link href={href} className="font-medium underline decoration-current/30 underline-offset-4 hover:decoration-current">
      {children}
    </Link>
  );
}

export function PageTitle({ title, children }: { title: string; children?: React.ReactNode }) {
  return (
    <div className="space-y-2">
      <h1 className="font-display text-[32px] font-semibold leading-[1.05] tracking-[-0.03em] text-balance sm:text-[40px]">{title}</h1>
      {children && <div className="max-w-[60ch] text-neutral-600">{children}</div>}
    </div>
  );
}

export function SectionTitle({ children, aside }: { children: React.ReactNode; aside?: React.ReactNode }) {
  return (
    <div className="flex items-baseline justify-between gap-3 border-b border-line pb-2">
      <h2 className="font-display text-lg font-semibold tracking-tight">{children}</h2>
      {aside && <span className="text-sm text-neutral-500 tabular-nums">{aside}</span>}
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
export function Avatar({ name, you = false, lit = false }: { name: string; you?: boolean; lit?: boolean }) {
  const look = you ? "bg-ink text-white" : lit ? "bg-cobalt text-white" : "border border-ink/15 bg-white text-ink";
  return (
    <span aria-hidden className={`inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-full font-display text-sm font-semibold ${look}`}>
      {initials(name)}
    </span>
  );
}

export function Skeleton({ className = "" }: { className?: string }) {
  return <div className={`animate-pulse rounded-md bg-neutral-100 ${className}`} />;
}
