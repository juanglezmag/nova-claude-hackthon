import { askLabel } from "@/lib/brief";
/** Meetings: pure helpers. Every time people type or read is Madrid time, whatever clock their device has. */

export const TZ = "Europe/Madrid";
export const CLASH_MS = 30 * 60 * 1000; // two meetings closer than this cannot both happen
const MEETING_MIN = 20; // length used for the calendar file

const parts = new Intl.DateTimeFormat("en-US", {
  timeZone: TZ,
  hourCycle: "h23",
  year: "numeric",
  month: "2-digit",
  day: "2-digit",
  hour: "2-digit",
  minute: "2-digit",
  second: "2-digit",
});

function madridFields(ms: number) {
  const f: Record<string, number> = {};
  for (const p of parts.formatToParts(new Date(ms))) if (p.type !== "literal") f[p.type] = Number(p.value);
  return f;
}

/** Minutes Madrid is ahead of UTC at that instant (60 in winter, 120 in summer). */
function offsetMin(ms: number): number {
  const f = madridFields(ms);
  return (Date.UTC(f.year, f.month - 1, f.day, f.hour, f.minute, f.second) - Math.floor(ms / 1000) * 1000) / 60000;
}

/** "2026-12-13T11:30" typed as Madrid time → ISO instant. null if it is not a valid value. */
export function madridWallToIso(wall: string): string | null {
  const m = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})$/.exec(wall);
  if (!m) return null;
  const guess = Date.UTC(+m[1], +m[2] - 1, +m[3], +m[4], +m[5]);
  let t = guess - offsetMin(guess) * 60000;
  t = guess - offsetMin(t) * 60000; // second pass settles the day the clocks change
  return isNaN(t) ? null : new Date(t).toISOString();
}

/** ISO instant → the "YYYY-MM-DDTHH:mm" an <input type="datetime-local"> shows, in Madrid time. */
export function isoToMadridWall(iso: string): string {
  const f = madridFields(new Date(iso).getTime());
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${f.year}-${pad(f.month)}-${pad(f.day)}T${pad(f.hour)}:${pad(f.minute)}`;
}

/** The next half hour at least 30 minutes away, as Madrid wall time. */
export function nextHalfHourWall(now = Date.now()): string {
  const half = 30 * 60 * 1000;
  return isoToMadridWall(new Date(Math.ceil((now + half) / half) * half).toISOString());
}

export function dayLabel(iso: string) {
  return new Date(iso).toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long", timeZone: TZ });
}

export function timeLabel(iso: string) {
  return new Date(iso).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", timeZone: TZ });
}

/** Ids of meetings less than CLASH_MS from their neighbour in time (enough: a clash with a farther one implies one with a nearer one). */
export function clashes(list: { id: string; at: string }[]): Set<string> {
  const sorted = [...list].sort((a, b) => new Date(a.at).getTime() - new Date(b.at).getTime());
  const out = new Set<string>();
  sorted.forEach((a, n) => {
    const b = sorted[n + 1];
    if (b && new Date(b.at).getTime() - new Date(a.at).getTime() < CLASH_MS) out.add(a.id).add(b.id);
  });
  return out;
}

/** One calendar event (RFC 5545). Text from other people is flattened: no line breaks or control characters. */
export function buildIcs(m: { id: string; at: string; name: string; place: string; question?: string }): string {
  const stamp = (d: Date) => d.toISOString().replace(/[-:]/g, "").replace(/\.\d{3}/, "");
  const esc = (s: string) => s.replace(/[\u0000-\u001f\u007f]+/g, " ").replace(/[\\,;]/g, (c) => `\\${c}`).slice(0, 200);
  const start = new Date(m.at);
  const end = new Date(start.getTime() + MEETING_MIN * 60 * 1000);
  return [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//Agent networking//EN",
    "BEGIN:VEVENT",
    `UID:${m.id.replace(/[^A-Za-z0-9-]/g, "")}@agent-networking`,
    `DTSTAMP:${stamp(new Date())}`,
    `DTSTART:${stamp(start)}`,
    `DTEND:${stamp(end)}`,
    `SUMMARY:${esc(`Meet ${m.name}`)}`,
    `LOCATION:${esc(m.place)}`,
    m.question ? `DESCRIPTION:${esc(`${askLabel(m.name)}: ${m.question}`)}` : "",
    "END:VEVENT",
    "END:VCALENDAR",
  ]
    .filter(Boolean)
    .map(fold)
    .join("\r\n");
}

/** RFC 5545 line folding: no line longer than 75 characters; continuations start with a space. */
function fold(line: string): string {
  const out: string[] = [];
  for (let i = 0; i < line.length; i += i === 0 ? 75 : 74) out.push((i === 0 ? "" : " ") + line.slice(i, i + (i === 0 ? 75 : 74)));
  return out.join("\r\n");
}
