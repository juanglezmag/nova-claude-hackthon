"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAwaitingCard } from "@/lib/agent-profile";
import { useMyProfileId } from "@/lib/my-profile";
import { useRecruiterSession } from "@/lib/recruiter";
import { BeerIcon } from "@/components/beer-icons";

export function NavLinks() {
  const myId = useMyProfileId();
  const awaiting = useAwaitingCard(myId);
  const recruiter = useRecruiterSession();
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
              { href: `/beer/${myId}`, label: "Beer", icon: true }, // #337: the icon alone on phones, to fit the row
            ]),
        { href: "/me", label: "Profile" },
      ]
    : [
        { href: "/", label: "Event" },
        { href: "/join", label: "Join" },
      ];
  if (recruiter) links.push({ href: "/recruiter", label: "Your stand" });
  return (
    <div className="-mr-2 flex h-full min-w-0 items-stretch gap-0.5 overflow-x-auto text-[15px] [scrollbar-width:none] sm:mr-0 sm:gap-2">
      {links.map((l) => {
        const active = l.href === "/" ? path === "/" : path === l.href || path.startsWith(`${l.href}/`);
        return (
          <Link
            key={l.href}
            href={l.href}
            aria-current={active ? "page" : undefined}
            className={`${"wide" in l && l.wide ? "hidden sm:inline-flex" : "inline-flex"} relative min-w-11 shrink-0 items-center justify-center px-2 transition-colors duration-150 after:absolute after:inset-x-2 after:-bottom-px after:h-0.5 after:bg-ink after:transition-opacity after:duration-150 sm:px-2.5 sm:after:inset-x-2.5 ${active ? "font-medium text-ink after:opacity-100" : "text-neutral-500 after:opacity-0 hover:text-ink"}`}
          >
            {"icon" in l && l.icon ? (
              <>
                <BeerIcon className="h-5 w-5" />
                <span className="sr-only sm:not-sr-only sm:ml-1.5">{l.label}</span>
              </>
            ) : (
              l.label
            )}
          </Link>
        );
      })}
    </div>
  );
}
