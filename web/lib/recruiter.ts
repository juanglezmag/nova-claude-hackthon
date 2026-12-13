// Recruiter sign-in (docs/recruiter-login.md): a company code gives this device a token, sent as X-Recruiter-Token.
// Kept apart from the attendee's profile id and edit token, so one device can be a candidate and a recruiter.

import { useSyncExternalStore } from "react";
import { ApiError, request, type Meeting, type SharedItem } from "@/lib/api";

const KEY = "agent-networking.recruiter";
const listeners = new Set<() => void>();
let memory: string | null = null; // when storage is blocked the sign-in lasts until the page reloads

export interface RecruiterSession {
  token: string;
  company: string;
  name: string;
  email_status?: EmailStatus; // older servers do not send it: treat as "none"
}

/** The work email of this sign-in: none given, code sent and not yet typed, or verified. */
export type EmailStatus = "none" | "pending" | "verified";

export interface RecruiterRequest {
  id: string;
  stand_id: string;
  stand_name: string;
  name: string;
  headline: string;
  score: number;
  why: string[];
  status: "requested" | "accepted" | "declined";
  can_answer: boolean;
  created_at: string;
  decided_at: string | null;
  answered_by: string; // "" when no recruiter answered it
  meeting?: Meeting | null; // accepted only
  shared?: SharedItem[]; // accepted only: what the candidate chose to show this stand
  first_question?: string; // "" when none (#355); older servers do not send it
  first_question_by?: "candidate" | "you" | ""; // who would ask it
}

/** A meeting place a candidate freed, and what happened to the offer. Never says who it was offered to. */
export interface FreedSlot {
  stand_id: string;
  stand_name: string;
  at: string;
  place: string;
  status: "waiting" | "taken" | "expired";
}

export interface RecruiterInbox {
  company: string;
  name: string;
  email_status?: EmailStatus;
  event: { id: string; name: string };
  stands: { id: string; name: string }[];
  candidates_talked: number;
  requests: RecruiterRequest[];
  freed_slots?: FreedSlot[]; // #355; older servers do not send it
}

function write(value: string | null) {
  memory = value;
  try {
    if (value) localStorage.setItem(KEY, value);
    else localStorage.removeItem(KEY);
  } catch {
    // storage blocked: `memory` holds it
  }
  listeners.forEach((l) => l());
}

function read(): string | null {
  try {
    return localStorage.getItem(KEY) ?? memory;
  } catch {
    return memory;
  }
}

function subscribe(l: () => void) {
  const onStorage = (e: StorageEvent) => {
    if (e.key !== KEY && e.key !== null) return;
    memory = null; // another tab signed in or out
    l();
  };
  listeners.add(l);
  window.addEventListener("storage", onStorage);
  return () => {
    listeners.delete(l);
    window.removeEventListener("storage", onStorage);
  };
}

function parse(raw: string | null): RecruiterSession | null {
  try {
    const s = JSON.parse(raw ?? "null");
    return s && typeof s.token === "string" && typeof s.company === "string" ? s : null;
  } catch {
    return null;
  }
}

let last: { raw: string | null; session: RecruiterSession | null } = { raw: null, session: null };
function snapshot(): RecruiterSession | null {
  const raw = read();
  if (raw !== last.raw) last = { raw, session: parse(raw) }; // the same object while nothing changed
  return last.session;
}

/** The sign-in of this device: null when there is none, undefined on the server and the first render. */
export function useRecruiterSession(): RecruiterSession | null | undefined {
  return useSyncExternalStore(subscribe, snapshot, () => undefined);
}

function asRecruiter(token: string, init: RequestInit = {}): RequestInit {
  return { ...init, headers: { ...init.headers, "X-Recruiter-Token": token } };
}

const json = (body: unknown): RequestInit => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

/** `email` is optional: with one, the server mails a 6-digit code and the session starts as "pending". */
export async function recruiterSignIn(code: string, name: string, email?: string): Promise<RecruiterSession> {
  const session = await request<RecruiterSession>("/recruiter/login", json(email ? { code, name, email } : { code, name }));
  write(JSON.stringify(session));
  return session;
}

/** Keeps the stored sign-in in step with the server's email_status. */
export function setEmailStatus(token: string, email_status: EmailStatus) {
  const s = snapshot();
  if (s && s.token === token && s.email_status !== email_status) write(JSON.stringify({ ...s, email_status }));
}

/** Rejects with 422 bad_code, 429 too_many_tries or 410 code_expired. */
export async function verifyRecruiterEmail(token: string, code: string): Promise<EmailStatus> {
  const r = await request<{ email_status: EmailStatus }>("/recruiter/email/verify", asRecruiter(token, json({ code })));
  setEmailStatus(token, r.email_status);
  return r.email_status;
}

/** A new code, at most once a minute. */
export const resendRecruiterEmailCode = (token: string) => request<void>("/recruiter/email/resend", asRecruiter(token, { method: "POST" }));

/** Forgets the sign-in here at once; telling the server is best effort (it also ends by itself after 7 days). */
export function recruiterSignOut(token: string) {
  write(null);
  fetchQuietly("/recruiter/logout", asRecruiter(token, { method: "POST" }));
}

function fetchQuietly(path: string, init: RequestInit) {
  request<void>(path, init).catch(() => {});
}

/** True when the server no longer accepts this sign-in (the code was changed or stopped, or 7 days passed). */
export function isSignedOut(e: unknown): boolean {
  return e instanceof ApiError && e.status === 401;
}

/** Forgets a sign-in the server refused, unless another tab has already signed in again. */
export function forgetRecruiter(token: string) {
  if (snapshot()?.token === token) write(null);
}

const introPath = (id: string, what: string) => `/recruiter/intros/${encodeURIComponent(id)}/${what}`;

export const getRecruiterInbox = (token: string) => request<RecruiterInbox>("/recruiter/inbox", asRecruiter(token));

export const answerRequest = (token: string, id: string, answer: "accept" | "decline") =>
  request<RecruiterRequest>(introPath(id, answer), asRecruiter(token, { method: "POST" }));

export const proposeRecruiterMeeting = (token: string, id: string, at: string, place: string) =>
  request<RecruiterRequest>(introPath(id, "meeting"), asRecruiter(token, json({ at, place })));

export const confirmRecruiterMeeting = (token: string, id: string, seenAt: string) =>
  request<RecruiterRequest>(introPath(id, "meeting/confirm"), asRecruiter(token, json({ at: seenAt })));

export const cancelRecruiterMeeting = (token: string, id: string) =>
  request<RecruiterRequest>(introPath(id, "meeting/cancel"), asRecruiter(token, { method: "POST" }));
