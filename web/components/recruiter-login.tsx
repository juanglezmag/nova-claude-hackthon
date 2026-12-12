"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { recruiterSignIn, useRecruiterSession } from "@/lib/recruiter";
import { looksLikeEmail } from "@/lib/spot";
import { ErrorBox } from "@/components/states";
import { Button, ButtonLink, Field } from "@/components/ui";

/** Company code and name. The whole team uses the same code; the name says who answered. */
export function RecruiterLogin({ message }: { message?: string }) {
  const router = useRouter();
  const session = useRecruiterSession();
  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (session && !busy)
    return (
      <div className="space-y-4">
        <p className="text-[17px]">
          You are signed in for <span className="font-semibold">{session.company}</span> as {session.name}.
        </p>
        <ButtonLink href="/recruiter">See who asked to meet you</ButtonLink>
      </div>
    );

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (busy) return;
    if (!code.trim() || !name.trim()) return setError("Type your company code and your name.");
    if (!looksLikeEmail(email)) return setError("Type your work email.");
    setBusy(true);
    setError(null);
    try {
      await recruiterSignIn(code.trim(), name.trim(), email.trim());
      router.push("/recruiter");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not sign in.");
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="max-w-md space-y-5">
      {message && <p className="text-[15px] text-neutral-600">{message}</p>}
      <Field label="Company code" hint="From the organiser. Your whole team uses the same one.">
        <input
          className="field uppercase placeholder:normal-case"
          value={code}
          onChange={(e) => setCode(e.target.value)}
          placeholder="COMPANY-XXXX-XXXX-XXXX"
          autoComplete="off"
          autoCapitalize="characters"
          autoCorrect="off"
          spellCheck={false}
          maxLength={60}
        />
      </Field>
      <Field label="Your name" hint="Your team and the candidates you accept see it.">
        <input className="field" value={name} onChange={(e) => setName(e.target.value)} autoComplete="name" maxLength={40} />
      </Field>
      <Field label="Work email" hint="The candidate gets it after the meeting, so you can follow up.">
        <input
          className="field"
          type="email"
          inputMode="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          autoComplete="email"
          autoCapitalize="none"
          autoCorrect="off"
          spellCheck={false}
          maxLength={120}
          required
        />
      </Field>
      {error && <ErrorBox message={error} />}
      <Button type="submit" disabled={busy} className="w-full sm:w-auto">
        {busy ? "Opening…" : "Open my stand"}
      </Button>
      <p className="text-sm text-neutral-600">No code? Ask the organiser of the event.</p>
    </form>
  );
}
