"use client";

import { useState } from "react";
import { RecruiterLogin } from "@/components/recruiter-login";
import { PageTitle } from "@/components/ui";

type Role = "job" | "recruiter";

const ROLES: { id: Role; label: string }[] = [
  { id: "job", label: "I'm looking for a job" },
  { id: "recruiter", label: "I'm recruiting" },
];

/**
 * The join page for its two kinds of people. Candidates first (the QR is theirs), so they never have to choose;
 * `children` is their side, kept mounted so what they typed survives a look at the other one.
 */
export function JoinRole({ initial = "job", children }: { initial?: Role; children: React.ReactNode }) {
  const [role, setRole] = useState<Role>(initial);
  return (
    <div className="space-y-5 sm:space-y-7">
      <PageTitle title="Join the event">
        <p>
          {role === "job" ? (
            <>
              Start with a <a href="#about" className="inline-block whitespace-nowrap font-medium text-ink underline underline-offset-4">CV or short form</a>. You can also use{" "}
              <a href="#instinct" className="inline-block whitespace-nowrap font-medium text-ink underline underline-offset-4">Instinct on WhatsApp</a> or{" "}
              <a href="#agent" className="inline-block whitespace-nowrap font-medium text-ink underline underline-offset-4">your own assistant</a>.
            </>
          ) : "Sign in with the code from your organiser to review meeting requests at your stand."}
        </p>
      </PageTitle>
      <fieldset>
        <legend className="sr-only">What brings you here?</legend>
        <div className="grid max-w-xl grid-cols-2 gap-1 rounded-xl bg-neutral-100 p-1">
          {ROLES.map((r) => (
            <label
              key={r.id}
              className="flex min-h-12 cursor-pointer select-none items-center justify-center rounded-[9px] px-2 text-center text-[15px] font-medium leading-tight text-neutral-600 transition-colors duration-150 hover:text-ink has-checked:bg-white has-checked:font-semibold has-checked:text-ink has-checked:ring-1 has-checked:ring-ink/15 has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-ink"
            >
              <input type="radio" name="role" className="sr-only" checked={role === r.id} onChange={() => setRole(r.id)} />
              {r.label}
            </label>
          ))}
        </div>
      </fieldset>
      <div hidden={role !== "job"} className="space-y-8">
        {children}
      </div>
      {role === "recruiter" && <RecruiterLogin />}
    </div>
  );
}
