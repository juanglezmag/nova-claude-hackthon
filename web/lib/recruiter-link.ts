// A link that signs a recruiter in: /recruiter#code=KARUMI-XXXX-XXXX-XXXX&name=Ana
// The code goes after the #, which browsers never send to a server, and the page takes it out of the address bar at once.
// Whoever has the link can answer for the company, as with the code itself.

export interface RecruiterLink {
  code: string;
  name: string;
}

const NO_NAME = "The recruiter"; // the candidate reads it: "The recruiter said yes"

export function parseRecruiterLink(hash: string): RecruiterLink | null {
  const p = new URLSearchParams(hash.replace(/^#/, ""));
  const code = (p.get("code") ?? "").trim();
  if (!code) return null;
  return { code: code.slice(0, 60), name: (p.get("name") ?? "").trim().slice(0, 40) || NO_NAME };
}

export function recruiterLink(origin: string, code: string, name = ""): string {
  const p = new URLSearchParams(name.trim() ? { code, name: name.trim() } : { code });
  return `${origin}/recruiter#${p}`;
}
