import { Avatar } from "@/components/ui";

/** A stand's company agent shows its company's logo (square, like the fair's company cards); anyone else the round
 * initials avatar as before. A match keeps its cobalt cue as a ring, so the logo keeps the company's own colours. */
export function AgentFace({ name, logo, lit = false, you = false, small = false }: {
  name: string;
  logo?: string;
  lit?: boolean;
  you?: boolean;
  small?: boolean;
}) {
  if (!logo && !small) return <Avatar name={name} lit={lit} you={you} />;
  if (!logo) return null;
  const box = small ? "h-8 w-8 rounded-md" : "h-10 w-10 rounded-lg";
  const ring = lit || you ? "ring-2 ring-cobalt ring-offset-1" : "border border-ink/15";
  // eslint-disable-next-line @next/next/no-img-element
  return <img src={logo} alt="" aria-hidden className={`${box} ${ring} shrink-0 bg-white object-cover`} />;
}
