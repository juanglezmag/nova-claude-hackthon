import type { ComponentType } from "react";
import type { Sample } from "./sample";

/** The four screens every version shows: two for the job seeker, two for the recruiter. */
export type Screen = "results" | "match" | "shortlist" | "brief";

export interface ScreenProps {
  /** Invented people only. The same for every version, so only the design changes. */
  data: Sample;
  /** Opens another screen inside the same frame: a match from the results, a brief from the shortlist, and back. */
  go: (screen: Screen) => void;
}

/** One version = one file in ./versions, with this as its default export (#356). Nothing in it may reach the real app. */
export interface StyleVersion {
  slug: string;
  name: string;
  /** The idea in one short sentence. */
  idea: string;
  /** What is different from today's look: three short points. */
  differences: [string, string, string];
  screens: Record<Screen, ComponentType<ScreenProps>>;
  /** True until somebody builds it. */
  soon?: boolean;
}

export const SCREENS: { id: Screen; side: "Job seeker" | "Recruiter"; label: string }[] = [
  { id: "results", side: "Job seeker", label: "Results" },
  { id: "match", side: "Job seeker", label: "One match" },
  { id: "shortlist", side: "Recruiter", label: "Shortlist" },
  { id: "brief", side: "Recruiter", label: "Candidate brief" },
];
