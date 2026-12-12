// The match moment at the end of a run: which booked meeting to celebrate, and words true to its state.
// Type-only imports, so `npm test` runs it.
import type { Intro, Meeting } from "@/lib/api";

/** A live professional meeting on an accepted intro: not cancelled, not a beer at the bar. */
function live(i: Intro): Meeting | null {
  const m = i.status === "accepted" ? i.meeting : null;
  return m && m.status !== "cancelled" && i.kind !== "beer" ? m : null;
}

function time(m: Meeting): number {
  const t = new Date(m.at).getTime();
  return Number.isNaN(t) ? Number.MAX_SAFE_INTEGER : t;
}

/** The meeting to celebrate: a confirmed one first, then the earliest. None: undefined. */
export function heroOf(intros: Intro[]): Intro | undefined {
  return intros
    .filter((i) => live(i))
    .sort((a, b) => {
      const ma = live(a)!, mb = live(b)!;
      return (ma.status === "confirmed" ? 0 : 1) - (mb.status === "confirmed" ? 0 : 1) || time(ma) - time(mb);
    })[0];
}

export type MatchState = "held" | "confirm" | "waiting";

/** held: both sides confirmed the time. confirm: the other side proposed it, you confirm. waiting: your agent proposed it. */
export function matchState(m: Pick<Meeting, "status" | "proposed_by_you">): MatchState {
  if (m.status === "confirmed") return "held";
  return m.proposed_by_you ? "waiting" : "confirm";
}

export function matchCopy(state: MatchState, name: string): { title: string; note: string; link: string } {
  switch (state) {
    case "held":
      return { title: `You're meeting ${name}`, note: "Both agents said yes. Your time is held.", link: "See in Meetings" };
    case "confirm":
      return { title: `Meeting proposed with ${name}`, note: "Both agents said yes. Confirm the time in Meetings.", link: "Confirm in Meetings" };
    case "waiting":
      return { title: `Meeting proposed with ${name}`, note: `Both agents said yes. Waiting for ${name} to confirm the time.`, link: "See in Meetings" };
  }
}
