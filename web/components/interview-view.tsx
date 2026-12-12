"use client";

import { useEffect, useRef, useState } from "react";
import { ApiError, finishInterview, sendTurn, startInterview, startVoice, type InterviewCard } from "@/lib/api";
import { connectVoice, type Caption, type VoiceHandle } from "@/lib/interview-voice";
import { ErrorBox } from "@/components/states";
import { Button, PageTitle } from "@/components/ui";
import { CardReview, Saved, type Shared } from "@/components/card-review";

// The voice agent closes the call by itself. If its signal never arrives, this is the safety net:
// the script's hard cap (6 min plus 60 s).
const HARD_CAP_MS = 420_000;

type Phase = "start" | "text" | "voice" | "finishing" | "review" | "saved";
type Line = { who: "agent" | "you"; text: string };

/** The interview: voice or text, then the card review. Nothing here is stored in the browser. */
export function InterviewView({ pid }: { pid: string }) {
  const [phase, setPhase] = useState<Phase>("start");
  const [language, setLanguage] = useState<"en" | "es">("es");
  const [iid, setIid] = useState<string | null>(null);
  const [lines, setLines] = useState<Line[]>([]);
  const [captions, setCaptions] = useState<Caption[]>([]);
  const [draft, setDraft] = useState("");
  const [canEnd, setCanEnd] = useState(false);
  // #321: the closing line arrived (text) or the voice call dropped. The review button then sits right after the
  // conversation, in view; after the closing line the answer box goes away too.
  const [ended, setEnded] = useState(false);
  const [voiceEnded, setVoiceEnded] = useState(false);
  const [answers, setAnswers] = useState(0); // answers given, or a voice session that already happened
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [finishFailed, setFinishFailed] = useState(false);
  const [card, setCard] = useState<InterviewCard | null>(null);
  const [shared, setShared] = useState<Shared | null>(null);
  const voice = useRef<VoiceHandle | null>(null);
  const cap = useRef<ReturnType<typeof setTimeout> | null>(null);
  const finishing = useRef(false);
  const mounted = useRef(true);
  const reviewButton = useRef<HTMLButtonElement | null>(null);
  const lastQuestion = useRef<HTMLLIElement | null>(null);
  const reviewNow = ended || voiceEnded;

  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
      voice.current?.stop();
      if (cap.current) clearTimeout(cap.current);
    };
  }, []);

  useEffect(() => {
    const el = reviewButton.current;
    if (!reviewNow || !el) return;
    const reduce = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    el.scrollIntoView({ block: "center", behavior: reduce ? "auto" : "smooth" });
    el.focus({ preventScroll: true });
  }, [reviewNow, phase]);

  useEffect(() => {
    if (phase === "text" && lines.length > 1 && !reviewNow) {
      lastQuestion.current?.scrollIntoView({ block: "start" });
    }
  }, [lines, phase, reviewNow]);

  function stopVoice() {
    voice.current?.stop();
    voice.current = null;
    if (cap.current) clearTimeout(cap.current);
    cap.current = null;
  }

  /** Begins the interview (once) and returns its id and opening question. */
  async function ensureInterview() {
    if (iid) return iid;
    const s = await startInterview(pid, language);
    if (!mounted.current) return s.interview_id;
    setIid(s.interview_id);
    setLines([{ who: "agent", text: s.question }]);
    return s.interview_id;
  }

  async function begin(mode: "text" | "voice") {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const id = await ensureInterview();
      if (mode === "text") {
        setPhase("text");
        return;
      }
      try {
        const session = await startVoice(pid, id);
        const handle = await connectVoice(session, {
          onCaption: (c) => {
            if (!mounted.current) return;
            setCaptions((prev) => {
              const i = prev.findIndex((p) => p.id === c.id);
              return i >= 0 ? prev.map((p, k) => (k === i ? c : p)) : [...prev, c].slice(-8);
            });
          },
          onCardReady: () => void finish(id),
          onDropped: () => {
            if (!mounted.current || finishing.current) return;
            voice.current = null;
            setAnswers((n) => n + 1);
            setVoiceEnded(true);
            setNotice("The voice call ended. Continue in writing, or finish if you have said enough.");
            setPhase("text");
          },
        });
        if (!mounted.current) {
          handle.stop();
          return;
        }
        voice.current = handle;
        cap.current = setTimeout(() => void finish(id), HARD_CAP_MS);
        setPhase("voice");
      } catch (e) {
        // 503 from /voice, a missing library, a refused microphone: all end in text.
        setNotice(
          e instanceof ApiError && (e.status === 503 || e.status === 404)
            ? "Voice is not available right now, so we will do this in writing."
            : e instanceof ApiError
              ? "Voice could not start, so we will do this in writing."
              : "Voice could not start (is the microphone allowed?). We will do this in writing.",
        );
        setPhase("text");
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not start the interview.");
    } finally {
      if (mounted.current) setBusy(false);
    }
  }

  function switchToText() {
    stopVoice();
    const lastAgent = [...captions].reverse().find((c) => c.who === "agent");
    if (lastAgent) setLines((l) => [...l, { who: "agent", text: lastAgent.text }]);
    setAnswers((n) => n + 1);
    setNotice("Switched to writing. Answer below whenever you like.");
    setPhase("text");
  }

  async function send() {
    const text = draft.trim();
    if (!text || !iid || busy) return;
    setBusy(true);
    setError(null);
    try {
      const r = await sendTurn(pid, iid, text);
      if (!mounted.current) return;
      setLines((l) => [...l, { who: "you", text }, { who: "agent", text: r.question }]);
      setDraft("");
      setAnswers((n) => n + 1);
      setCanEnd(r.can_end);
      if (r.ended) setEnded(true);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not send your answer. Try again.");
    } finally {
      if (mounted.current) setBusy(false);
    }
  }

  async function finish(id: string | null = iid) {
    if (!id || finishing.current) return;
    finishing.current = true;
    stopVoice();
    setPhase("finishing");
    setError(null);
    setFinishFailed(false);
    try {
      const c = await finishInterview(pid, id);
      if (!mounted.current) return;
      setCard(c);
      setPhase("review");
    } catch (e) {
      if (!mounted.current) return;
      // 503: the card writer failed and nothing was lost, so trying again is safe.
      setFinishFailed(true);
      setError(e instanceof ApiError && e.status === 503 ? "The card writer is busy. Nothing was lost: try again." : e instanceof Error ? e.message : "Could not write your card.");
    } finally {
      finishing.current = false;
    }
  }

  if (phase === "review" && card && iid) {
    return (
      <CardReview
        pid={pid}
        iid={iid}
        card={card}
        onSaved={(s) => {
          setCard(null);
          setShared(s);
          setPhase("saved");
        }}
      />
    );
  }

  if (phase === "saved" && shared) return <Saved pid={pid} shared={shared} />;

  if (phase === "finishing") {
    return (
      <div className="mx-auto max-w-lg space-y-6">
        <PageTitle title="Writing your card" />
        {error ? (
          <ErrorBox message={error} onRetry={finishFailed ? () => void finish() : undefined} />
        ) : (
          <p role="status" aria-live="polite" className="text-neutral-600">
            Your agent is drafting your card. You can review it before updating your profile.
          </p>
        )}
      </div>
    );
  }

  if (phase === "start") {
    return (
      <div className="mx-auto max-w-lg space-y-8">
        <PageTitle title="Tell your agent what matters">
          <p>Allow about five minutes. Tell your agent what matters, then choose which details can appear in conversations.</p>
        </PageTitle>
        {error && <ErrorBox message={error} />}
        <fieldset disabled={busy || !!iid}>
          <legend className="mb-2 text-[15px] font-medium">Interview language</legend>
          <div className="grid grid-cols-2 gap-1 rounded-xl bg-neutral-100 p-1">
            {(["es", "en"] as const).map((lang) => (
              <label key={lang} lang={lang} className="flex min-h-11 cursor-pointer items-center justify-center rounded-lg font-medium text-neutral-600 has-checked:bg-white has-checked:text-ink has-checked:ring-1 has-checked:ring-ink/15 has-focus-visible:outline-2 has-focus-visible:outline-cobalt">
                <input type="radio" name="language" className="sr-only" checked={language === lang} onChange={() => setLanguage(lang)} />
                {lang === "es" ? "Español" : "English"}
              </label>
            ))}
          </div>
        </fieldset>
        <div className="space-y-3">
          <Button onClick={() => void begin("text")} disabled={busy} className="w-full">
            Answer in writing
          </Button>
          <Button variant="secondary" onClick={() => void begin("voice")} disabled={busy} className="w-full">
            Talk to your agent
          </Button>
          {busy && <p role="status" className="text-center text-sm text-neutral-600">Starting interview…</p>}
        </div>
      </div>
    );
  }

  const last = lines[lines.length - 1];
  return (
    <div className="mx-auto max-w-lg space-y-6">
      <PageTitle title={phase === "voice" ? "Listening" : "Your interview"} />
      {notice && (
        <p role="status" className="rounded-lg border border-ink/15 bg-neutral-50 px-4 py-3 text-[15px]">
          {notice}
        </p>
      )}

      {phase === "voice" ? (
        <>
          <ul lang={language} aria-live="polite" aria-label="Captions" className="min-h-40 space-y-3">
            {captions.length === 0 && <li className="text-neutral-500">Say hello. Captions appear here.</li>}
            {captions.map((c) => (
              <li key={c.id} className={c.who === "you" ? "ml-8 text-neutral-600" : "mr-8"}>
                <span className="block text-xs font-medium uppercase tracking-wide text-neutral-500">{c.who === "you" ? "You" : "Agent"}</span>
                {c.text}
              </li>
            ))}
          </ul>
          <div className="space-y-3">
            <Button variant="secondary" onClick={switchToText} className="w-full">
              Switch to writing
            </Button>
            <Button variant="secondary" onClick={() => void finish()} className="w-full">
              Finish now
            </Button>
          </div>
        </>
      ) : (
        <>
          <ul lang={language} aria-live="polite" aria-label="Conversation" className="space-y-3">
            {lines.map((l, i) => (
              <li key={i} ref={i === lines.length - 1 ? lastQuestion : null} className={l.who === "you" ? "ml-8 break-words rounded-lg bg-neutral-100 px-4 py-3" : "mr-8 scroll-mt-20 break-words"}>
                <span className="block text-xs font-medium uppercase tracking-wide text-neutral-500">{l.who === "you" ? (language === "es" ? "Tú" : "You") : (language === "es" ? "Agente" : "Agent")}</span>
                {l.text}
              </li>
            ))}
          </ul>
          {error && <ErrorBox message={error} />}
          {reviewNow && (
            <Button ref={reviewButton} onClick={() => void finish()} disabled={busy} className="w-full">
              Done: review my card
            </Button>
          )}
          {!ended && (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                void send();
              }}
              className="space-y-3"
            >
              <label htmlFor="answer" className="sr-only">
                Your answer to: {last?.who === "agent" ? last.text : "the last question"}
              </label>
              <textarea
                id="answer"
                readOnly={busy}
                value={draft}
                onChange={(e) => setDraft(e.target.value)}
                rows={4}
                maxLength={4000}
                lang={language}
                placeholder={language === "es" ? "Tu respuesta" : "Your answer"}
                className="w-full rounded-lg border border-ink/20 px-3 py-2 text-[16px] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink"
              />
              <Button type="submit" disabled={busy || !draft.trim()} className="w-full">
                {busy ? "Sending…" : "Send"}
              </Button>
            </form>
          )}
          {!reviewNow && (canEnd || answers > 0) && (
            <Button variant={canEnd ? "primary" : "secondary"} onClick={() => void finish()} disabled={busy} className="w-full">
              {canEnd ? "Done: review my card" : "Finish early and review my card"}
            </Button>
          )}
        </>
      )}
    </div>
  );
}
