"use client";

import { useEffect, useRef, useState } from "react";
import { addIntro, type AgentCard, type IntroResult } from "@/lib/api";
import { ErrorBox } from "@/components/states";
import { Button } from "@/components/ui";

const MAX_SECONDS = 60;
const MAX_BYTES = 50 * 1024 * 1024;

type Take = { blob: Blob; url: string; filename: string; kind: "audio" | "video"; seconds?: number };

function pickMime(): string {
  if (typeof MediaRecorder === "undefined") return "";
  return ["audio/webm;codecs=opus", "audio/mp4", "audio/webm"].find((m) => MediaRecorder.isTypeSupported(m)) ?? "";
}

function clock(s: number) {
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}

/**
 * Optional voice or video intro. Record a voice note in the browser, or upload an audio or video file;
 * the server transcribes it and rebuilds the agent card.
 */
export function IntroRecorder({ pid, onCard }: { pid: string; onCard: (card: AgentCard) => void }) {
  const [phase, setPhase] = useState<"idle" | "recording" | "ready" | "sending" | "done">("idle");
  const [seconds, setSeconds] = useState(0);
  const [take, setTake] = useState<Take | null>(null);
  const [result, setResult] = useState<IntroResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const rec = useRef<MediaRecorder | null>(null);
  const stream = useRef<MediaStream | null>(null);
  const tick = useRef<ReturnType<typeof setInterval> | null>(null);
  const file = useRef<HTMLInputElement>(null);

  // Release the microphone and the preview URL when leaving the page.
  useEffect(
    () => () => {
      if (tick.current) clearInterval(tick.current);
      stream.current?.getTracks().forEach((t) => t.stop());
    },
    [],
  );
  useEffect(() => () => void (take && URL.revokeObjectURL(take.url)), [take]);

  async function start() {
    setError(null);
    const mime = pickMime();
    if (!navigator.mediaDevices?.getUserMedia || !mime) {
      setError("This browser cannot record audio. Upload a file instead.");
      return;
    }
    try {
      stream.current = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch {
      setError("We could not use the microphone. Allow it in the browser, or upload a file instead.");
      return;
    }
    const chunks: Blob[] = [];
    const r = new MediaRecorder(stream.current, { mimeType: mime });
    r.ondataavailable = (e) => e.data.size && chunks.push(e.data);
    r.onstop = () => {
      stream.current?.getTracks().forEach((t) => t.stop());
      if (tick.current) clearInterval(tick.current);
      const blob = new Blob(chunks, { type: mime.split(";")[0] });
      const ext = mime.includes("mp4") ? "m4a" : "webm";
      setTake({ blob, url: URL.createObjectURL(blob), filename: `intro.${ext}`, kind: "audio" });
      setPhase("ready");
    };
    rec.current = r;
    r.start();
    setSeconds(0);
    setPhase("recording");
    let elapsed = 0;
    tick.current = setInterval(() => {
      elapsed += 1;
      setSeconds(elapsed);
      if (elapsed >= MAX_SECONDS && rec.current?.state === "recording") rec.current.stop();
    }, 1000);
  }

  function stop() {
    if (rec.current?.state === "recording") rec.current.stop();
  }

  function pickFile(f: File | undefined) {
    setError(null);
    if (!f) return;
    const kind = f.type.startsWith("video/") ? "video" : f.type.startsWith("audio/") ? "audio" : null;
    if (!kind) return setError("Choose an audio or video file.");
    if (f.size > MAX_BYTES) return setError("The file is larger than 50 MB.");
    setTake({ blob: f, url: URL.createObjectURL(f), filename: f.name, kind });
    setPhase("ready");
  }

  async function send() {
    if (!take) return;
    setPhase("sending");
    setError(null);
    try {
      const res = await addIntro(pid, take.blob, take.filename);
      setResult(res.intro);
      onCard(res.card);
      setPhase("done");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not send your intro.");
      setPhase("ready");
    }
  }

  function reset() {
    setTake(null);
    setResult(null);
    setError(null);
    setPhase("idle");
  }

  return (
    <section aria-labelledby="intro-title" className="space-y-4 rounded-2xl border border-ink/15 p-5">
      <div className="flex items-baseline justify-between gap-3">
        <h2 id="intro-title" className="font-display text-lg font-bold">
          Add a voice or video intro
        </h2>
        <span className="text-sm text-neutral-500">Optional</span>
      </div>
      <p className="text-[15px] text-neutral-600">
        A minute about you, in your own words. Your agent picks up how you talk, not only what your CV says.
      </p>

      {phase === "idle" && (
        <div className="flex flex-wrap gap-3">
          <Button onClick={start}>
            <span aria-hidden className="h-2.5 w-2.5 rounded-full bg-red-500" />
            Record voice
          </Button>
          <Button variant="secondary" aria-label="Upload an audio or video intro" onClick={() => file.current?.click()}>
            Upload audio or video
          </Button>
          <input
            id="intro-file"
            ref={file}
            type="file"
            accept="audio/*,video/*"
            className="sr-only"
            tabIndex={-1}
            aria-hidden
            onChange={(e) => pickFile(e.target.files?.[0])}
          />
        </div>
      )}

      {phase === "recording" && (
        <div className="flex flex-wrap items-center gap-4">
          <span className="flex items-center gap-2 font-display text-2xl font-bold tabular-nums" aria-live="polite">
            <span aria-hidden className="h-3 w-3 animate-pulse rounded-full bg-red-500" />
            {clock(seconds)}
          </span>
          <span className="text-sm text-neutral-500">up to {clock(MAX_SECONDS)}</span>
          <Button onClick={stop} className="ml-auto">
            Stop
          </Button>
        </div>
      )}

      {(phase === "ready" || phase === "sending") && take && (
        <div className="space-y-3">
          {take.kind === "video" ? (
            <video src={take.url} controls playsInline className="max-h-64 w-full rounded-lg bg-ink" />
          ) : (
            <audio src={take.url} controls className="w-full" />
          )}
          <div className="flex flex-wrap gap-3">
            <Button onClick={send} disabled={phase === "sending"}>
              {phase === "sending" ? "Sending…" : "Use this intro"}
            </Button>
            <Button variant="secondary" onClick={reset} disabled={phase === "sending"}>
              Start over
            </Button>
          </div>
        </div>
      )}

      {phase === "done" && result && (
        <div className="space-y-3">
          <p className="flex items-center gap-2 font-medium">
            <span aria-hidden className="inline-flex h-5 w-5 items-center justify-center rounded-full bg-mint text-xs">✓</span>
            Your agent has your intro
          </p>
          {result.transcript ? (
            <blockquote className="border-l-2 border-ink/20 pl-4 text-[15px] leading-relaxed text-neutral-700">{result.transcript}</blockquote>
          ) : (
            <p className="text-[15px] text-neutral-500">The transcript will show here once transcription is switched on for this event.</p>
          )}
          {result.style && (
            <p className="text-[15px]">
              <span className="text-neutral-500">How you talk: </span>
              {result.style}
            </p>
          )}
          <button onClick={reset} className="min-h-11 text-[15px] text-neutral-500 underline underline-offset-4 hover:text-ink">
            Record another
          </button>
        </div>
      )}

      {error && <ErrorBox message={error} />}
    </section>
  );
}
