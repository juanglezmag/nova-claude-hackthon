"use client";

import { useEffect, useRef, useState } from "react";
import { addIntro, ApiError, type AgentCard, type IntroResult } from "@/lib/api";
import { ErrorBox } from "@/components/states";
import { Button } from "@/components/ui";

const MAX_SECONDS = 60;
const MAX_BYTES = 50 * 1024 * 1024;
const MEDIA_EXT = /\.(mp3|m4a|aac|wav|ogg|oga|opus|webm|weba|flac|mp4|m4v|mov|mkv)$/i;

type Phase = "idle" | "requesting" | "recording" | "ready" | "sending" | "done";
type Take = { blob: Blob; url: string; filename: string; kind: "audio" | "video" };

function pickMime(): string {
  if (typeof MediaRecorder === "undefined") return "";
  return ["audio/webm;codecs=opus", "audio/mp4", "audio/webm"].find((m) => MediaRecorder.isTypeSupported(m)) ?? "";
}

function clock(s: number) {
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}

function stopTracks(s: MediaStream | null) {
  s?.getTracks().forEach((t) => t.stop());
}

/**
 * Optional voice or video intro. Record a voice note in the browser, or upload an audio or video file;
 * the server transcribes it and rebuilds the agent card. `onBusy` is true while recording or sending.
 */
export function IntroRecorder({
  pid,
  onCard,
  onBusy,
}: {
  pid: string;
  onCard: (card: AgentCard) => void;
  onBusy?: (busy: boolean) => void;
}) {
  const [phase, setPhaseState] = useState<Phase>("idle");
  const [seconds, setSeconds] = useState(0);
  const [take, setTake] = useState<Take | null>(null);
  const [result, setResult] = useState<IntroResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [announce, setAnnounce] = useState("");
  const mounted = useRef(true);
  const rec = useRef<MediaRecorder | null>(null);
  const stream = useRef<MediaStream | null>(null);
  const tick = useRef<ReturnType<typeof setInterval> | null>(null);
  const file = useRef<HTMLInputElement>(null);
  const stopBtn = useRef<HTMLButtonElement>(null);
  const useBtn = useRef<HTMLButtonElement>(null);
  const doneRef = useRef<HTMLParagraphElement>(null);
  const recordBtn = useRef<HTMLButtonElement>(null);

  function setPhase(p: Phase) {
    setPhaseState(p);
    onBusy?.(p === "requesting" || p === "recording" || p === "sending");
  }

  // Keep focus on the control that replaced the one just pressed (not on first render).
  const firstRender = useRef(true);
  useEffect(() => {
    if (firstRender.current) {
      firstRender.current = false;
      return;
    }
    const target = { idle: recordBtn, requesting: null, recording: stopBtn, ready: useBtn, sending: null, done: doneRef }[phase];
    target?.current?.focus();
  }, [phase]);

  // Leaving the page releases the microphone and the timer, and drops any late recording.
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
      if (tick.current) clearInterval(tick.current);
      if (rec.current?.state === "recording") rec.current.stop();
      stopTracks(stream.current);
    };
  }, []);
  useEffect(() => () => void (take && URL.revokeObjectURL(take.url)), [take]);

  async function start() {
    if (phase !== "idle") return;
    setError(null);
    if (typeof window !== "undefined" && !window.isSecureContext) {
      setError("Recording needs a secure (https) page. Upload a file instead.");
      return;
    }
    const mime = pickMime();
    if (!navigator.mediaDevices?.getUserMedia || !mime) {
      setError("This browser cannot record audio. Upload a file instead.");
      return;
    }
    setPhase("requesting");
    let local: MediaStream;
    try {
      local = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch {
      if (!mounted.current) return;
      setPhase("idle");
      setError("We could not use the microphone. Allow it in the browser, or upload a file instead.");
      return;
    }
    if (!mounted.current) return stopTracks(local);
    stream.current = local;

    try {
      const chunks: Blob[] = [];
      const r = new MediaRecorder(local, { mimeType: mime });
      r.ondataavailable = (e) => {
        if (e.data.size) chunks.push(e.data);
      };
      r.onstop = () => {
        stopTracks(local);
        if (tick.current) clearInterval(tick.current);
        if (!mounted.current) return;
        const blob = new Blob(chunks, { type: mime.split(";")[0] });
        const ext = mime.includes("mp4") ? "m4a" : "webm";
        setTake({ blob, url: URL.createObjectURL(blob), filename: `intro.${ext}`, kind: "audio" });
        setAnnounce("Recording stopped. Listen to it, then use it or start over.");
        setPhase("ready");
      };
      r.onerror = () => {
        stopTracks(local);
        if (tick.current) clearInterval(tick.current);
        if (!mounted.current) return;
        setError("The recording failed. Try again, or upload a file instead.");
        setPhase("idle");
      };
      rec.current = r;
      r.start();
    } catch {
      stopTracks(local);
      setPhase("idle");
      setError("This browser cannot record audio. Upload a file instead.");
      return;
    }

    // Measured against the clock, so a throttled background tab still stops at the limit.
    const began = Date.now();
    setSeconds(0);
    setAnnounce("Recording. Press Stop when you are done.");
    setPhase("recording");
    tick.current = setInterval(() => {
      const elapsed = Math.floor((Date.now() - began) / 1000);
      setSeconds(Math.min(elapsed, MAX_SECONDS));
      if (elapsed >= MAX_SECONDS && rec.current?.state === "recording") rec.current.stop();
    }, 250);
  }

  function stop() {
    if (rec.current?.state === "recording") rec.current.stop();
  }

  function pickFile(f: File | undefined) {
    setError(null);
    if (!f) return;
    const isVideo = f.type.startsWith("video/") || (!f.type && /\.(mp4|m4v|mov|mkv)$/i.test(f.name));
    const isAudio = f.type.startsWith("audio/") || (!f.type && MEDIA_EXT.test(f.name) && !isVideo);
    if (!isVideo && !isAudio) return setError("Choose an audio or video file.");
    if (f.size > MAX_BYTES) return setError("The file is larger than 50 MB.");
    setTake({ blob: f, url: URL.createObjectURL(f), filename: f.name, kind: isVideo ? "video" : "audio" });
    setPhase("ready");
  }

  async function send() {
    if (!take || phase === "sending") return;
    setPhase("sending");
    setError(null);
    try {
      const res = await addIntro(pid, take.blob, take.filename);
      if (!mounted.current) return;
      setResult(res.intro);
      onCard(res.card);
      setAnnounce("Your agent has your intro. Its card is updated.");
      setPhase("done");
    } catch (e) {
      if (!mounted.current) return;
      if (e instanceof ApiError && e.status === 404) setError("This profile is no longer on the server. Join again to add an intro.");
      else setError(e instanceof Error ? e.message : "Could not send your intro.");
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
      <p role="status" className="sr-only">
        {announce}
      </p>
      <div className="flex items-baseline justify-between gap-3">
        <h2 id="intro-title" className="font-display text-lg font-semibold">
          Add a voice or video intro
        </h2>
        <span className="text-sm text-neutral-500">Optional</span>
      </div>
      <p className="text-[15px] text-neutral-600">
        A minute about you, in your own words. Your agent picks up how you talk, not only what your CV says.
      </p>

      {(phase === "idle" || phase === "requesting") && (
        <div className="flex flex-wrap gap-3">
          <Button ref={recordBtn} onClick={start} disabled={phase === "requesting"}>
            <span aria-hidden className="h-2.5 w-2.5 rounded-full bg-red-500" />
            {phase === "requesting" ? "Waiting for the microphone…" : "Record voice"}
          </Button>
          <Button variant="secondary" onClick={() => file.current?.click()} disabled={phase === "requesting"}>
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
            onChange={(e) => {
              pickFile(e.target.files?.[0]);
              e.target.value = "";
            }}
          />
        </div>
      )}

      {phase === "recording" && (
        <div className="flex flex-wrap items-center gap-4">
          <span role="timer" aria-label={`Recording, ${clock(seconds)} of ${clock(MAX_SECONDS)}`} className="flex items-center gap-2 font-display text-2xl font-semibold tabular-nums">
            <span aria-hidden className="h-3 w-3 animate-pulse rounded-full bg-red-500" />
            {clock(seconds)}
          </span>
          <span className="text-sm text-neutral-500">up to {clock(MAX_SECONDS)}</span>
          <Button ref={stopBtn} onClick={stop} className="ml-auto">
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
            <Button ref={useBtn} onClick={send} disabled={phase === "sending"}>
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
          <p ref={doneRef} tabIndex={-1} className="flex items-center gap-2 font-medium outline-hidden">
            <span aria-hidden className="inline-flex h-5 w-5 items-center justify-center rounded-full bg-cobalt text-xs text-white">
              ✓
            </span>
            Your agent has your intro
          </p>
          {result.transcript ? (
            <blockquote className="border-l-2 border-ink/20 pl-4 text-[15px] leading-relaxed break-words text-neutral-700">{result.transcript}</blockquote>
          ) : (
            <p className="text-[15px] text-neutral-600">The transcript will show here once transcription is switched on for this event.</p>
          )}
          {result.style && (
            <p className="text-[15px]">
              <span className="text-neutral-600">How you talk: </span>
              {result.style}
            </p>
          )}
          <button onClick={reset} className="min-h-11 text-[15px] text-neutral-600 underline underline-offset-4 hover:text-ink">
            Record another
          </button>
        </div>
      )}

      {error && <ErrorBox message={error} />}
    </section>
  );
}
