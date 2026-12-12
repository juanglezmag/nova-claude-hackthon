import type { Metadata } from "next";
import { ProgressView } from "./progress-view";

export const metadata: Metadata = {
  title: "Your progress · Beforehand",
  robots: { index: false, follow: false },
  referrer: "no-referrer",
};

/** J6 (#162). The participant's read-only progress: /progress#<token>. The token is in the fragment, so it never
 * reaches this server; the view reads the API with it in the browser. */
export default function Page() {
  return <ProgressView />;
}
