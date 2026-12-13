/**
 * The 🍺 tab (#337, BEER3): the person-to-person conversations of your agent, with their highlights, and "Cheers" to
 * meet for a beer at the bar after the event. The shape is the one fixed in #337; BEER2 serves it.
 *
 * Until BEER2 is deployed, NEXT_PUBLIC_BEER_MOCK=1 serves the same shape from memory (`mockBeer`), so the tab can be
 * built and shown. Without the flag every call goes to the API.
 */
import { acceptIntro, declineIntro, getIntros, request, type Meeting } from "@/lib/api";
import { getEditToken } from "@/lib/edit-token";
import { BAR_PLACE, freeBarSlot, isBeer, type BeerCard } from "@/lib/beer-shape";
import { madridWallToIso } from "@/lib/meetings";

export * from "@/lib/beer-shape";

export const BEER_MOCK = process.env.NEXT_PUBLIC_BEER_MOCK === "1";

// ---------- API (BEER2) ----------

function owner(pid: string, init: RequestInit = {}): RequestInit {
  const token = getEditToken(pid);
  return token ? { ...init, headers: { ...init.headers, "X-Edit-Token": token } } : init;
}

export function getBeer(pid: string): Promise<BeerCard[]> {
  if (BEER_MOCK) return mockBeer.list(pid);
  return request<BeerCard[]>(`/profiles/${encodeURIComponent(pid)}/beer`, owner(pid));
}

export function sendCheers(cid: string, by: string): Promise<unknown> {
  if (BEER_MOCK) return mockBeer.cheers(by, cid);
  return request(`/conversations/${encodeURIComponent(cid)}/cheers`, owner(by, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ by }),
  }));
}

/** The intro behind a received Cheers: the card's own id when BEER2 sends one, else the pending beer from that person. */
async function introIdFor(card: BeerCard, pid: string): Promise<string> {
  if (card.intro_id) return card.intro_id;
  const found = (await getIntros(pid)).find((i) => isBeer(i) && i.other_id === card.person_id && i.direction === "received" && i.status === "requested");
  if (!found) throw new Error("This Cheers is no longer waiting for an answer.");
  return found.id;
}

/** Cheers back or Not this time: the intro routes, as #337 decided. */
export async function answerCheers(card: BeerCard, pid: string, yes: boolean): Promise<void> {
  if (BEER_MOCK) return mockBeer.answer(pid, card.conversation_id, yes);
  const id = await introIdFor(card, pid);
  await (yes ? acceptIntro(id, pid) : declineIntro(id, pid));
}

// ---------- Local mock, only with NEXT_PUBLIC_BEER_MOCK=1 ----------

/** A Madrid wall time today → ISO, for the bar slots of the mock. */
function tonightAt(hh: number, mm: number, now = new Date()): string {
  const day = now.toLocaleDateString("en-CA", { timeZone: "Europe/Madrid" }); // YYYY-MM-DD
  return madridWallToIso(`${day}T${hh}:${String(mm).padStart(2, "0")}`)!;
}

function barMeeting(at: string): Meeting {
  return { at, place: BAR_PLACE, status: "confirmed", proposed_by_you: false, by_agents: true };
}

function seed(pid: string): BeerCard[] {
  // pid "empty" shows the empty state; pid "worst" the worst case (break-ui): long names, no highlights, many cards.
  if (pid === "empty") return [];
  const base: BeerCard[] = [
    {
      conversation_id: "mock-c1",
      person_id: "mock-p1",
      display_name: "Lucía Fernández",
      headline: "Product designer at a fintech",
      matched: true,
      highlights: [
        { kind: "funny", text: "Both agents admitted their humans have never finished a single side project." },
        { kind: "common", text: "You both moved to Madrid from Valencia in 2021." },
        { kind: "curious", text: "Lucía restores old Vespa scooters on weekends." },
      ],
      cheers: "none",
      meeting: null,
      interests: ["Restaura Vespas antiguas", "Escalada en el rocódromo los martes"],
    },
    {
      conversation_id: "mock-c2",
      person_id: "mock-p2",
      display_name: "Marco Rossi",
      headline: "Backend engineer, Go and Postgres",
      matched: false,
      highlights: [
        { kind: "common", text: "You both run on Sundays in Casa de Campo." },
        { kind: "funny", text: "His agent opened with a pun about database indexes and did not apologise." },
        { kind: "curious", text: "He keeps a spreadsheet of every croqueta he has tried in Madrid." },
        { kind: "common", text: "Same favourite podcast about startups that failed." },
      ],
      cheers: "received", // BEER6: Marco already sent you his card
      intro_id: "mock-i2",
      meeting: null,
      interests: ["Ha probado más de 40 croquetas distintas en Madrid", "Corre los domingos en Casa de Campo"],
    },
    {
      conversation_id: "mock-c3",
      person_id: "mock-p3",
      display_name: "Aiko Tanaka",
      headline: "Founder, climate data",
      matched: false,
      highlights: [
        { kind: "curious", text: "Aiko learned Spanish from telenovelas." },
        { kind: "funny", text: "The agents spent two turns agreeing that nobody reads the terms." },
        { kind: "common", text: "You both want to hire a first data engineer this spring." },
      ],
      cheers: "accepted",
      meeting: barMeeting(tonightAt(21, 0)),
    },
  ];
  if (pid !== "worst") return base;
  const long = "Maximiliano Alejandro de la Santísima Trinidad Fernández-Villaverde y Montenegro";
  return [
    { ...base[0], conversation_id: "w0", person_id: "w0", display_name: long, headline: "Chief Executive Officer and Co-Founder at Supercalifragilisticexpialidocious Technologies International Holdings", highlights: [] },
    { ...base[1], conversation_id: "w1", person_id: "w1", display_name: "李", headline: "", highlights: [{ kind: "curious", text: "x".repeat(120) }] },
    { ...base[2], conversation_id: "w2", person_id: "w2", display_name: "Ana", cheers: "declined", meeting: null },
    { ...base[2], conversation_id: "w3", person_id: "w3", display_name: "Bea", cheers: "sent", meeting: null },
    ...Array.from({ length: 16 }, (_, n) => ({ ...base[n % 2], conversation_id: `wn${n}`, person_id: `wn${n}`, display_name: `Person ${n + 1}`, cheers: "none" as const })),
  ];
}

const store = new Map<string, BeerCard[]>();

function cardsOf(pid: string): BeerCard[] {
  if (!store.has(pid)) store.set(pid, seed(pid));
  return store.get(pid)!;
}

function update(pid: string, cid: string, patch: Partial<BeerCard>) {
  store.set(pid, cardsOf(pid).map((c) => (c.conversation_id === cid ? { ...c, ...patch } : c)));
}

function nextSlot(pid: string): Meeting | null {
  const busy = cardsOf(pid).flatMap(c => c.meeting ? [c.meeting.at] : []);
  const at = freeBarSlot([tonightAt(20, 30), tonightAt(21, 0), tonightAt(21, 30), tonightAt(20, 0)], busy);
  return at ? barMeeting(at) : null;
}

const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));

export const mockBeer = {
  async list(pid: string): Promise<BeerCard[]> {
    await wait(250);
    return cardsOf(pid).map((c) => ({ ...c, highlights: [...c.highlights] }));
  },
  async cheers(pid: string, cid: string): Promise<{ status: string; meeting: Meeting | null }> {
    await wait(300);
    // Seeded people answer at once in the demo (#337), so a right swipe is an instant "It's a Cheers!".
    const meeting = nextSlot(pid);
    update(pid, cid, { cheers: "accepted", meeting });
    return { status: "accepted", meeting };
  },
  async answer(pid: string, cid: string, yes: boolean): Promise<void> {
    await wait(300);
    update(pid, cid, yes ? { cheers: "accepted", meeting: nextSlot(pid) } : { cheers: "declined" });
  },
};
