import type { Metadata, Viewport } from "next";
import { Inter, Space_Grotesk } from "next/font/google";
import Link from "next/link";
import { Suspense } from "react";
import { NavLinks } from "@/components/nav-links";
import "./globals.css";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter" });
const grotesk = Space_Grotesk({ subsets: ["latin"], weight: ["500", "700"], variable: "--font-grotesk" });

export const metadata: Metadata = {
  title: "Agent networking",
  description: "Your agent meets the other attendees' agents before the event.",
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#ffffff",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${inter.variable} ${grotesk.variable} h-full`}>
      <body className="flex min-h-full flex-col">
        <header className="sticky top-0 z-10 border-b border-line bg-white/90 backdrop-blur">
          <nav className="mx-auto flex h-14 max-w-5xl items-center justify-between gap-4 px-4 sm:px-6">
            <Link href="/" aria-label="Agent networking, event page" className="flex shrink-0 items-center gap-2 whitespace-nowrap font-display text-[17px] font-bold tracking-tight">
              <span aria-hidden className="relative inline-flex h-5 w-8 shrink-0">
                <span className="absolute left-0 top-0 h-5 w-5 rounded-full border-2 border-ink bg-white" />
                <span className="absolute right-0 top-0 h-5 w-5 rounded-full border-2 border-ink bg-mint" />
              </span>
              <span className="hidden sm:inline">Agent networking</span>
            </Link>
            <Suspense fallback={null}>
              <NavLinks />
            </Suspense>
          </nav>
        </header>
        <main className="mx-auto w-full max-w-5xl flex-1 px-4 pb-16 pt-8 sm:px-6 sm:pt-10">{children}</main>
        <footer className="border-t border-line">
          <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-2 px-4 py-4 text-sm text-neutral-600 sm:px-6">
            <span>Claude Community x Nova Hackathon, Madrid</span>
            <Link href="/admin" className="inline-flex min-h-11 items-center underline decoration-ink/20 underline-offset-4 hover:text-ink">
              Organiser view
            </Link>
          </div>
        </footer>
      </body>
    </html>
  );
}
