"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { ApiError } from "@/lib/api";
import { resendRecruiterEmailCode, recruiterSignIn, useRecruiterSession, verifyRecruiterEmail } from "@/lib/recruiter";
import { startDemo } from "@/lib/recruiter-demo";
import { setDemo } from "@/lib/recruiter-demo-store";
import { looksLikeEmail } from "@/lib/spot";
import { ErrorBox } from "@/components/states";
import { Button, ButtonLink, Field } from "@/components/ui";

/** Company code and name. The whole team uses the same code; the name says who answered. */
export function RecruiterLogin({ message }: { message?: string }) {
  const router = useRouter();
  const session = useRecruiterSession();
  const [mode, setMode] = useState<"demo" | "code">("code"); // a real stand first: the live demo uses its company code
  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [verifying, setVerifying] = useState<string | null>(null); // the token of a sign-in that waits for its code
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (session && verifying === session.token)
    return (
      <div className="max-w-md space-y-5">
        <EmailCodeForm token={session.token} onDone={() => router.push("/recruiter")} onSkip={() => router.push("/recruiter")} />
      </div>
    );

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
    if (email.trim() && !looksLikeEmail(email)) return setError("That email does not look right. Check it, or leave it empty.");
    setBusy(true);
    setError(null);
    try {
      const s = await recruiterSignIn(code.trim(), name.trim(), email.trim() || undefined);
      setDemo(null); // a demo stand left open in this tab must not cover the real one
      if (email.trim() && s.email_status === "pending") {
        setVerifying(s.token);
        setBusy(false);
      } else router.push("/recruiter");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not sign in.");
      setBusy(false);
    }
  }

  return (
    <div className="max-w-md space-y-6 lg:max-w-none">
      <fieldset>
        <legend className="sr-only">How do you want to start?</legend>
        <div className="grid max-w-md grid-cols-2 gap-1 rounded-xl bg-neutral-100 p-1">
          {(
            [
              ["code", "I have a company code"],
              ["demo", "Try a demo stand"],
            ] as const
          ).map(([id, label]) => (
            <label
              key={id}
              className="flex min-h-12 cursor-pointer select-none items-center justify-center rounded-[9px] px-2 text-center text-[15px] font-medium leading-tight text-neutral-600 transition-colors duration-150 hover:text-ink has-checked:bg-white has-checked:font-semibold has-checked:text-ink has-checked:ring-1 has-checked:ring-ink/15 has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-ink"
            >
              <input type="radio" name="recruiter-entry" className="sr-only" checked={mode === id} onChange={() => setMode(id)} />
              {label}
            </label>
          ))}
        </div>
      </fieldset>
      {mode === "demo" ? <DemoStart onStart={() => router.push("/recruiter")} /> : codeForm()}
    </div>
  );

  function codeForm() {
    return (
    <form onSubmit={submit} className="space-y-5">
      {message && <p className="text-[15px] text-neutral-600">{message}</p>}
      <div className="grid gap-5 lg:grid-cols-3 lg:items-end">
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
      <Field label="Work email (so candidates can follow up)" hint="Optional. We send you a code to confirm it. After a meeting you both confirmed, the candidate gets this address.">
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
        />
      </Field>
      </div>
      {error && <ErrorBox message={error} />}
      <Button type="submit" disabled={busy} className="w-full sm:w-auto">
        {busy ? "Opening…" : "Open my stand"}
      </Button>
      <p className="text-sm text-neutral-600">
        No code? Ask the organiser of the event, or{" "}
        <button type="button" className="font-medium text-ink underline underline-offset-4" onClick={() => setMode("demo")}>
          try a demo stand
        </button>
        .
      </p>
    </form>
    );
  }
}

/** Demo stand: a company name and your name, no code. Makes no API call: the names stay in this tab. */
function DemoStart({ onStart }: { onStart: () => void }) {
  const [company, setCompany] = useState("");
  const [name, setName] = useState("");
  const [error, setError] = useState<string | null>(null);

  function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!company.trim() || !name.trim()) return setError("Type a company name and your name.");
    setDemo(startDemo(company, name, new Date()));
    onStart();
  }

  return (
    <form onSubmit={submit} className="space-y-5">
      <p className="text-[15px] text-neutral-600">A practice stand with invented candidates. Nothing is sent anywhere, and you accept every meeting yourself.</p>
      <div className="grid gap-5 lg:grid-cols-2 lg:items-end">
      <Field label="Company name" hint="Any name. It is only shown on this screen.">
        <input className="field" value={company} onChange={(e) => setCompany(e.target.value)} autoComplete="off" maxLength={60} />
      </Field>
      <Field label="Your name">
        <input className="field" value={name} onChange={(e) => setName(e.target.value)} autoComplete="name" maxLength={40} />
      </Field>
      </div>
      {error && <ErrorBox message={error} />}
      <Button type="submit" className="w-full sm:w-auto">
        Open the demo stand
      </Button>
    </form>
  );
}

function codeError(e: unknown): string {
  if (e instanceof ApiError) {
    if (e.status === 422) return "That code is not right. Check it and try again.";
    if (e.status === 429) return "Too many tries. Press “Send a new code”.";
    if (e.status === 410) return "That code ran out. Press “Send a new code”.";
  }
  return e instanceof Error ? e.message : "Could not check the code.";
}

/** Step two: the 6-digit code mailed to the work email. `onSkip` leaves it for later (the inbox keeps a banner). */
export function EmailCodeForm({ token, onDone, onSkip }: { token: string; onDone: () => void; onSkip?: () => void }) {
  const [digits, setDigits] = useState("");
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function verify(e: React.FormEvent) {
    e.preventDefault();
    if (busy) return;
    if (!/^\d{6}$/.test(digits)) return setError("Type the 6 digits from the email.");
    setBusy(true);
    setError(null);
    setNote(null);
    try {
      await verifyRecruiterEmail(token, digits);
      onDone();
    } catch (err) {
      setError(codeError(err));
      setBusy(false);
    }
  }

  async function resend() {
    setError(null);
    setNote(null);
    try {
      await resendRecruiterEmailCode(token);
      setNote("A new code is on its way.");
    } catch (err) {
      setError(err instanceof ApiError && err.status === 429 ? "Wait a minute before asking for another code." : err instanceof Error ? err.message : "Could not send a new code.");
    }
  }

  return (
    <form onSubmit={verify} className="space-y-4">
      <Field label="6-digit code" hint="We sent it to your work email. It lasts 10 minutes.">
        <input
          className="field tabular-nums tracking-widest"
          value={digits}
          onChange={(e) => setDigits(e.target.value.replace(/\D/g, "").slice(0, 6))}
          inputMode="numeric"
          autoComplete="one-time-code"
          maxLength={6}
        />
      </Field>
      {note && <p className="text-[15px] text-neutral-600">{note}</p>}
      {error && <ErrorBox message={error} />}
      <div className="flex flex-wrap items-center gap-x-5 gap-y-1">
        <Button type="submit" disabled={busy}>
          {busy ? "Checking…" : "Confirm email"}
        </Button>
        <button type="button" onClick={resend} className="inline-flex min-h-11 items-center text-[15px] underline decoration-ink/30 underline-offset-4 hover:decoration-ink">
          Send a new code
        </button>
        {onSkip && (
          <button type="button" onClick={onSkip} className="inline-flex min-h-11 items-center text-[15px] underline decoration-ink/30 underline-offset-4 hover:decoration-ink">
            Skip for now
          </button>
        )}
      </div>
    </form>
  );
}

/** Shown in the inbox while the work email waits for its code. */
export function EmailBanner({ token, onDone }: { token: string; onDone: () => void }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="space-y-3 rounded-xl border border-ink/20 bg-mint/40 p-4">
      <p className="text-[15px]">Your work email is not confirmed yet. Candidates only get it once it is.</p>
      {open ? (
        <EmailCodeForm token={token} onDone={onDone} onSkip={() => setOpen(false)} />
      ) : (
        <button onClick={() => setOpen(true)} className="inline-flex min-h-11 items-center text-[15px] font-medium underline decoration-ink/30 underline-offset-4 hover:decoration-ink">
          Enter the code
        </button>
      )}
    </div>
  );
}
