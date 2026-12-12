import { Suspense } from "react";
import { ConnectAgent } from "@/components/connect-agent";
import { ConnectInstinct, InstinctMark } from "@/components/connect-instinct";
import { FairIntro } from "@/components/fair-intro";
import { JoinBoxes } from "@/components/join-boxes";
import { JoinRole } from "@/components/join-role";
import { JoinForm } from "@/components/join-form";
import { hasInstinctIcon } from "@/lib/instinct-icon";

const glyph = "h-5 w-5 fill-none stroke-current stroke-[1.75] [stroke-linecap:round] [stroke-linejoin:round]";

type Params = Promise<{ event?: string | string[]; as?: string | string[] }>;
const FAIR_SLUG = /^[a-z0-9-]{3,40}$/; // a client module's exports are references on the server, not values

// The whole page waits for the query, read on the server and streamed in the same response: with ?event the fair's
// hero (or its skeleton) is there in the first paint, so nothing jumps down when it loads, even on a slow phone.
export default function Page({ searchParams }: { searchParams: Params }) {
  return (
    <Suspense fallback={null}>
      <JoinPage searchParams={searchParams} />
    </Suspense>
  );
}

async function JoinPage({ searchParams }: { searchParams: Params }) {
  const { event: raw, as } = await searchParams; // ?as=recruiter opens the recruiters' side
  const slug = typeof raw === "string" && FAIR_SLUG.test(raw) ? raw : null;
  const icon = hasInstinctIcon();
  return (
    <div className="space-y-8">
      {slug && <FairIntro slug={slug} part="top" />}
      <JoinRole key={slug ?? "default"} initial={as === "recruiter" ? "recruiter" : "job"}>
        <JoinBoxes
          boxes={[
            {
              id: "about",
              title: "CV or short form",
              subtitle: "No account needed. Add a CV or tell us what you want and offer.",
              mark: (
                <svg viewBox="0 0 20 20" className={glyph}>
                  <path d="M10 9.5a3 3 0 1 0 0-6 3 3 0 0 0 0 6ZM4 17a6 6 0 0 1 12 0" />
                </svg>
              ),
              children: <JoinForm event={slug ?? undefined} />,
            },
            {
              id: "instinct",
              title: "Connect with Instinct",
              subtitle: "For existing Instinct users on WhatsApp.",
              mark: icon ? <InstinctMark icon /> : undefined,
              children: <ConnectInstinct icon={icon} event={slug ?? undefined} />,
            },
            {
              id: "agent",
              title: "Connect your own agent",
              subtitle: "Use an MCP connector or paste a profile from your assistant.",
              mark: (
                <svg viewBox="0 0 20 20" className={glyph}>
                  <path d="M7 2.5v4M13 2.5v4M5 6.5h10v3a5 5 0 0 1-10 0zM10 14.5v3" />
                </svg>
              ),
              children: (
                <div className="max-w-xl space-y-4 [&:has(>details[open])>.connector-choice]:hidden">
                  <div className="connector-choice"><ConnectAgent event={slug ?? undefined} /></div>
                  <details className="group/nomcp border-t border-ink/10 pt-3 open:border-0 open:pt-0">
                    <summary className="flex min-h-11 cursor-pointer list-none items-center gap-2 font-medium [-webkit-tap-highlight-color:transparent] [&::-webkit-details-marker]:hidden">
                      <svg aria-hidden viewBox="0 0 20 20" className={`${glyph} h-4 w-4 transition-transform duration-200 group-open/nomcp:rotate-90`}>
                        <path d="M7.5 5 12.5 10 7.5 15" />
                      </svg>
                      <span className="group-open/nomcp:hidden">My assistant has no MCP</span>
                      <span className="hidden group-open/nomcp:inline">Use the MCP connector instead</span>
                    </summary>
                    <div className="pt-4">
                      <JoinForm event={slug ?? undefined} pasteOnly />
                    </div>
                  </details>
                </div>
              ),
            },
          ]}
        />
        {/* From the fair's QR: who is at the stands, after the ways to join, so the action is on the first screen. */}
        {slug && <FairIntro slug={slug} part="companies" />}
      </JoinRole>
    </div>
  );
}
