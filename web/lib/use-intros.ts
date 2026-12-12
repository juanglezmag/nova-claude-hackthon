"use client";

import { useCallback, useEffect, useState } from "react";
import { getIntros, type Intro } from "@/lib/api";

const POLL_MS = 5000;

/** Intro requests for a profile, refreshed every few seconds so the other phone's answer shows up. */
export function useIntros(pid: string) {
  const [intros, setIntros] = useState<Intro[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tick, setTick] = useState(0);
  const refresh = useCallback(() => setTick((n) => n + 1), []);

  useEffect(() => {
    let live = true;
    const load = () =>
      getIntros(pid).then(
        (list) => {
          if (!live) return;
          setIntros(list);
          setError(null);
        },
        (e) => live && setError(e instanceof Error ? e.message : "Could not load requests."),
      );
    load();
    const id = setInterval(load, POLL_MS);
    return () => {
      live = false;
      clearInterval(id);
    };
  }, [pid, tick]);

  return { intros, error, refresh };
}
