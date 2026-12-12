import { existsSync } from "node:fs";
import path from "node:path";

/** Whether web/public/brands/instinct.png exists (checked on the server). Without it the button shows a text badge. */
export function hasInstinctIcon(): boolean {
  try {
    return existsSync(path.join(process.cwd(), "public", "brands", "instinct.png"));
  } catch {
    return false;
  }
}
