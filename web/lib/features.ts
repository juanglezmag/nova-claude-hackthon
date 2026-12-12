/**
 * Front switches, read at build time.
 *
 * SHOW_CONVERSATIONS: links from the brief and the requests page to the agents' full conversation.
 * The brief reads on its own without them (score, why, first question, evidence quotes), so the
 * conversation history can be hidden with NEXT_PUBLIC_SHOW_CONVERSATIONS=0, no code change.
 */
export const SHOW_CONVERSATIONS = process.env.NEXT_PUBLIC_SHOW_CONVERSATIONS !== "0";
