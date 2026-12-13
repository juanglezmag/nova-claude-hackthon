import type { StyleVersion } from "./types";

function Soon() {
  return <p className="grid h-full place-items-center p-8 text-center text-[15px] text-neutral-500">Not built yet</p>;
}

/** The placeholder of a version nobody has built. */
export function soon(slug: string, name: string): StyleVersion {
  return { slug, name, idea: "Coming soon.", differences: ["", "", ""], screens: { results: Soon, match: Soon, shortlist: Soon, brief: Soon }, soon: true };
}
