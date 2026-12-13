import type { Metadata } from "next";
import { CompareView } from "@/components/styles/compare-view";

export const metadata: Metadata = { title: "Compare styles · Beforehand", robots: { index: false, follow: false } };

/** #356. The same sample screens in several visual styles, side by side. Not linked from the app. */
export default function Page() {
  return <CompareView />;
}
