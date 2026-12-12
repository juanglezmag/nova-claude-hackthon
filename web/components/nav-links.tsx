"use client";

import Link from "next/link";
import { useMyProfileId } from "@/lib/my-profile";

const link = "text-zinc-600 hover:text-zinc-900";

export function NavLinks() {
  const myId = useMyProfileId();
  return (
    <div className="flex gap-4 text-sm">
      <Link href="/" className={link}>
        Event
      </Link>
      {myId ? (
        <>
          <Link href={`/results/${myId}`} className={link}>
            Results
          </Link>
          <Link href={`/intros/${myId}`} className={link}>
            Requests
          </Link>
        </>
      ) : (
        <Link href="/join" className={link}>
          Join
        </Link>
      )}
    </div>
  );
}
