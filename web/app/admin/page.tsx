import type { Metadata } from "next";
import { AdminView } from "@/components/admin-view";

export const metadata: Metadata = { title: "Organiser view", robots: { index: false, follow: false } };

export default function Page() {
  return <AdminView />;
}
