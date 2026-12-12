import type { Metadata } from "next";

// Organiser pages: not indexed, and no Referer sent to anything they link to.
export const metadata: Metadata = {
  title: "Organiser view",
  robots: { index: false, follow: false },
  referrer: "no-referrer",
};

export default function Layout({ children }: LayoutProps<"/admin">) {
  return children;
}
