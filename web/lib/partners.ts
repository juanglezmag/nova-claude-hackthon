/**
 * The hackathon partners shown as stands at the fair. Public company facts only, read on 12 Dec 2026 from each
 * company's LinkedIn page through Nova (company_profile_get) and from their own websites. No people here.
 */
export interface Partner {
  /** Name as the organiser types it on a stand (matched case-insensitively). */
  match: string[];
  name: string;
  logo: string;
  website: string;
  /** One line, in the company's own words. */
  tagline: string;
  /** What they do, two sentences at most. */
  about: string;
  sector: string;
  size: string;
  hq: string;
  founded?: number;
  stage?: string;
  /** Open roles from the company's LinkedIn Jobs tab or careers page (read 12 Dec 2026), Spain first. */
  jobs?: { title: string; location: string; url: string }[];
}

export const PARTNERS: Partner[] = [
  {
    match: ["nova", "nova talent", "novatalent"],
    name: "Nova",
    logo: "/partners/nova.svg",
    website: "https://novatalent.com",
    tagline: "The global talent and professional network.",
    about:
      "A merit-based professional network for top talent, with mentoring, peer groups and events. Nova Recruiter is its agentic platform to find, contact and recruit talent.",
    sector: "HR tech · Recruitment",
    size: "11-50 employees",
    hq: "Madrid, Spain",
    founded: 2020,
    stage: "Series A",
  },
  {
    match: ["karumi", "karumi ai", "karumi (yc f25)"],
    name: "Karumi",
    logo: "/partners/karumi.png",
    website: "https://karumi.ai",
    tagline: "AI agents that know and show your product.",
    about:
      "Karumi's agent gives live product demos on a company's website, sales calls, onboarding and support, in any language. Used by companies like Workday and Brevo.",
    sector: "Software development",
    size: "11-50 employees",
    hq: "San Francisco, United States",
    stage: "Seed · YC F25",
    jobs: [
      { title: "Product Engineer (Full-Stack)", location: "Madrid · On-site", url: "https://www.linkedin.com/jobs/view/4384911826/" },
      { title: "AI/ML Harness Engineer", location: "Madrid · On-site", url: "https://www.linkedin.com/jobs/view/4325860572/" },
      { title: "Customer Success", location: "New York · On-site", url: "https://www.linkedin.com/jobs/view/4428435298/" },
    ],
  },
  {
    match: ["prosper", "prosper ai", "getprosper"],
    name: "Prosper",
    logo: "/partners/prosper.png",
    website: "https://www.getprosper.ai",
    tagline: "AI phone agents for healthcare.",
    about:
      "Prosper's voice agents handle patient and payor calls: claims status, benefit checks, prior authorisations, scheduling and reminders.",
    sector: "Healthcare AI",
    size: "51-200 employees",
    hq: "New York, United States",
    founded: 2024,
    stage: "Series A",
    jobs: [
      { title: "AI Product Manager", location: "Madrid · Hybrid", url: "https://jobs.ashbyhq.com/prosper-ai/2dbe76ca-9c09-4879-9533-e1847bd31782" },
      { title: "AI Engineer", location: "Barcelona · Hybrid", url: "https://jobs.ashbyhq.com/prosper-ai/fc1781c3-3fee-47f6-bf76-c5e2a6357eaf" },
      { title: "Mid Forward Deployed Engineer", location: "Barcelona · Hybrid", url: "https://jobs.ashbyhq.com/prosper-ai/7784d5bc-5f72-4177-885e-10e2bb1e56e9" },
    ],
  },
  {
    match: ["claude community", "anthropic", "claude"],
    name: "Claude Community",
    logo: "/partners/claude.svg",
    website: "https://claude.com/community",
    tagline: "Where problem solvers think together.",
    about:
      "The community around Claude, Anthropic's AI assistant. Anthropic is an AI safety and research company building reliable, interpretable and steerable AI systems.",
    sector: "AI research",
    size: "501-1000 employees",
    hq: "San Francisco, United States",
    stage: "Series E+",
    jobs: [
      { title: "Enterprise Account Executive, Public Sector", location: "Madrid", url: "https://www.linkedin.com/jobs/view/4485786543/" },
      { title: "Research Engineer, Beneficial Deployments", location: "San Francisco · Hybrid", url: "https://www.linkedin.com/jobs/view/4492839807/" },
    ],
  },
];

const FILLER = new Set(["ai", "inc", "labs", "sl", "the", "madrid", "spain", "yc", "f25", "team", "stand"]);
const norm = (t: string) =>
  t.toLowerCase().replace(/[^a-z0-9]+/g, " ").trim().split(" ").filter((w) => w && !FILLER.has(w)).join(" ");

/** The partner this company is, ignoring case, punctuation and filler words: "Karumi AI Madrid" is Karumi, but
 * "Nova Scotia Power" or "Claude Code Meetup" are nobody (a partner's jobs must never show under someone else). */
export function partnerFor(company: string): Partner | undefined {
  const key = norm(company);
  return key ? PARTNERS.find((p) => p.match.some((m) => norm(m) === key)) : undefined;
}

/** The logo of a stand's company (a partner), from what /event/attendees already sends: `is_stand` and `company`, or
 * the agent's name ("Prosper AI · Hiring") when no company is set. Anyone else, or another company: undefined. */
export function standLogo(a?: { name?: string; is_stand?: boolean; company?: string }): string | undefined {
  if (!a?.is_stand) return undefined;
  const lead = a.name?.includes("·") ? a.name.split("·")[0] : "";
  return (partnerFor(a.company ?? "") ?? (lead ? partnerFor(lead) : undefined))?.logo;
}
