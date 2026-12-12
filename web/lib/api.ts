// Every call to the backend lives here, so a route change touches one file.
// Contract: backend/app/main.py and backend/app/contracts.py on main.

import { anyEditToken, getEditToken } from "@/lib/edit-token";
import { connectorPath, requireProfileStorage } from "@/lib/join";

export const API_URL = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8765").replace(/\/+$/, "");

// ---------- Types ----------

export type Source = "dataset" | "nova" | "live" | "simulated";

export interface EventInfo {
  id: string;
  name: string;
  city: string;
  starts: string; // ISO 8601
  ends: string;
  theme: string;
}

export interface Attendee {
  id: string;
  name: string;
  headline: string;
  city: string;
  source: Source;
  /** Only on the event lists: a company that recruits at this event. */
  is_stand?: boolean;
  /** Stands only, when known: the company they recruit for. People of one company share a stand. */
  company?: string;
  /** Kind of person for the fair cards: student, hr, engineering, data, product, design, sales, founder, or "". */
  kind?: string;
  /** Stands only: in Nova's network (the Nova fast track). Never sent for candidates. */
  in_nova?: boolean;
  /** Stand people only: a LinkedIn photo the organiser set with the company's permission. */
  photo?: string;
  /** Stands only: the first three things the company's agent looks for (its public card). */
  looks_for?: string[];
  /** Stands only: position in the organiser's stand list (a company's hiring agent first). */
  stand_order?: number;
}

export interface AgentCard {
  person_id: string;
  summary: string;
  wants: string[];
  offers: string[];
  style: string;
}

export interface CreateProfileInput {
  consent: true;
  name: string;
  interests: string[];
  offers: string[];
  cvText?: string;
  cvFile?: File | null;
  email?: string;
  /** Slug of the event to join (POST /events/{slug}/profiles). Without it, the default event. */
  event?: string;
  /** Join with LinkedIn ticket: the sign-up takes the LinkedIn photo (never an email). */
  li?: string;
}

export interface LinkedInPrefill {
  name: string;
  photo: string;
}

/** Whether Join with LinkedIn is on (the app keys are set on the API). */
export function getLinkedInStatus(): Promise<{ enabled: boolean }> {
  return request<{ enabled: boolean }>("/auth/linkedin/status");
}

const LI_SECRET = "linkedin-secret";

/** This browser's secret for a LinkedIn sign-in (#261): only its hash goes to LinkedIn's start, and only this browser
 * can read or use the ticket that comes back. localStorage (with a 15-minute expiry) so it survives LinkedIn's app
 * returning in another tab; never throws when storage is blocked. */
function linkedInSecret(): string {
  try {
    const raw = JSON.parse(localStorage.getItem(LI_SECRET) ?? "null") as { s: string; t: number } | null;
    return raw && Date.now() - raw.t < 15 * 60_000 ? raw.s : "";
  } catch {
    return "";
  }
}

export function forgetLinkedInSecret(): void {
  try {
    localStorage.removeItem(LI_SECRET);
  } catch {
    /* storage blocked: nothing to forget */
  }
}

export function getLinkedInPrefill(ticket: string): Promise<LinkedInPrefill> {
  // The secret goes in a header, never in the URL: URLs end up in access logs.
  return request<LinkedInPrefill>(`/auth/linkedin/ticket/${encodeURIComponent(ticket)}`, {
    headers: { "X-Li-Secret": linkedInSecret() },
  });
}

/** Makes a fresh secret, then sends this tab to LinkedIn's consent screen; back at /join?event=…&li=… */
export async function startLinkedIn(event?: string): Promise<void> {
  const bytes = crypto.getRandomValues(new Uint8Array(32));
  const secret = Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
  localStorage.setItem(LI_SECRET, JSON.stringify({ s: secret, t: Date.now() }));
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(secret));
  const h = Array.from(new Uint8Array(digest), (b) => b.toString(16).padStart(2, "0")).join("");
  const q = new URLSearchParams({ h, ...(event ? { event } : {}) });
  // eslint-disable-next-line @next/next/no-location-assign-relative-destination -- the API's absolute URL, not a page
  window.location.href = `${API_URL}/auth/linkedin/start?${q}`;
}

export interface CreatedProfile {
  profileId: string;
  /** Proves this device owns the profile. Returned once, at signup. */
  editToken: string;
  card: AgentCard;
}

export interface IntroResult {
  transcript: string;
  style: string;
  highlights: string[];
}

export interface Candidate {
  person_id: string;
  prefilter_score: number;
  /** The stream no longer sends it. */
  why?: string;
}

/** A real Nova member worth knowing. They have no agent: nobody spoke for them, and nobody does. */
export interface OutsideItem {
  simulated?: boolean;
  person_id: string;
  display_name: string;
  headline: string;
  why: string;
}

export interface Turn {
  speaker: string; // person id
  text: string;
}

export interface Verdict {
  a_id: string;
  b_id: string;
  value_for_a: number;
  value_for_b: number;
  /** The backend no longer sends this; do not show it. */
  dealbreaker_hit?: boolean;
  evidence: string[];
  first_question: string;
  reasons: string[];
}

export interface MatchResult {
  a_id: string;
  b_id: string;
  is_match: boolean;
  score: number;
  verdict: Verdict;
  conversation_id: string;
}

export interface Conversation {
  id: string;
  a_id: string;
  b_id: string;
  turns: Turn[];
  model: string;
  input_tokens: number;
  output_tokens: number;
}

export type RunEvent =
  | { type: "shortlist"; candidates: Candidate[]; outside: OutsideItem[] }
  | { type: "turn"; with: string; turn: Turn }
  | { type: "verdict"; with: string; verdict: Verdict }
  | { type: "result"; with: string; result: MatchResult }
  | { type: "error"; with: string | null; stage: string; message: string }
  | { type: "done"; matches: number; errors: number };

export type IntroStatus = "requested" | "accepted" | "declined";

/** Where and when two people who both said yes will meet. One proposes, the other confirms or says they can't. */
export interface Meeting {
  at: string; // ISO 8601, UTC
  place: string;
  status: "proposed" | "confirmed" | "cancelled";
  proposed_by_you: boolean;
  by_agents?: boolean; // the time was suggested by the scheduler
}

/** An introduction request, as one side sees it. Extra fields appear only when that side may know them. */
export interface Intro {
  simulated?: boolean;
  id: string;
  other_id: string;
  other_name: string;
  direction: "sent" | "received";
  status: IntroStatus;
  created_at: string;
  decided_at: string | null;
  match_id?: string; // sent and pending, or accepted
  headline?: string | null; // accepted only
  score?: number; // accepted only
  first_question?: string; // accepted, and only for the side the match was computed for
  answered_by?: string; // accepted only: the recruiter who said yes for the stand, as they typed their name
  can_reveal?: boolean; // accepted only: false when the other side is a seeded or simulated attendee
  revealed_by_you?: SharedItem[]; // accepted only: your secrets you chose to show them
  revealed_by_them?: SharedItem[]; // accepted only: what they chose to show you
  stand_place?: string | null;
  meeting?: Meeting | null; // accepted only: null until someone proposes a time
  prep_status?: "pending" | "done" | "failed"; // accepted only, and only when the stand's own agent was asked (K1)
  prep?: PrepAnswer[]; // what the stand's own agent answered before the meeting: third-party text, show it quoted
  routed_from?: string; // #214, accepted only: the company's hiring agent that passed you to this team agent
  routed_from_name?: string; // "Karumi · Hiring"
  route_reason?: string; // candidate only: why you fit, the judge's public reason in one line (<=120 chars); may be ""
}

export interface PrepAnswer {
  question: string;
  answer: string;
  source: string;
}

export type Tier = "public" | "ask" | "secret";
export type ItemCategory = "goal" | "offer" | "constraint" | "exclusion" | "timing" | "contact" | "background" | "other";

export interface CardItem {
  id: string;
  tier: Tier;
  category: ItemCategory;
  text: string;
  markers: string[];
  evidence: { quote: string }[];
}

/** What the interview wrote about a person. `secret` items exist only on the review screen. */
export interface InterviewCard {
  person_id: string;
  language: "es" | "en";
  headline: string;
  items: CardItem[];
}

export interface VoiceSession {
  url: string;
  token: string;
  room: string;
}

export interface SharedItem {
  id: string;
  category: ItemCategory;
  text: string;
}

export class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
    public code: string = "",
  ) {
    super(message);
  }
}

// ---------- Helpers ----------

/** Init for a call made as `profileId`: sends its edit token when this device has one. */
function asOwner(profileId: string, init: RequestInit = {}): RequestInit {
  const token = getEditToken(profileId);
  return token ? { ...init, headers: { ...init.headers, "X-Edit-Token": token } } : init;
}

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${API_URL}${path}`, { cache: "no-store", ...init });
  } catch {
    throw new ApiError("Cannot reach the server. Check your connection and try again.", 0);
  }
  if (!res.ok) {
    // FastAPI puts errors in `detail`: a string, or {code, message} for intro errors.
    let detail = "";
    let code = "";
    try {
      const body = await res.json();
      if (typeof body?.detail === "string") detail = body.detail;
      else if (body?.detail && typeof body.detail === "object") {
        detail = typeof body.detail.message === "string" ? body.detail.message : "";
        code = typeof body.detail.code === "string" ? body.detail.code : "";
      }
    } catch {
      // body was not JSON
    }
    // Intro errors (with a code) carry a message for people; FastAPI's own 404 text does not.
    if (res.status === 403 && code === "not_owner") {
      throw new ApiError("This profile was created on another device. Open it there, or create a new profile here.", 403, code);
    }
    const msg = code && detail ? detail : res.status === 404 ? "Not found." : detail || `Request failed (${res.status}).`;
    throw new ApiError(msg, res.status, code);
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

/** Splits a comma-separated field into a clean list. */
export function splitList(s: string): string[] {
  return s
    .split(",")
    .map((x) => x.trim())
    .filter(Boolean);
}

// ---------- Calls ----------

export function getEvent(): Promise<EventInfo> {
  return request<EventInfo>("/event");
}

/** One event with its sign-up state. */
export interface EventPublic extends EventInfo {
  join_open: boolean;
  attendee_count: number;
}

/** Numbers only (GET /events/{slug}/stats): safe for the projector. */
export interface EventStats {
  attendees: number;
  attendees_live: number;
  stands: number;
  runs: number;
  conversations: number;
  matches: number;
  double_yes: number;
  meetings: number;
}

export function getEventPublic(slug: string): Promise<EventPublic> {
  return request<EventPublic>(`/events/${encodeURIComponent(slug)}`);
}

export function getEventStats(slug: string): Promise<EventStats> {
  return request<EventStats>(`/events/${encodeURIComponent(slug)}/stats`);
}

/** F3 (#285): per company counts for the projector. Numbers and company names only. */
export type CompanyCounts = { company: string; agents: number; candidates: number; matches: number; double_yes: number; meetings: number };

export function getEventCompanies(slug: string): Promise<CompanyCounts[]> {
  return request<CompanyCounts[]>(`/events/${encodeURIComponent(slug)}/companies`);
}

export function getEventAttendees(slug: string): Promise<Attendee[]> {
  return request<Attendee[]>(`/events/${encodeURIComponent(slug)}/attendees`);
}

export function getAttendees(): Promise<Attendee[]> {
  return request<Attendee[]>("/event/attendees");
}

export async function createProfile(input: CreateProfileInput): Promise<CreatedProfile> {
  requireProfileStorage();
  const form = new FormData();
  form.append("consent", String(input.consent));
  form.append("name", input.name);
  form.append("interests", input.interests.join(", "));
  form.append("offers", input.offers.join(", "));
  if (input.email) form.append("email", input.email);
  if (input.li) {
    form.append("li", input.li);
    form.append("li_secret", linkedInSecret());
  }
  if (input.cvFile) form.append("cv", input.cvFile);
  else form.append("cv_text", input.cvText ?? "");
  const path = input.event ? `/events/${encodeURIComponent(input.event)}/profiles` : "/profiles";
  const body = await request<{ profile_id: string; edit_token: string; card: AgentCard }>(path, {
    method: "POST",
    body: form,
  });
  return { profileId: body.profile_id, editToken: body.edit_token, card: body.card };
}

export interface AgentProfile {
  profileId: string;
  /** Proves this device owns the profile. Returned once. */
  editToken: string;
  /** Personal MCP URL for the attendee's assistant. It works like a password: shown once. */
  connectorUrl: string;
  /** J3: the same secret as a web page an assistant without MCP (Instinct) opens and fills. Shown once. */
  agentPageUrl: string;
}

/** Bring your own agent: creates the profile shell (consent given) and the connector URL. 429 when the server is busy. */
export async function createAgentProfile(signup: { consent: true; event?: string; name?: string; email?: string }): Promise<AgentProfile> {
  requireProfileStorage();
  const body = await request<{ profile_id: string; edit_token: string; connector_url: string; agent_page_url?: string }>(
    connectorPath("agent", signup.event),
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ consent: signup.consent, name: signup.name ?? "", email: signup.email ?? "" }),
    },
  );
  return {
    profileId: body.profile_id,
    editToken: body.edit_token,
    connectorUrl: body.connector_url,
    agentPageUrl: body.agent_page_url ?? "",
  };
}

export interface InstinctShell {
  profileId: string;
  /** Proves this device owns the profile. Returned once. */
  editToken: string;
  /** The page Instinct opens to fill in the profile (works like a password for sending it). Returned once. */
  agentUrl: string;
}

/** J4: one tap. An empty, anonymous profile (no name, email or consent yet: Instinct sends them) and its agent page. */
export async function createInstinctProfile(event?: string): Promise<InstinctShell> {
  requireProfileStorage();
  const b = await request<{ profile_id: string; edit_token: string; agent_url: string }>(connectorPath("instinct", event), { method: "POST" });
  return { profileId: b.profile_id, editToken: b.edit_token, agentUrl: b.agent_url };
}

export interface ProfileStatus {
  event?: string;
  /** True once the profile has arrived (the assistant sent it, or the sign-up form built it). */
  connected: boolean;
  /** Who sent it: "instinct", another agent client name, "agent" or "form". Null while waiting. */
  via: string | null;
  runId: string | null;
}

/** J3: whether the assistant has sent the profile yet, and the latest run. Owner only. */
export async function getProfileStatus(profileId: string): Promise<ProfileStatus> {
  const b = await request<{ event?: string; connected: boolean; via: string | null; run_id: string | null }>(
    `/profiles/${encodeURIComponent(profileId)}/status`,
    asOwner(profileId),
  );
  return { event: b.event, connected: b.connected === true, via: typeof b.via === "string" ? b.via : null, runId: typeof b.run_id === "string" ? b.run_id : null };
}

/** Paste fallback: sends the profile JSON the user's assistant wrote. Owner only; same checks as the MCP tool. */
export async function sendAgentProfile(profileId: string, profile: Record<string, unknown>): Promise<void> {
  await request<unknown>(`/profiles/${encodeURIComponent(profileId)}/agent-profile`, asOwner(profileId, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(profile),
  }));
}

/** J1: the prompt to paste into an assistant without MCP (Instinct, any chat app). Plain text. */
export async function getPastePrompt(lang: "es" | "en"): Promise<string> {
  let res: Response;
  try {
    res = await fetch(`${API_URL}/agent/paste-prompt?lang=${lang}`, { cache: "no-store" });
  } catch {
    throw new ApiError("Cannot reach the server. Check your connection and try again.", 0);
  }
  if (!res.ok) throw new ApiError(`Request failed (${res.status}).`, res.status);
  return res.text();
}

/** J1: the assistant's whole answer, as pasted; the server finds the profile in it. Owner only. Returns the new card. */
export async function pasteAgentAnswer(profileId: string, text: string, consent = false): Promise<AgentCard> {
  const b = await request<{ public_summary: string; wants: string[]; offers: string[] }>(
    `/profiles/${encodeURIComponent(profileId)}/paste`,
    asOwner(profileId, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(consent ? { text, consent: true } : { text }),
    }),
  );
  return { person_id: profileId, summary: b.public_summary, wants: b.wants, offers: b.offers, style: "" };
}

/** A new connector URL; the old one stops working. Owner only. */
export async function rotateConnector(profileId: string): Promise<string> {
  const body = await request<{ connector_url: string }>(`/profiles/${encodeURIComponent(profileId)}/connector`, asOwner(profileId, { method: "POST" }));
  return body.connector_url;
}

/** Voice or video intro: the server transcribes it and rebuilds the agent card. */
export async function addIntro(profileId: string, media: Blob, filename: string): Promise<{ intro: IntroResult; card: AgentCard }> {
  const form = new FormData();
  form.append("media", media, filename);
  return request<{ intro: IntroResult; card: AgentCard }>(`/profiles/${encodeURIComponent(profileId)}/intro`, asOwner(profileId, {
    method: "POST",
    body: form,
  }));
}

/** The agent card of a profile. A 404 means the server does not know this profile (for example after a restart). */
export function getCard(profileId: string): Promise<AgentCard> {
  return request<AgentCard>(`/profiles/${encodeURIComponent(profileId)}/card`, asOwner(profileId));
}

/** Deletes the profile and everything stored about it. Owner only: sends this device's edit token. */
export function deleteProfile(profileId: string): Promise<void> {
  return request<void>(`/profiles/${encodeURIComponent(profileId)}`, asOwner(profileId, { method: "DELETE" }));
}

export function getMatches(profileId: string): Promise<MatchResult[]> {
  return request<MatchResult[]>(`/profiles/${encodeURIComponent(profileId)}/matches`, asOwner(profileId));
}

export function getConversation(conversationId: string): Promise<Conversation> {
  // Only the two people in it may read it: the server finds who is asking from this device's edit token.
  const token = anyEditToken();
  return request<Conversation>(`/conversations/${encodeURIComponent(conversationId)}`, token ? { headers: { "X-Edit-Token": token } } : {});
}

// ---------- Interview ----------
// All owner-only: `profileId` is the person being interviewed and sends its edit token.

function postJson<T>(path: string, profileId: string, body?: unknown): Promise<T> {
  return request<T>(path, asOwner(profileId, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  }));
}

export function startInterview(profileId: string, language: "en" | "es"): Promise<{ interview_id: string; question: string }> {
  return postJson("/interviews", profileId, { person_id: profileId, language });
}

/** `ended`: the closing line was sent; the interview takes no more answers (#321). */
export function sendTurn(profileId: string, iid: string, text: string): Promise<{ question: string; can_end: boolean; ended?: boolean }> {
  return postJson(`/interviews/${encodeURIComponent(iid)}/turns`, profileId, { text });
}

/** A 503 means voice is not available: the caller falls back to text. */
export function startVoice(profileId: string, iid: string): Promise<VoiceSession> {
  return postJson(`/interviews/${encodeURIComponent(iid)}/voice`, profileId);
}

/** A 503 means the card writer failed and nothing was lost: call again. */
export function finishInterview(profileId: string, iid: string): Promise<InterviewCard> {
  return postJson(`/interviews/${encodeURIComponent(iid)}/finish`, profileId);
}

export function confirmInterview(profileId: string, iid: string, card: InterviewCard, keepProfile: boolean): Promise<{ public: SharedItem[]; ask: SharedItem[] }> {
  return postJson(`/interviews/${encodeURIComponent(iid)}/confirm${keepProfile ? "?keep_profile=true" : ""}`, profileId, card);
}

// ---------- Double yes ----------
// The match id is the match's conversation_id. `by` is the profile acting.

function introCall(path: string, by: string): Promise<Intro> {
  return request<Intro>(path, asOwner(by, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ by }),
  }));
}

export function requestIntro(matchId: string, by: string): Promise<Intro> {
  return introCall(`/matches/${encodeURIComponent(matchId)}/request`, by);
}

export function acceptIntro(introId: string, by: string): Promise<Intro> {
  return introCall(`/intros/${encodeURIComponent(introId)}/accept`, by);
}

export function declineIntro(introId: string, by: string): Promise<Intro> {
  return introCall(`/intros/${encodeURIComponent(introId)}/decline`, by);
}

/** Propose (or change) when and where. `at` is any ISO time with a timezone. */
export function proposeMeeting(introId: string, by: string, at: string, place: string): Promise<Intro> {
  return request<Intro>(`/intros/${encodeURIComponent(introId)}/meeting`, asOwner(by, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ by, at, place }),
  }));
}

/** `seenAt` is the time on screen: if the other side changed it meanwhile, 409 meeting_changed. */
export function confirmMeeting(introId: string, by: string, seenAt?: string): Promise<Intro> {
  return request<Intro>(`/intros/${encodeURIComponent(introId)}/meeting/confirm`, asOwner(by, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(seenAt ? { by, at: seenAt } : { by }),
  }));
}

/** "I can't make it": either side cancels the meeting; either may propose another time afterwards. */
export function cancelMeeting(introId: string, by: string): Promise<Intro> {
  return introCall(`/intros/${encodeURIComponent(introId)}/meeting/cancel`, by);
}

export interface StandProposal {
  at: string;
  place: string;
  staffed: boolean;
  team: string;
  target: string;
}

export function getStandProposal(standId: string, by: string): Promise<StandProposal> {
  return request<StandProposal>(`/stands/${encodeURIComponent(standId)}/meeting?by=${encodeURIComponent(by)}`, asOwner(by));
}

export function bookStandMeeting(standId: string, by: string, slot: StandProposal): Promise<Intro> {
  return request<Intro>(`/stands/${encodeURIComponent(standId)}/meeting`, asOwner(by, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ by, at: slot.at, target: slot.target }),
  }));
}

export function getIntros(profileId: string): Promise<Intro[]> {
  return request<Intro[]>(`/profiles/${encodeURIComponent(profileId)}/intros`, asOwner(profileId));
}

// ---------- Reveal after a double yes ----------

/** Your own secrets from the interview, to tick which ones to show after a double yes. */
export function getRevealOptions(profileId: string): Promise<SharedItem[]> {
  return request<SharedItem[]>(`/profiles/${encodeURIComponent(profileId)}/reveal-options`, asOwner(profileId));
}

/** Replaces what `by` shows the other side of this intro. 409 `no_person`: nobody can read it. */
export function revealToIntro(introId: string, by: string, revealedItemIds: string[]): Promise<Intro> {
  return request<Intro>(`/intros/${encodeURIComponent(introId)}/reveal`, asOwner(by, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ by, revealed_item_ids: revealedItemIds }),
  }));
}

export interface RunHandlers {
  onEvent: (ev: RunEvent) => void;
  /** Called once per server event received, so a reconnect can ask for the ones after it. */
  onReceived?: () => void;
  /** The connection dropped before `done`. The stream is closed; the caller decides whether to reconnect. */
  onConnectionError: () => void;
}

/**
 * Starts the run of a profile, or joins the one in flight. Call it once per visit:
 * to follow the run again afterwards use `streamRun` with the same `runId`.
 */
export async function startRun(profileId: string): Promise<string> {
  try {
    const r = await request<{ run_id: string }>(`/profiles/${encodeURIComponent(profileId)}/runs`, asOwner(profileId, { method: "POST" }));
    return r.run_id;
  } catch (e) {
    if (e instanceof ApiError && e.status === 429) {
      throw new ApiError("Too many runs right now, try again in a minute.", 429);
    }
    throw e;
  }
}

/** Outside text comes from a third-party service: keep plain strings only, drop anything else. */
function readOutside(v: unknown): OutsideItem[] {
  if (!Array.isArray(v)) return [];
  const str = (x: unknown) => (typeof x === "string" ? x : "");
  // `why` arrives as a string or a list of strings.
  const why = (x: unknown) => (Array.isArray(x) ? x.filter((w) => typeof w === "string").join(". ") : str(x));
  return v
    .filter((o): o is Record<string, unknown> => !!o && typeof o === "object")
    .map((o) => ({ simulated: o.simulated === true, person_id: str(o.person_id), display_name: str(o.display_name), headline: str(o.headline), why: why(o.why) }))
    .filter((o) => o.person_id && o.display_name);
}

/** Aggregate counters from platform/runs.py. Stages without calls are absent. */
export interface RunSummary {
  run_id: string;
  status: "running" | "done" | "error";
  started_at: string;
  finished_at: string | null;
  duration_ms: number | null;
  candidates: number;
  conversations: number;
  matches: number;
  errors: number;
  cached: boolean;
  stages: Partial<Record<"shortlist" | "converse" | "judge" | "decide", {
    calls: number;
    errors: number;
    cached: number;
    models?: string[];
  }>>;
}

export async function getRun(runId: string): Promise<RunSummary> {
  // A slow telemetry request must not keep a working stream or results page waiting indefinitely.
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 5000);
  try {
    return await request<RunSummary>(`/runs/${encodeURIComponent(runId)}`, { signal: controller.signal });
  } finally {
    clearTimeout(timeout);
  }
}

/**
 * Streams the events of a run, skipping the first `after` ones (those already received).
 * Returns a function that closes the stream. The stream is closed on `done` and on a connection error:
 * an open EventSource would reconnect by itself, without `after`.
 */
export function streamRun(runId: string, after: number, handlers: RunHandlers): () => void {
  const es = new EventSource(`${API_URL}/runs/${encodeURIComponent(runId)}/stream?after=${Math.max(0, Math.floor(after))}`);
  let finished = false;
  const close = () => {
    finished = true;
    es.close();
  };

  const parse = (e: Event): Record<string, unknown> | null => {
    handlers.onReceived?.();
    try {
      return JSON.parse((e as MessageEvent).data);
    } catch {
      return null;
    }
  };

  es.addEventListener("shortlist", (e) => {
    const d = parse(e);
    if (d) handlers.onEvent({ type: "shortlist", candidates: (d.candidates as Candidate[]) ?? [], outside: readOutside(d.outside) });
  });
  es.addEventListener("turn", (e) => {
    const d = parse(e);
    if (d) handlers.onEvent({ type: "turn", with: String(d.with), turn: { speaker: String(d.speaker), text: String(d.text) } });
  });
  es.addEventListener("verdict", (e) => {
    const d = parse(e);
    if (d) handlers.onEvent({ type: "verdict", with: String(d.with ?? d.b_id), verdict: d as unknown as Verdict });
  });
  es.addEventListener("result", (e) => {
    const d = parse(e);
    if (d) handlers.onEvent({ type: "result", with: String(d.with ?? d.b_id), result: d as unknown as MatchResult });
  });
  // A delete emptied an event in place. It still counts towards `after` (onReceived), and nothing else happens.
  es.addEventListener("redacted", () => handlers.onReceived?.());
  es.addEventListener("done", (e) => {
    const d = parse(e) ?? {};
    close();
    handlers.onEvent({ type: "done", matches: Number(d.matches ?? 0), errors: Number(d.errors ?? 0) });
  });
  // The server's `error` event and the browser's connection error share this name.
  // A server event carries data; a connection error does not.
  es.addEventListener("error", (e) => {
    if (e instanceof MessageEvent && typeof e.data === "string" && e.data) {
      const d = parse(e) ?? {};
      handlers.onEvent({
        type: "error",
        with: typeof d.with === "string" ? d.with : null,
        stage: String(d.stage ?? "run"),
        message: String(d.message ?? "Something went wrong"),
      });
      return;
    }
    if (finished) return;
    close();
    handlers.onConnectionError();
  });

  return close;
}

// ---------- Room screen (GET /event/live): anonymous totals only, no names, ids or texts ----------

export interface LiveStats {
  people: number;
  people_live: number;
  runs_active: number;
  talking: number;
  conversations_done: number;
  said_no: number;
  double_yes: number;
}

export interface LiveTick {
  kind: string;
  text: string;
  at: number;
}

export interface LiveHandlers {
  /** Every message starts from a full picture: the server sends a snapshot on each (re)connection. */
  onStats: (s: LiveStats, ticker?: LiveTick[]) => void;
  onTick: (t: LiveTick) => void;
  onConnectionError: () => void;
}

const num = (v: unknown) => (typeof v === "number" && Number.isFinite(v) ? v : 0);

function readStats(d: Record<string, unknown>): LiveStats {
  return {
    people: num(d.people),
    people_live: num(d.people_live),
    runs_active: num(d.runs_active),
    talking: num(d.talking),
    conversations_done: num(d.conversations_done),
    said_no: num(d.said_no),
    double_yes: num(d.double_yes),
  };
}

/** Follows the room feed. Returns a function that closes it. The stream is closed on a connection error:
 *  the caller reconnects (an open EventSource would, but a snapshot restarts the picture either way). */
export function streamLive(handlers: LiveHandlers): () => void {
  const es = new EventSource(`${API_URL}/event/live`);
  let finished = false;
  const read = (e: Event): Record<string, unknown> | null => {
    try {
      const d = JSON.parse((e as MessageEvent).data);
      return d && typeof d === "object" ? d : null;
    } catch {
      return null;
    }
  };
  es.addEventListener("snapshot", (e) => {
    const d = read(e);
    if (!d) return;
    const ticker = Array.isArray(d.ticker)
      ? (d.ticker as Record<string, unknown>[]).map((t) => ({ kind: String(t.kind), text: String(t.text), at: num(t.at) }))
      : [];
    handlers.onStats(readStats(d), ticker);
  });
  es.addEventListener("stats", (e) => {
    const d = read(e);
    if (d) handlers.onStats(readStats(d));
  });
  es.addEventListener("tick", (e) => {
    const d = read(e);
    if (d) handlers.onTick({ kind: String(d.kind), text: String(d.text), at: num(d.at) });
  });
  es.onerror = () => {
    if (finished) return;
    finished = true;
    es.close();
    handlers.onConnectionError();
  };
  return () => {
    finished = true;
    es.close();
  };
}

// ---------- J6: the participant's progress (read with the connector token, never stored) ----------

export type ProgressStateName = "profile_received" | "searching" | "suggestions_ready" | "brief_sent";

export interface ProgressState {
  n: number;
  state: ProgressStateName;
  /** Short Spanish label written by the API ("Perfil recibido", "2 sugerencias listas"). */
  label: string;
  /** ISO 8601, UTC. */
  at: string | null;
  /** The people behind this state are synthetic or seed profiles. */
  simulated: boolean;
  count?: number;
}

export interface Progress {
  source: string;
  profile: string | null;
  status: "waiting_profile" | "waiting_run" | "running" | "done" | "failed";
  done: boolean;
  notify: boolean;
  states: ProgressState[];
}

/** J6: the four progress states of the profile behind this token, as data. */
export function getProgress(token: string): Promise<Progress> {
  return request<Progress>(`/a/${encodeURIComponent(token)}/updates`, { headers: { Accept: "application/json" } });
}

/** J6: the participant's switch for their assistant's notices. 409 until the profile has arrived. */
export async function setProgressNotify(token: string, notify: boolean): Promise<boolean> {
  const b = await request<{ notify: boolean }>(`/a/${encodeURIComponent(token)}/notify`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ notify }),
  });
  return b.notify === true;
}

/** J6: the progress view's address for a connector token (in the fragment: never sent to the web server). */
export function progressPath(token: string): string {
  return `/progress#${encodeURIComponent(token)}`;
}
