import { redirect } from "next/navigation";

/** The old /join/<way> pages open their box on /join, keeping the event (`?event=<slug>`). */
export function redirectToBox(box: "instinct" | "agent", params: Record<string, string | string[] | undefined>): never {
  const event = typeof params.event === "string" && /^[a-z0-9-]{3,40}$/.test(params.event) ? `?event=${params.event}` : "";
  redirect(`/join${event}#${box}`);
}
