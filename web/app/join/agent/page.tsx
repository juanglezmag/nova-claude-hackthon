import { redirectToBox } from "../redirect-to-box";

// A redirect has no static shell: render it per request.
export const instant = false;

/** Connecting your own agent is now the second box on /join. */
export default async function Page({ searchParams }: PageProps<"/join/agent">) {
  return redirectToBox("agent", await searchParams);
}
