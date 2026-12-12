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
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${geist.variable} h-full`}>
      <body className="flex min-h-full flex-col">
        <header className="sticky top-0 z-10 border-b border-line bg-white/85 backdrop-blur-md">
          <nav className="mx-auto flex h-14 max-w-5xl items-center justify-between gap-4 px-4 sm:px-6">
            <Link href="/" aria-label="Beforehand, event page" className="flex shrink-0 items-center gap-2.5 whitespace-nowrap text-[17px] font-semibold tracking-tight">
              <Logo className="h-7 w-auto" />
              <span className="hidden sm:inline">Beforehand</span>
            </Link>
            <Suspense fallback={null}>
              <NavLinks />
            </Suspense>
          </nav>
        </header>
        <main className="mx-auto w-full max-w-5xl flex-1 px-4 pb-16 pt-8 sm:px-6 sm:pt-10">{children}</main>
        <footer className="mx-auto w-full max-w-5xl px-4 pb-8 text-sm text-neutral-500 sm:px-6">
          <Link href="/admin" className="underline-offset-4 hover:underline">
            For organisers
          </Link>
        </footer>
      </body>
    </html>
  );
}
