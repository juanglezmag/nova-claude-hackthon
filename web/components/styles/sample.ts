// The sample data of the style comparison (#356). Every person and company here is invented. Imports nothing.

export interface SampleMatch {
  id: string;
  company: string;
  team: string;
  role: string;
  score: number; // 0-100
  goodForYou: number; // 0-5
  goodForThem: number; // 0-5
  why: string[];
  ask: string;
  meeting: { time: string; day: string; place: string; status: "Confirmed" | "Waiting" } | null;
}

export interface SampleCandidate {
  id: string;
  name: string;
  headline: string;
  score: number;
  why: string[];
  check: string;
  ask: string;
  status: "Needs your answer" | "Accepted" | "On the waitlist";
  time: string | null;
}

export interface Sample {
  event: string;
  seeker: { name: string; headline: string; conversations: number; matches: SampleMatch[]; saidNo: { company: string; reason: string }[] };
  recruiter: { name: string; company: string; role: string; talked: number; goodFits: number; meetings: number; waiting: number; candidates: SampleCandidate[] };
}

export const SAMPLE: Sample = {
  event: "Madrid Job Fair",
  seeker: {
    name: "Marta Vidal",
    headline: "Builds and tests AI agents",
    conversations: 12,
    matches: [
      {
        id: "m1",
        company: "Lumen Robotics",
        team: "Engineering",
        role: "AI engineer, agent testing",
        score: 92,
        goodForYou: 5,
        goodForThem: 4,
        why: ["They need someone who tests AI agents every day", "The job is in Madrid, as you asked", "You would work with a small team"],
        ask: "How do you find out that an agent got worse after a change?",
        meeting: { time: "11:30", day: "Today", place: "Stand 4", status: "Confirmed" },
      },
      {
        id: "m2",
        company: "Orbita Health",
        team: "Hiring",
        role: "Backend engineer, voice agents",
        score: 81,
        goodForYou: 4,
        goodForThem: 4,
        why: ["They build voice agents for clinics", "You know Python and testing"],
        ask: "What does a normal week look like for this team?",
        meeting: { time: "12:15", day: "Today", place: "Stand 7", status: "Waiting" },
      },
      {
        id: "m3",
        company: "Faro Energy",
        team: "Data",
        role: "Data engineer",
        score: 73,
        goodForYou: 3,
        goodForThem: 4,
        why: ["They want someone careful with data", "Two days a week from home"],
        ask: "Would I work on AI agents in the first six months?",
        meeting: null,
      },
    ],
    saidNo: [{ company: "Nimbus Games", reason: "The job is in Berlin and you want Madrid." }],
  },
  recruiter: {
    name: "Ana Prado",
    company: "Lumen Robotics",
    role: "AI engineer, agent testing",
    talked: 34,
    goodFits: 5,
    meetings: 3,
    waiting: 2,
    candidates: [
      {
        id: "c1",
        name: "Marta Vidal",
        headline: "Builds and tests AI agents",
        score: 92,
        why: ["Wrote automatic checks for an agent that books calendars", "Has put agents in front of real users", "Wants to work in Madrid"],
        check: "She has worked mostly in small teams.",
        ask: "What was the last mistake your tests caught?",
        status: "Accepted",
        time: "11:30",
      },
      {
        id: "c2",
        name: "Teo Marlasca",
        headline: "Backend engineer moving into AI agents",
        score: 86,
        why: ["Strong in Python", "Built a small agent that uses tools"],
        check: "Testing agents is new for him.",
        ask: "How would you test your own agent?",
        status: "Needs your answer",
        time: null,
      },
      {
        id: "c3",
        name: "Noa Castellar",
        headline: "Checks the quality of AI answers",
        score: 83,
        why: ["Designed scoring for AI answers", "Writes clear reports"],
        check: "Less experience with live products.",
        ask: "What makes an answer good enough?",
        status: "Needs your answer",
        time: null,
      },
      {
        id: "c4",
        name: "Iker Solano",
        headline: "Full-stack engineer",
        score: 77,
        why: ["Makes prototypes quickly", "Built a chat assistant"],
        check: "No tests in his projects yet.",
        ask: "What would you test first?",
        status: "On the waitlist",
        time: null,
      },
    ],
  },
};
