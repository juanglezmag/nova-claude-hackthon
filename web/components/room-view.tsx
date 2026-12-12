"use client";

import QRCode from "qrcode";
import { useMemo, useSyncExternalStore } from "react";
import { PageTitle, TextLink } from "@/components/ui";

// Set NEXT_PUBLIC_SITE_URL to the public address of the front when the screen is opened from a
// private one (localhost, an IP on the venue network). Otherwise the page's own address is used.
// A value without a scheme ("nova.vercel.app") is read as https.
const PUBLIC_URL = normalizeBase(process.env.NEXT_PUBLIC_SITE_URL || "");
const noop = () => () => {};

function normalizeBase(raw: string): string {
  const v = raw.trim().replace(/\/+$/, "");
  if (!v) return "";
  return /^[a-z][a-z0-9+.-]*:\/\//i.test(v) ? v : `https://${v}`;
}

/** True for an address a phone on another network cannot reach: localhost, loopback, link-local, private ranges. */
export function isPrivateHost(base: string): boolean {
  let host: string;
  try {
    host = new URL(base).hostname.toLowerCase().replace(/^\[|\]$/g, "");
  } catch {
    return false;
  }
  if (host === "localhost" || host.endsWith(".localhost") || host.endsWith(".local")) return true;
  if (host === "::1" || host.startsWith("fc") || host.startsWith("fd") || host.startsWith("fe80")) return host.includes(":");
  const m = host.match(/^(\d+)\.(\d+)\.\d+\.\d+$/);
  if (!m) return false;
  const [a, b] = [Number(m[1]), Number(m[2])];
  return a === 10 || a === 127 || a === 0 || (a === 192 && b === 168) || (a === 172 && b >= 16 && b <= 31) || (a === 169 && b === 254);
}

/** The address phones open to join. With an event slug, the join form of that event. */
export function useJoinUrl(event?: string): string | null {
  const origin = useSyncExternalStore(noop, () => window.location.origin, () => null);
  const base = PUBLIC_URL || origin;
  if (!base) return null;
  return event ? `${base}/join?event=${encodeURIComponent(event)}` : `${base}/join`;
}

/** The QR as an SVG with a quiet zone of 4 modules, as the spec asks. No innerHTML. */
export function Qr({ value, className = "h-auto w-full max-w-[320px]" }: { value: string; className?: string }) {
  const { size, data } = useMemo(() => QRCode.create(value, { errorCorrectionLevel: "M" }).modules, [value]);
  const quiet = 4;
  const cells: string[] = [];
  for (let y = 0; y < size; y++)
    for (let x = 0; x < size; x++) if (data[y * size + x]) cells.push(`M${x + quiet} ${y + quiet}h1v1h-1z`);
  const full = size + quiet * 2;
  return (
    <svg
      role="img"
      aria-label={`QR code that opens ${value}`}
      viewBox={`0 0 ${full} ${full}`}
      shapeRendering="crispEdges"
      className={`${className} rounded-lg border border-line bg-white`}
    >
      <path d={cells.join("")} fill="#000" />
    </svg>
  );
}

export function RoomView() {
  const url = useJoinUrl();
  return (
    <div className="space-y-8">
      <PageTitle title="Join the room">
        <p>Scan the code with your phone camera, tell your agent who you want to meet, and it goes to meet the others for you.</p>
      </PageTitle>
      <div className="flex flex-col items-center gap-4 sm:items-start">
        {url ? <Qr value={url} /> : <div className="aspect-square w-full max-w-[320px] animate-pulse rounded-lg bg-neutral-100" />}
        {url && isPrivateHost(url) && (
          <p role="alert" className="max-w-[60ch] rounded-lg border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900">
            This address only works on this network or this computer, so phones in the room will not open it. Set NEXT_PUBLIC_SITE_URL to the public address of the site.
          </p>
        )}
        {url && (
          <p className="break-all text-sm text-neutral-600">
            Or type <span className="font-medium text-ink">{url.replace(/^https?:\/\//, "")}</span>
          </p>
        )}
        <p className="text-sm text-neutral-600">
          On the projector? <TextLink href="/room/live">Open the live screen</TextLink>
        </p>
      </div>
    </div>
  );
}
