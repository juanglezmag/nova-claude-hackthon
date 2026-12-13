"use client";

import { useMemo } from "react";
import { portraitUri } from "@/lib/portrait";

/**
 * A drawn portrait for someone with no photo (the fair's attendees have none), made in the browser from the person's
 * id (see lib/portrait.ts): the same face every time and nothing sent anywhere.
 * Decorative: the name is always next to it.
 */
export function Portrait({ seed, className = "" }: { seed: string; className?: string }) {
  const src = useMemo(() => portraitUri(seed), [seed]);
  // eslint-disable-next-line @next/next/no-img-element -- an inline SVG data URI, nothing for next/image to optimise
  return <img src={src} alt="" className={className} />;
}
