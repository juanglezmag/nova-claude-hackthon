"use client";

import QRCode from "qrcode";
import { useMemo, useSyncExternalStore } from "react";
import { PageTitle } from "@/components/ui";

// Set NEXT_PUBLIC_SITE_URL to the public address of the front when the screen is opened from a
// private one (localhost, an IP on the venue network). Otherwise the page's own address is used.
const PUBLIC_URL = (process.env.NEXT_PUBLIC_SITE_URL || "").replace(/\/+$/, "");
const noop = () => () => {};

function useJoinUrl(): string | null {
  const origin = useSyncExternalStore(noop, () => window.location.origin, () => null);
  const base = PUBLIC_URL || origin;
  return base ? `${base}/join` : null;
}

/** The QR as an SVG with a quiet zone of 4 modules, as the spec asks. No innerHTML. */
function Qr({ value }: { value: string }) {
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
      className="h-auto w-full max-w-[320px] rounded-lg border border-line bg-white"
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
        {url && (
          <p className="break-all text-sm text-neutral-600">
            Or type <span className="font-medium text-ink">{url.replace(/^https?:\/\//, "")}</span>
          </p>
        )}
      </div>
    </div>
  );
}
