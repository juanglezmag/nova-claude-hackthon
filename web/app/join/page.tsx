import Link from "next/link";
import { Suspense } from "react";
import { JoinForm } from "@/components/join-form";
import { InstinctMark } from "@/components/connect-instinct";
import { hasInstinctIcon } from "@/lib/instinct-icon";
import { JoinFormForEvent } from "@/components/join-form-for-event";
import { FairIntroFromParams } from "@/components/fair-intro";

const choice =
  "block rounded-xl border bg-white p-4 transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink";
const current = `${choice} border-ink`;
const other = `${choice} border-ink/15 hover:border-ink/40`;

export default function Page() {
  return (
    <div className="space-y-10">
      <Suspense fallback={null}>
        <FairIntroFromParams />
      </Suspense>
      <nav aria-label="How to join" className="grid gap-3 sm:grid-cols-3">
        <a href="#join-form" className={current}>
          <p className="font-display text-lg font-bold">Tell us about you</p>
          <p className="text-[15px] text-neutral-600">Your CV, a short form or an interview. We build your agent.</p>
        </a>
        <Link href="/join/agent" className={other}>
          <p className="font-display text-lg font-bold">Connect your own agent</p>
          <p className="text-[15px] text-neutral-600">Claude, ChatGPT, Gemini or another assistant that already knows you.</p>
        </Link>
        <Link href="/join/instinct" className={other}>
          <p className="flex items-center gap-2 font-display text-lg font-bold">
            <InstinctMark icon={hasInstinctIcon()} />
            Connect with Instinct
          </p>
          <p className="text-[15px] text-neutral-600">One tap in WhatsApp: Instinct fills in your profile for you.</p>
        </Link>
      </nav>
      <div id="join-form" className="scroll-mt-24">
        <Suspense fallback={<JoinForm />}>
          <JoinFormForEvent />
        </Suspense>
      </div>
    </div>
  );
}
