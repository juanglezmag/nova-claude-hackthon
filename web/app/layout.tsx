import type { Metadata, Viewport } from "next";
import { Geist } from "next/font/google";
import Link from "next/link";
import { Suspense } from "react";
import { Logo } from "@/components/logo";
import { NavLinks } from "@/components/nav-links";
import "./globals.css";

const geist = Geist({ subsets: ["latin"], variable: "--font-geist" });

export const metadata: Metadata = {
  title: "Beforehand",
  description: "Agents meet before you do. Your agent talks to every stand before the fair; a double yes gets you a reserved time and a brief.",
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#ffffff",
  viewportFit: "cover",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${geist.variable} h-full`}>
      <body className="flex min-h-full flex-col">
        <header className="sticky top-0 z-10 border-b border-line bg-white pt-[env(safe-area-inset-top)]">
          <nav aria-label="Main" className="mx-auto flex h-14 max-w-6xl items-center justify-between gap-2 pl-[max(1rem,env(safe-area-inset-left))] pr-[max(1rem,env(safe-area-inset-right))] sm:gap-4 sm:px-6 lg:px-10">
            <Link href="/" aria-label="Beforehand, event page" className="-ml-1 flex min-h-11 shrink-0 items-center gap-2.5 whitespace-nowrap rounded-md px-1 text-[17px] font-semibold tracking-tight">
              <Logo className="h-8 w-auto" />
              <span className="hidden sm:inline">Beforehand</span>
            </Link>
            <Suspense fallback={null}>
              <NavLinks />
            </Suspense>
          </nav>
        </header>
        <main className="mx-auto w-full max-w-6xl flex-1 px-4 pb-20 pt-8 sm:px-6 lg:px-10 sm:pt-10">{children}</main>
        <footer className="border-t border-line pb-[env(safe-area-inset-bottom)]">
          <div className="mx-auto flex w-full max-w-6xl items-center justify-between gap-4 px-4 text-sm text-neutral-500 sm:px-6 lg:px-10">
            <span>Beforehand</span>
            <span className="flex items-center gap-5">
              <Link href="/terms" className="inline-flex min-h-11 items-center underline-offset-4 hover:text-ink hover:underline">
                Terms
              </Link>
              <Link href="/admin" className="inline-flex min-h-11 items-center underline-offset-4 hover:text-ink hover:underline">
                For organisers
              </Link>
            </span>
          </div>
        </footer>
      </body>
    </html>
  );
}
