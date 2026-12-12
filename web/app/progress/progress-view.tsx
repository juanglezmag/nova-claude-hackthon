"use client";

import { useEffect, useState, useSyncExternalStore } from "react";
import { ApiError, getProgress, setProgressNotify, type Progress, type ProgressStateName } from "@/lib/api";
import { Chip, ErrorBox, Loading } from "@/components/states";
import { PageTitle } from "@/components/ui";

const POLL_MS = 3000;

// The four states, in order, with the words shown before the API has reached them.
const STEPS: { state: ProgressStateName; pending: string }[] = [
  { state: "profile_received", pending: "Perfil recibido" },
  { state: "searching", pending: "Buscando coincidencias" },
  { state: "suggestions_ready", pending: "Sugerencias" },
  { state: "brief_sent", pending: "Brief" },
];

function subscribeHash(l: () => void) {
  window.addEventListener("hashchange", l);
  return () => window.removeEventListener("hashchange", l);
}

/** The connector token from /progress#<token> ("" when there is none; null on the server). */
function readToken(): string {
  try {
    return decodeURIComponent(window.location.hash.replace(/^#/, "")).trim();
  } catch {
    return "";
  }
}

function time(at: string | null): string {
  if (!at) return "";
  const d = new Date(at);
  return Number.isNaN(d.getTime()) ? "" : d.toLocaleTimeString("es-ES", { hour: "2-digit", minute: "2-digit" });
}

export function ProgressView() {
  const token = useSyncExternalStore(subscribeHash, readToken, () => null);
  if (token === null) return <Loading rows={4} />;
  if (!token)
    return (
      <div className="max-w-xl space-y-6">
        <PageTitle title="Tu progreso" />
        <ErrorBox message="Este enlace no está completo. Abre el enlace «Ver progreso» tal cual te llegó." />
      </div>
    );
  return <Following key={token} token={token} />;
}

function Following({ token }: { token: string }) {
  const [progress, setProgress] = useState<Progress | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [switchError, setSwitchError] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    let timer: ReturnType<typeof setTimeout> | undefined;
    async function tick() {
      try {
        const p = await getProgress(token);
        if (!live) return;
        setProgress(p);
        setError(null);
        if (p.done) return;
      } catch (e) {
        if (!live) return;
        if (e instanceof ApiError && e.status === 404) {
          setError("Este enlace no es válido o el perfil se ha borrado.");
          return;
        }
        setError("No llegamos al servidor. Reintentando…");
      }
      if (live) timer = setTimeout(tick, POLL_MS);
    }
    tick();
    return () => {
      live = false;
      clearTimeout(timer);
    };
  }, [token]);

  async function toggle() {
    if (!progress) return;
    setSaving(true);
    setSwitchError(null);
    try {
      const notify = await setProgressNotify(token, !progress.notify);
      setProgress({ ...progress, notify });
    } catch (e) {
      setSwitchError(e instanceof ApiError && e.status === 409 ? "Podrás cambiarlo cuando llegue tu perfil." : "No se ha podido guardar. Prueba otra vez.");
    } finally {
      setSaving(false);
    }
  }

  if (!progress) return error ? <ErrorBox message={error} /> : <Loading rows={4} />;

  const reached = new Map(progress.states.map((s) => [s.state, s]));
  const waiting = progress.status === "waiting_profile";

  return (
    <div className="max-w-xl space-y-8">
      <PageTitle title="Tu progreso">
        <p>Lo que ha hecho tu agente, paso a paso. Solo lectura: aquí no hay conversaciones ni datos de otras personas.</p>
      </PageTitle>

      {error && <ErrorBox message={error} />}
      {waiting && <p className="text-[15px] text-neutral-600">Esperando a que tu asistente envíe tu perfil.</p>}
      {progress.status === "failed" && <ErrorBox message="Tu agente no ha podido terminar. Prueba a enviar tu perfil otra vez en unos minutos." />}

      <ol aria-label="Estados" className="space-y-0 border-t border-ink" data-testid="progress-states">
        {STEPS.map(({ state, pending }) => {
          const s = reached.get(state);
          return (
            <li key={state} data-state={state} data-reached={s ? "yes" : "no"} className="flex items-center gap-3 border-b border-line py-3.5">
              <span aria-hidden className={`h-3.5 w-3.5 shrink-0 rounded-full border-2 border-ink ${s ? "bg-mint" : "bg-white"}`} />
              <span className={`min-w-0 flex-1 text-[17px] leading-snug ${s ? "font-medium" : "text-neutral-400"}`}>
                {s ? s.label : pending}
                {!s && <span className="sr-only"> (pendiente)</span>}
              </span>
              {s?.simulated && <Chip tone="muted">datos simulados</Chip>}
              {s && <time dateTime={s.at ?? undefined} className="shrink-0 text-[15px] tabular-nums text-neutral-500">{time(s.at)}</time>}
            </li>
          );
        })}
      </ol>

      <section aria-labelledby="notify-h" className="space-y-2 rounded-xl border border-ink p-4">
        <div className="flex items-center justify-between gap-4">
          <h2 id="notify-h" className="font-display text-lg font-bold">
            Avisos de tu asistente
          </h2>
          <button
            type="button"
            role="switch"
            aria-checked={progress.notify}
            aria-labelledby="notify-h"
            onClick={toggle}
            disabled={saving || waiting}
            data-testid="notify-switch"
            className={`relative inline-flex h-8 w-14 shrink-0 items-center rounded-full border-2 border-ink transition-colors duration-150 disabled:opacity-45 ${progress.notify ? "bg-cobalt" : "bg-white"}`}
          >
            <span
              aria-hidden
              className={`inline-block h-5 w-5 rounded-full border-2 border-ink bg-white transition-transform duration-150 ${progress.notify ? "translate-x-7" : "translate-x-1"}`}
            />
          </button>
        </div>
        <p className="text-[15px] text-neutral-600" aria-live="polite">
          {progress.notify ? "Activados: tu asistente puede avisarte de estos pasos." : "Parados: tu asistente ve los pasos, pero sabe que no debe avisarte."}
        </p>
        {switchError && <p className="text-[15px] text-[#b42318]">{switchError}</p>}
      </section>
    </div>
  );
}
