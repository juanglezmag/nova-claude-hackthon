import { redirectToBox } from "../redirect-to-box";

// A redirect has no static shell: render it per request.
export const instant = false;

/** Keep the Instinct panel open after a trip to WhatsApp. */
export default async function Page({ searchParams }: PageProps<"/join/instinct">) {
  return redirectToBox("instinct", await searchParams);
}
