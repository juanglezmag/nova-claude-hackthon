"use client";

import { useCallback, useEffect, useState } from "react";
import { getAttendees, getEventAttendees, getProfileStatus, type Attendee } from "@/lib/api";

/** Attendees by id, for showing names next to ids. Call `refresh` when new people may have been added. */
export function useAttendees(pid?: string) {
  const [byId, setById] = useState<Record<string, Attendee>>({});
  const [version, setVersion] = useState(0);
  const refresh = useCallback(() => setVersion((n) => n + 1), []);

  useEffect(() => {
    let live = true;
    async function load() {
      const slug = pid ? (await getProfileStatus(pid)).event : undefined;
      return slug ? getEventAttendees(slug) : getAttendees();
    }
    load().then(
      (list) => live && setById(Object.fromEntries(list.map((a) => [a.id, a]))),
      () => {
        // Names are a nicety; ids are shown if this fails.
      },
    );
    return () => {
      live = false;
    };
  }, [version, pid]);

  return { byId, refresh };
}

export function nameOf(byId: Record<string, Attendee>, id: string): string {
  return byId[id]?.name || id;
}
