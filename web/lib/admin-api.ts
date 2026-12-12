// Organiser calls (GET/POST/PATCH /admin/...). The token is typed once, kept in sessionStorage (gone when the tab
// closes) and sent only as `Authorization: Bearer`. It never goes in a URL, so it cannot leak through history or logs.

import { useSyncExternalStore } from "react";
import { request, type EventStats, type EventPublic } from "@/lib/api";

const KEY = "admin-token";
const listeners = new Set<() => void>();

function emit() {
  listeners.forEach((l) => l());
}

export function setAdminToken(token: string | null) {
  try {
    if (token) sessionStorage.setItem(KEY, token);
    else sessionStorage.removeItem(KEY);
  } catch {
    // storage blocked: the token then lives only until the page reloads
  }
  emit();
}

function read(): string | null {
  try {
    return sessionStorage.getItem(KEY);
  } catch {
    return null;
  }
}

/** The saved token, or null. Null on the server and on the first render, so the page hydrates cleanly. */
export function useAdminToken(): string | null | undefined {
  return useSyncExternalStore(
    (cb) => {
      listeners.add(cb);
      return () => listeners.delete(cb);
    },
    read,
    () => undefined,
  );
}

function auth(token: string, init: RequestInit = {}): RequestInit {
  return { ...init, headers: { ...init.headers, Authorization: `Bearer ${token}` }, referrerPolicy: "no-referrer" };
}

export interface AdminEvent extends EventPublic {
  kind: "default" | "test" | "demo";
  seeded: boolean;
  created_at: string;
  stands: string[];
  counts: EventStats & { attendees_live: number };
}

export interface NewEvent {
  slug: string;
  name: string;
  city: string;
  starts: string;
  ends: string;
  theme: string;
  kind: "test" | "demo";
}

export interface StandRow {
  person_id: string;
  name: string;
  conversations: number;
  matches: number;
  double_yes: number;
  company: string;
  in_nova: boolean;
}

export interface StandInfo {
  company: string;
  in_nova: boolean;
}

export interface RecruiterCompany {
  company: string;
  stands: string[];
  has_code: boolean;
  team: string[]; // names typed by whoever is signed in
}

const codesPath = (slug: string) => `/admin/events/${encodeURIComponent(slug)}/recruiter-codes`;

export const getRecruiterCompanies = (t: string, slug: string) => request<RecruiterCompany[]>(codesPath(slug), auth(t));

/** A new code for the company. The answer is the only time it can be read; the old one stops at once. */
export const createRecruiterCode = (t: string, slug: string, company: string) =>
  request<{ company: string; code: string }>(
    codesPath(slug),
    auth(t, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ company }) }),
  );

export const stopRecruiterCode = (t: string, slug: string, company: string) =>
  request<void>(`${codesPath(slug)}?company=${encodeURIComponent(company)}`, auth(t, { method: "DELETE" }));

export const listAdminEvents = (t: string) => request<AdminEvent[]>("/admin/events", auth(t));

export const createAdminEvent = (t: string, body: NewEvent) =>
  request<AdminEvent>("/admin/events", auth(t, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }));

export const patchAdminEvent = (t: string, slug: string, body: { join_open?: boolean; name?: string; stands?: string[]; stand_info?: Record<string, StandInfo> }) =>
  request<AdminEvent>(
    `/admin/events/${encodeURIComponent(slug)}`,
    auth(t, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }),
  );

export const getAdminStands = (t: string, slug: string) =>
  request<StandRow[]>(`/admin/events/${encodeURIComponent(slug)}/stands`, auth(t));
