import { Suspense } from "react";
import { ConnectAgent } from "@/components/connect-agent";
import { ConnectInstinct, InstinctMark } from "@/components/connect-instinct";
import { Meeting } from "@/components/event-view";
import { FairIntro } from "@/components/fair-intro";
import { JoinBoxes } from "@/components/join-boxes";
import { JoinRole } from "@/components/join-role";
import { DemoButton, JoinForm } from "@/components/join-form";
import { JoinFormForEvent } from "@/components/join-form-for-event";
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
      <JoinRole initial={as === "recruiter" ? "recruiter" : "job"}>
      <DemoButton />
      <div className="lg:grid lg:grid-cols-[minmax(0,1fr)_22rem] lg:items-start lg:gap-8">
      <JoinBoxes
        boxes={[
          {
            id: "instinct",
            title: "Connect with Instinct",
            subtitle: "One tap on WhatsApp. Instinct already knows you.",
            mark: icon ? <InstinctMark icon /> : undefined,
            children: <ConnectInstinct icon={icon} />,
          },
          {
            id: "agent",
            title: "Connect your own agent",
            subtitle: "Claude, ChatGPT or any assistant with MCP.",
            mark: (
              <svg viewBox="0 0 20 20" className={glyph}>
                <path d="M7 2.5v4M13 2.5v4M5 6.5h10v3a5 5 0 0 1-10 0zM10 14.5v3" />
              </svg>
            ),
            children: (
              <div className="space-y-8">
                <ConnectAgent />
                <details className="group/nomcp max-w-xl border-t border-ink/10 pt-5">
                  <summary className="flex min-h-11 cursor-pointer list-none items-center gap-2 font-medium [-webkit-tap-highlight-color:transparent] [&::-webkit-details-marker]:hidden">
                    <svg aria-hidden viewBox="0 0 20 20" className={`${glyph} h-4 w-4 transition-transform duration-200 group-open/nomcp:rotate-90`}>
                      <path d="M7.5 5 12.5 10 7.5 15" />
                    </svg>
                    My assistant has no MCP
                  </summary>
                  <div className="pt-4">
                    <Suspense fallback={<JoinForm pasteOnly />}>
                      <JoinFormForEvent pasteOnly />
                    </Suspense>
                  </div>
                </details>
              </div>
            ),
          },
          {
            id: "about",
            title: "Tell us about you",
            subtitle: "Your CV or a short form. We build your agent.",
            mark: (
              <svg viewBox="0 0 20 20" className={glyph}>
                <path d="M10 9.5a3 3 0 1 0 0-6 3 3 0 0 0 0 6ZM4 17a6 6 0 0 1 12 0" />
              </svg>
            ),
            children: (
              <Suspense fallback={<JoinForm />}>
                <JoinFormForEvent />
              </Suspense>
            ),
          },
        ]}
      />
      {/* Laptops: what you get at the end, next to the ways to join. */}
      <div className="hidden rounded-xl border border-ink/20 lg:block">
        <Meeting />
      </div>
      </div>
      {/* From the fair's QR: who is at the stands, after the ways to join, so the action is on the first screen. */}
      {slug && <FairIntro slug={slug} part="companies" />}
      </JoinRole>
    </div>
  );
}
