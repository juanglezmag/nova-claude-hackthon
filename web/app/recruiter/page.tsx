import type { Metadata } from "next";
import { RecruiterView } from "@/components/recruiter-view";

export const metadata: Metadata = { title: "Your stand", robots: { index: false, follow: false } };

export default function Page() {
  return <RecruiterView />;
}
