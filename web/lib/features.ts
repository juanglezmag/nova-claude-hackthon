/**
 * Front switches, read at build time.
 *
 * SHOW_CONVERSATIONS: links from the brief and the requests page to the agents' full conversation.
 * The brief reads on its own without them (name, role, score, why, first question), so the
 * conversation history can be hidden with NEXT_PUBLIC_SHOW_CONVERSATIONS=0, no code change.
 */
export const SHOW_CONVERSATIONS = process.env.NEXT_PUBLIC_SHOW_CONVERSATIONS !== "0";

/**
 * While every agent is busy, a visitor can watch Karumi's AI demo agent show Beforehand live (Karumi is a partner of the
 * fair). Set NEXT_PUBLIC_KARUMI_DEMO_URL to the demo link Karumi gives; only karumi.ai links are used, none means no button.
 */
export function karumiDemoUrl(raw = process.env.NEXT_PUBLIC_KARUMI_DEMO_URL): string | null {
  const u = (raw ?? "").trim();
  return /^https:\/\/([a-z0-9-]+\.)*karumi\.ai(\/|$)/i.test(u) ? u : null;
}
