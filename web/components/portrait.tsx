"use client";

import { createAvatar } from "@dicebear/core";
import * as notionists from "@dicebear/notionists";
import { useMemo } from "react";

/**
 * A drawn portrait for someone with no photo (the fair's attendees have none): Notionists by DiceBear, MIT, made in the
 * browser from the person's id, so the same person always gets the same face and nothing is sent anywhere.
 * Decorative: the name is always next to it.
 */
export function Portrait({ seed, className = "" }: { seed: string; className?: string }) {
  const src = useMemo(() => createAvatar(notionists, { seed, backgroundColor: ["ffffff"] }).toDataUri(), [seed]);
  // eslint-disable-next-line @next/next/no-img-element -- an inline SVG data URI, nothing for next/image to optimise
  return <img src={src} alt="" aria-hidden className={className} />;
}
