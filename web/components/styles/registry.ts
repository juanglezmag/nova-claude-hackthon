// Every version of the comparison, in the order shown. The files are all here already: to build one, replace its file only.
import type { StyleVersion } from "./types";
import today from "./versions/today";
import visionary from "./versions/visionary";
import minimal from "./versions/minimal";
import soft from "./versions/soft";
import dark from "./versions/dark";
import glass from "./versions/glass";
import liquidGlass from "./versions/liquid-glass";
import whiteLabel from "./versions/white-label";
import eventBadge from "./versions/event-badge";
import editorial from "./versions/editorial";
import playful from "./versions/playful";
import highContrast from "./versions/high-contrast";

export const VERSIONS: StyleVersion[] = [today, visionary, minimal, soft, dark, glass, liquidGlass, whiteLabel, eventBadge, editorial, playful, highContrast];
