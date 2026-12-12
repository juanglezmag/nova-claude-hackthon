import { redirectToBox } from "../redirect-to-box";

// A redirect has no static shell: render it per request.
export const instant = false;

/** Connecting with Instinct is now the first box on /join (it resumes the wait after a trip to WhatsApp, too). */
export default async function Page({ searchParams }: PageProps<"/join/instinct">) {
  return redirectToBox("instinct", await searchParams);
}
