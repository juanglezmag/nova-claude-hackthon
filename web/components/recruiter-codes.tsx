"use client";

import { useCallback, useState } from "react";
import { createRecruiterCode, getRecruiterCompanies, stopRecruiterCode, type RecruiterCompany } from "@/lib/admin-api";
import { recruiterLink } from "@/lib/recruiter-link";
import { useLoad } from "@/lib/use-load";
import { ErrorBox } from "@/components/states";
import { Button, SectionTitle } from "@/components/ui";

/** Organiser: one access code per company, for its whole team. Shown once, right after it is made. */
export function RecruiterCodes({ token, slug }: { token: string; slug: string }) {
  const load = useCallback(() => getRecruiterCompanies(token, slug), [token, slug]);
  const { data, error, retry } = useLoad(load, "Could not load the recruiter codes.");
  const [made, setMade] = useState<{ company: string; code: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState<string | null>(null);
  const [copied, setCopied] = useState<"code" | "link" | null>(null);

  async function run(work: () => Promise<void>) {
    setBusy(true);
    setFailed(null);
    try {
      await work();
      retry();
    } catch (e) {
      setFailed(e instanceof Error ? e.message : "Could not change the code.");
    } finally {
      setBusy(false);
    }
  }

  const create = (c: RecruiterCompany) => {
    if (c.has_code && !window.confirm(`Make a new code for ${c.company}? The old one stops and its team is signed out.`)) return;
    run(async () => {
      setMade(await createRecruiterCode(token, slug, c.company));
      setCopied(null);
    });
  };
  const stop = (c: RecruiterCompany) => {
    if (!window.confirm(`Stop the code of ${c.company}? Its team is signed out.`)) return;
    run(async () => {
      await stopRecruiterCode(token, slug, c.company);
      setMade((m) => (m?.company === c.company ? null : m));
    });
  };

  const copy = async (what: "code" | "link", text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(what);
    } catch {
      // clipboard blocked: the code is on screen to copy by hand
    }
  };

  return (
    <section className="space-y-4">
      <SectionTitle>Recruiter codes</SectionTitle>
      <p className="max-w-[60ch] text-sm text-neutral-600">
        One code per company, for its whole team. They use it on the join page, under “I&apos;m recruiting”. Give it in private: whoever has it can answer for the
        company.
      </p>
      {error && <ErrorBox message={error} onRetry={retry} />}
      {failed && <ErrorBox message={failed} />}
      {made && (
        <div role="status" className="space-y-3 rounded-xl border border-ink p-5">
          <p className="text-[15px]">
            Code for <span className="font-semibold">{made.company}</span>. Copy it now: it is not shown again.
          </p>
          <p className="select-all break-all font-mono text-2xl font-semibold">{made.code}</p>
          <div className="flex flex-wrap gap-3">
            <Button onClick={() => copy("code", made.code)}>{copied === "code" ? "Copied" : "Copy code"}</Button>
            <Button variant="secondary" onClick={() => copy("link", recruiterLink(window.location.origin, made.code))}>
              {copied === "link" ? "Copied" : "Copy sign-in link"}
            </Button>
            <Button variant="secondary" onClick={() => setMade(null)}>
              Hide
            </Button>
          </div>
        </div>
      )}
      {data && data.length === 0 && <p className="text-neutral-600">No companies yet. Write the company of each stand above.</p>}
      {data && data.length > 0 && (
        <ul className="divide-y divide-line border-y border-line">
          {data.map((c) => (
            <li key={c.company} className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3 py-4">
              <div className="min-w-0">
                <p className="break-words font-medium">{c.company}</p>
                <p className="text-sm text-neutral-600">
                  {c.stands.length} {c.stands.length === 1 ? "stand" : "stands"}
                  {c.has_code ? ` · ${c.team.length ? `signed in: ${c.team.join(", ")}` : "code made, nobody signed in"}` : " · no code"}
                </p>
              </div>
              <div className="flex flex-wrap gap-3">
                <Button variant="secondary" disabled={busy} onClick={() => create(c)} aria-label={`${c.has_code ? "New" : "Create"} code for ${c.company}`}>
                  {c.has_code ? "New code" : "Create code"}
                </Button>
                {c.has_code && (
                  <Button variant="secondary" disabled={busy} onClick={() => stop(c)} aria-label={`Stop the code of ${c.company}`}>
                    Stop
                  </Button>
                )}
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
