/**
 * The fair's floor plan: a made-up hall, drawn in SVG units (1 unit = 2 cm, so the hall is 18.4 × 11.6 m).
 * Stand N takes slot N, in the organiser's order. The entrance is at the bottom, the stage at the back.
 */

/** Which side of the stand opens onto the aisle: bottom, right or left. */
export type Face = "b" | "r" | "l";
export interface Slot {
  x: number;
  y: number;
  w: number;
  h: number;
  face: Face;
  /** Where it is, in words a person walking in can follow. */
  where: string;
}

export const HALL = { w: 1000, h: 700, door: { x: 500, y: 598 } };

/** Back row first (beside the stage), then the side walls from the back to the entrance. */
export const SLOTS: Slot[] = [
  { x: 70, y: 70, w: 150, h: 110, face: "b", where: "Back wall, far left" },
  { x: 240, y: 70, w: 150, h: 110, face: "b", where: "Back wall, left of the stage" },
  { x: 610, y: 70, w: 150, h: 110, face: "b", where: "Back wall, right of the stage" },
  { x: 780, y: 70, w: 150, h: 110, face: "b", where: "Back wall, far right" },
  { x: 70, y: 270, w: 120, h: 100, face: "r", where: "Left wall, past the emergency exit" },
  { x: 810, y: 270, w: 120, h: 100, face: "l", where: "Right wall, past the emergency exit" },
  { x: 70, y: 390, w: 120, h: 100, face: "r", where: "Left wall, near the entrance" },
  { x: 810, y: 390, w: 120, h: 100, face: "l", where: "Right wall, near the entrance" },
];

/** Stand numbers start at 1. Past the last slot a stand has no place on the plan. */
export const slotFor = (stand: number): Slot | undefined => SLOTS[stand - 1];

/** The walk from the entrance to the stand's open side, along the aisles: never through a table, column or stand. */
export function route(s: Slot): string {
  const { x, y } = HALL.door;
  if (s.face === "b") return `M${x} ${y} V228 H${s.x + s.w / 2} V${s.y + s.h + 4}`;
  const lane = s.face === "r" ? 255 : 745;
  const edge = s.face === "r" ? s.x + s.w + 4 : s.x - 4;
  return `M${x} ${y} V528 H${lane} V${s.y + s.h / 2} H${edge}`;
}

/** A name cut to fit a stand's label, with an ellipsis when it does not. */
export function fit(name: string, max: number): string {
  const t = name.trim();
  return t.length <= max ? t : `${t.slice(0, max - 1).trimEnd()}…`;
}
