"use client";

import { useCallback, useEffect, useState } from "react";
import { getAttendees, type Attendee } from "@/lib/api";

/** Attendees by id, for showing names next to ids. Call `refresh` when new people may have been added. */
export function useAttendees() {
  const [byId, setById] = useState<Record<string, Attendee>>({});
  const [version, setVersion] = useState(0);
  const refresh = useCallback(() => setVersion((n) => n + 1), []);

  useEffect(() => {
    let live = true;
    getAttendees().then(
      (list) => live && setById(Object.fromEntries(list.map((a) => [a.id, a]))),
      () => {
        // Names are a nicety; ids are shown if this fails.
      },
    );
    return () => {
      live = false;
    };
  }, [version]);

  return { byId, refresh };
}

export function nameOf(byId: Record<string, Attendee>, id: string): string {
  return byId[id]?.name || id;
}
