"use client";

import { useCallback, useEffect, useState } from "react";

/** Loads data with `fn` (keep it stable with useCallback). State only changes when the promise settles. */
export function useLoad<T>(fn: () => Promise<T>, fallbackError: string) {
  const [attempt, setAttempt] = useState(0);
  const [res, setRes] = useState<{ fn: () => Promise<T>; attempt: number; data?: T; error?: string } | null>(null);

  useEffect(() => {
    let live = true;
    fn().then(
      (data) => live && setRes({ fn, attempt, data }),
      (e) => live && setRes({ fn, attempt, error: e instanceof Error ? e.message : fallbackError }),
    );
    return () => {
      live = false;
    };
  }, [fn, attempt, fallbackError]);

  const current = res && res.fn === fn && res.attempt === attempt ? res : null;
  // While reloading the same source, keep showing the last data instead of blanking the page.
  const stale = !current && res && res.fn === fn ? res.data : undefined;
  const retry = useCallback(() => setAttempt((n) => n + 1), []);
  return { data: current?.data ?? stale, error: current?.error, loading: !current, retry };
}
