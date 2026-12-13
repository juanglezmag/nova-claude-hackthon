import { createAvatar } from "@dicebear/core";
import * as notionists from "@dicebear/notionists";

/** Notionists by DiceBear (code MIT, art CC0 1.0): the same seed always gives the same face, on the server and in the
 *  browser, so the page hydrates without a mismatch. */
export function portraitUri(seed: string): string {
  return createAvatar(notionists, { seed, backgroundColor: ["ffffff"] }).toDataUri();
}
