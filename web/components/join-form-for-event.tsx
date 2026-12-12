"use client";

import { useSearchParams } from "next/navigation";
import { JoinForm } from "@/components/join-form";

/** The join form of the event named in `?event=<slug>`; without a valid slug, the default event's. */
export function JoinFormForEvent(props: { pasteOnly?: boolean }) {
  const raw = useSearchParams().get("event") ?? "";
  return <JoinForm event={/^[a-z0-9-]{3,40}$/.test(raw) ? raw : undefined} {...props} />;
}
