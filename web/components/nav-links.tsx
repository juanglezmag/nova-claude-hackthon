"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAwaitingCard } from "@/lib/agent-profile";
import { useMyProfileId } from "@/lib/my-profile";

export function NavLinks() {
  const myId = useMyProfileId();
  const awaiting = useAwaitingCard(myId);
  const path = usePathname();
  const links = myId
    ? [
        { href: "/", label: "Event" },
        ...(awaiting
          ? []
          : [
              { href: `/results/${myId}`, label: "Results" },
              { href: `/intros/${myId}`, label: "Requests" },
            ]),
        { href: "/me", label: "Profile" },
      ]
    : [
        { href: "/", label: "Event" },
        { href: "/join", label: "Join" },
      ];
  return (
    <div className="flex items-center gap-1 text-sm">
      {links.map((l) => {
        const active = l.href === "/" ? path === "/" : path.startsWith(l.href);
        return (
          <Link
            key={l.href}
            href={l.href}
            aria-current={active ? "page" : undefined}
            className={`inline-flex min-h-11 items-center rounded-md px-2.5 ${active ? "font-medium text-ink" : "text-neutral-500 hover:text-ink"}`}
          >
            {l.label}
          </Link>
        );
      })}
    </div>
  );
}
