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
        { href: "/", label: "Event", wide: true }, // the logo already goes home: hidden on phones to fit five tabs
        ...(awaiting
          ? []
          : [
              { href: `/results/${myId}`, label: "Results" },
              { href: `/intros/${myId}`, label: "Requests" },
              { href: `/meetings/${myId}`, label: "Meetings" },
            ]),
        { href: "/me", label: "Profile" },
      ]
    : [
        { href: "/", label: "Event" },
        { href: "/join", label: "Join" },
      ];
  return (
    <div className="-mr-2 flex min-w-0 items-center gap-0.5 overflow-x-auto text-sm [scrollbar-width:none] sm:mr-0 sm:gap-1">
      {links.map((l) => {
        const active = l.href === "/" ? path === "/" : path === l.href || path.startsWith(`${l.href}/`);
        return (
          <Link
            key={l.href}
            href={l.href}
            aria-current={active ? "page" : undefined}
            className={`${"wide" in l && l.wide ? "hidden sm:inline-flex" : "inline-flex"} min-h-11 shrink-0 items-center rounded-md px-2 sm:px-2.5 ${active ? "font-medium text-ink" : "text-neutral-500 hover:text-ink"}`}
          >
            {l.label}
          </Link>
        );
      })}
    </div>
  );
}
