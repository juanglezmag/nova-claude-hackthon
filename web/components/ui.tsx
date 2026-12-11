import Link from "next/link";

type Variant = "primary" | "secondary";

const base =
  "inline-flex min-h-11 items-center justify-center gap-2 rounded-lg px-5 text-[15px] font-medium transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink disabled:cursor-not-allowed disabled:opacity-50";
const variants: Record<Variant, string> = {
  primary: "bg-ink text-white hover:bg-neutral-800",
  secondary: "border border-ink/15 bg-white text-ink hover:border-ink/40",
};

export function buttonClass(variant: Variant = "primary", extra = "") {
  return `${base} ${variants[variant]} ${extra}`;
}

export function Button({
  variant = "primary",
  className = "",
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant }) {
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
    <Link href={href} className="font-medium underline decoration-ink/30 underline-offset-4 hover:decoration-ink">
      {children}
    </Link>
  );
}

export function PageTitle({ title, children }: { title: string; children?: React.ReactNode }) {
  return (
    <div className="space-y-2">
      <h1 className="font-display text-[32px] font-bold leading-[1.05] tracking-tight text-balance sm:text-[40px]">{title}</h1>
      {children && <div className="max-w-[60ch] text-neutral-600">{children}</div>}
    </div>
  );
}

export function SectionTitle({ children, aside }: { children: React.ReactNode; aside?: React.ReactNode }) {
  return (
    <div className="flex items-baseline justify-between gap-3 border-b border-ink pb-2">
      <h2 className="font-display text-lg font-bold tracking-tight">{children}</h2>
      {aside && <span className="text-sm text-neutral-500 tabular-nums">{aside}</span>}
    </div>
  );
}

export function initials(name: string) {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (!parts.length) return "?";
  return ((parts[0][0] ?? "") + (parts.length > 1 ? parts[parts.length - 1][0] : "")).toUpperCase();
}

/** Initials in a circle. `you` fills it black; `lit` fills it mint (a match). */
export function Avatar({ name, you = false, lit = false }: { name: string; you?: boolean; lit?: boolean }) {
  const look = you ? "bg-ink text-white" : lit ? "bg-mint text-ink" : "border border-ink/15 bg-white text-ink";
  return (
    <span aria-hidden className={`inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-full font-display text-sm font-bold ${look}`}>
      {initials(name)}
    </span>
  );
}

/** A score from 0 to 100 as a number and a thin bar. */
export function Score({ score, good }: { score: number; good: boolean }) {
  const v = Math.max(0, Math.min(100, Math.round(score)));
  return (
    <div className="flex items-center gap-3" aria-label={`Score ${v} out of 100`}>
      <span className="w-9 font-display text-2xl font-bold tabular-nums leading-none">{v}</span>
      <span className="h-1.5 flex-1 overflow-hidden rounded-full bg-neutral-100">
        <span className={`block h-full rounded-full ${good ? "bg-ink" : "bg-neutral-300"}`} style={{ width: `${v}%` }} />
      </span>
    </div>
  );
}

export function Skeleton({ className = "" }: { className?: string }) {
  return <div className={`animate-pulse rounded-md bg-neutral-100 ${className}`} />;
}
