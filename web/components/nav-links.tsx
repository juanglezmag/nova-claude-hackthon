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
  const links: { href: string; label: string; wide?: boolean; icon?: "beer" | "person" | "stand" }[] = myId
    ? [
        { href: "/", label: "Event", wide: true }, // the logo already goes home: hidden on phones to fit five tabs
        ...(awaiting
          ? []
          : [
              { href: `/results/${myId}`, label: "Results" },
              { href: `/intros/${myId}`, label: "Requests" },
              { href: `/meetings/${myId}`, label: "Meetings" },
              { href: `/beer/${myId}`, label: "Afterwork", icon: "beer" as const }, // #337: the icon alone, everywhere (Juan): the name is the page title
            ]),
        { href: "/me", label: "Profile", icon: "person" as const }, // an icon on phones too: measured to fit 375 and 393 px
      ]
    : [
        { href: "/", label: "Event" },
        { href: "/join", label: "Join" },
      ];
  if (recruiter) links.push({ href: "/recruiter", label: "Your stand", icon: "stand" }); // an icon on phones, to fit
  return (
    <div className="-mr-2 flex h-full min-w-0 items-stretch gap-0 overflow-x-auto text-[14px] [scrollbar-width:none] sm:mr-0 sm:gap-2 sm:text-[15px]">
      {links.map((l) => {
        const active = l.href === "/" ? path === "/" : path === l.href || path.startsWith(`${l.href}/`);
        return (
          <Link
            key={l.href}
            href={l.href}
            aria-current={active ? "page" : undefined}
            title={"icon" in l && l.icon === "beer" ? l.label : undefined}
            className={`${"wide" in l && l.wide ? "hidden sm:inline-flex" : "inline-flex"} relative min-w-11 shrink-0 items-center justify-center px-1.5 transition-colors duration-150 after:absolute after:inset-x-1.5 after:-bottom-px after:h-0.5 after:bg-ink after:transition-opacity after:duration-150 sm:px-2.5 sm:after:inset-x-2.5 ${active ? "font-medium text-ink after:opacity-100" : "text-neutral-600 after:opacity-0 hover:text-ink"}`}
          >
            {"icon" in l && l.icon ? (
              <>
                {l.icon === "beer" ? <BeerIcon className="h-5 w-5" /> : l.icon === "stand" ? <StandIcon className="h-5 w-5 shrink-0 sm:hidden" /> : <PersonIcon className="h-5 w-5 shrink-0 sm:hidden" />}
                <span className={l.icon === "beer" ? "sr-only" : "sr-only sm:not-sr-only"}>{l.label}</span>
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

/** Profile on phones: a head and shoulders, the same weight as the beer icon. */
function PersonIcon({ className = "" }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden className={className}>
      <circle cx="12" cy="8" r="3.6" />
      <path d="M4.5 20c1.2-3.6 4.1-5.4 7.5-5.4s6.3 1.8 7.5 5.4" />
    </svg>
  );
}

/** Your stand on phones: a small booth with an awning. */
function StandIcon({ className = "" }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden className={className}>
      <path d="M4 9.5 5.5 4h13L20 9.5" />
      <path d="M4 9.5c0 1.4 1.1 2.5 2.7 2.5S9.3 10.9 9.3 9.5c0 1.4 1.2 2.5 2.7 2.5s2.7-1.1 2.7-2.5c0 1.4 1.1 2.5 2.6 2.5S20 10.9 20 9.5" />
      <path d="M5.5 12v8h13v-8" />
    </svg>
  );
}
